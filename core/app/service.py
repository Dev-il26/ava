"""The domain writes data, audit and the idempotency receipt in a single transaction."""

import hashlib
import json
from datetime import UTC, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from psycopg.types.json import Jsonb

from .database import session
from .inquiries import apply_snapshot, callback, new_call
from .integrity import booking_fence, source_conflict
from .models import Amendment, Callback, Decision, Intake
from .provider_gate import owner_deadline, require_providers
from .providers import PROVIDERS


def conflict(message):
    raise HTTPException(409, message)


def locked(conn, business, appointment):
    a = conn.execute(
        "SELECT * FROM appointments WHERE business_id=%s AND id=%s FOR UPDATE",
        (business, appointment),
    ).fetchone()
    if not a:
        raise HTTPException(404, "Appointment not found")
    r = conn.execute(
        """SELECT id AS approval_id,status AS approval_status,source,decided_at
        FROM approval_requests WHERE business_id=%s AND appointment_id=%s
        AND revision=%s AND starts_at=%s FOR UPDATE""",
        (business, appointment, a["revision"], a["starts_at"]),
    ).fetchone()
    if not r:
        conflict("Missing current approval")
    a.update(r)
    return a


def replay(conn, business, receipt):
    if "appointment_id" in receipt:
        row = locked(conn, business, receipt["appointment_id"])
        if (
            row["revision"] != receipt["revision"]
            or str(row["approval_id"]) != receipt["approval_id"]
            or row["status"] != receipt["status"]
        ):
            conflict("Stale receipt. Reconcile current state")
        if row["status"] == "approved" and owner_deadline(row) <= datetime.now(UTC):
            conflict("Approval expired")
        if row["status"] == "confirmed":
            require_providers(conn, business, row, replay=True)
    return {**receipt, "duplicate": True, "confirmed": False}


def command(
    business: str,
    data: Intake | Decision | Callback,
    appointment: UUID | None = None,
    *,
    raw: bytes | None = None,
):
    target = str(appointment or "intake")
    payload = data.model_dump(mode="json")
    if isinstance(data, Amendment):
        appointment = data.appointment_id
        target = "amendment"
    elif isinstance(data, Callback):
        target = "callback"
    elif isinstance(data, Intake) and data.input_revision == 1:
        payload.pop("input_revision")  # Preserve v0.1 receipt digests.
    content = json.dumps([target, payload], sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(content.encode()).hexdigest()
    wire = hashlib.sha256(raw).hexdigest() if raw is not None else None
    with session(business) as conn:
        # Serialize simultaneous delivery even before a receipt for this ID exists.
        conn.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s,17))",
            (business + "/" + data.event_id,),
        )
        prior = conn.execute(
            "SELECT digest,response,wire_digest FROM events WHERE business_id=%s AND event_id=%s",
            (business, data.event_id),
        ).fetchone()
        if prior:
            if prior["digest"] != digest or (
                prior["wire_digest"] and wire != prior["wire_digest"]
            ):
                if wire is not None and not isinstance(data, Decision):
                    return source_conflict(
                        conn, business, data.event_id, target, prior["response"], wire
                    )
                conflict("An event ID cannot be reused for different content")
            if isinstance(data, Decision) and data.action in ("approve", "confirm"):
                locked(conn, business, appointment)
                booking_fence(
                    conn,
                    business,
                    appointment,
                    prior["response"]["revision"],
                    data.action,
                )
            return replay(conn, business, prior["response"])
        if isinstance(data, Callback):
            out = callback(conn, business, data)
            save_event(conn, business, data.event_id, digest, out, wire)
            return out
        if isinstance(data, Amendment):
            appt, previous = decide(conn, business, appointment, data)
            actor, action = "signed_hook", "amend"
        elif isinstance(data, Intake):
            appt, previous, actor, action = (
                intake(conn, business, data),
                None,
                "signed_hook",
                "requested",
            )
        else:
            appt, previous = decide(conn, business, appointment, data)
            actor, action = "local_owner", data.action
        out = {
            "business": business,
            "appointment_id": str(appt["id"]),
            "approval_id": str(appt["approval_id"]),
            "revision": appt["revision"],
            "status": appt["status"],
            "duplicate": False,
            "confirmed": False,
        }
        if isinstance(data, Amendment):
            out["input_revision"] = data.input_revision
        elif isinstance(data, Intake):
            out.update(
                customer_created=appt["customer_created"],
                customer_id=str(appt["customer_id"]),
            )
        conn.execute(
            """INSERT INTO audit_history
          (business_id,appointment_id,actor,action,prior_state,new_state,revision,event_id)
          VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                business,
                appt["id"],
                actor,
                action,
                previous,
                appt["status"],
                appt["revision"],
                data.event_id,
            ),
        )
        save_event(conn, business, data.event_id, digest, out, wire)
        if appt.get("deadline") and appt["deadline"] <= datetime.now(UTC):
            conflict("Verification expired during the transaction")
        return out


def save_event(conn, business, event, digest, out, wire):
    conn.execute(
        "INSERT INTO events(business_id,event_id,digest,response,wire_digest) VALUES (%s,%s,%s,%s,%s)",
        (business, event, digest, Jsonb(out), wire),
    )


def request_approval(conn, business, appt):
    appt["approval_id"] = conn.execute(
        """INSERT INTO approval_requests
      (business_id,appointment_id,revision,starts_at,status) VALUES (%s,%s,%s,%s,'pending') RETURNING id""",
        (business, appt["id"], appt["revision"], appt["starts_at"]),
    ).fetchone()["id"]
    return appt


def intake(conn, business, data):
    if any(t <= datetime.now(UTC) for t in data.slots):
        raise HTTPException(422, "All requested times must be in the future")
    call_id, customer_id, created = new_call(conn, business, data)
    appt = conn.execute(
        """INSERT INTO appointments
      (business_id,call_id,listing_ref,agent,starts_at,alternatives,status)
      VALUES(%s,%s,%s,%s,%s,%s,'pending_approval') RETURNING *""",
        (
            business,
            call_id,
            data.listing_ref,
            data.agent,
            data.slots[0],
            Jsonb([v.isoformat() for v in data.slots[1:]]),
        ),
    ).fetchone()
    conn.execute(
        """INSERT INTO tasks(business_id,appointment_id,owner_ref,next_action,status,due_at)
      VALUES(%s,%s,%s,'obtain_approval','open',least(now()+interval '30 minutes',%s))""",
        (business, appt["id"], data.agent, data.slots[0]),
    )
    conn.execute(
        """INSERT INTO follow_ups(business_id,appointment_id,due_at,status)
      SELECT business_id,appointment_id,due_at,'scheduled' FROM tasks WHERE business_id=%s AND appointment_id=%s""",
        (business, appt["id"]),
    )
    appt.update(customer_created=created, customer_id=customer_id)
    return request_approval(conn, business, appt)


def decide(conn, business, appointment, data):
    key = (business, appointment)
    a = locked(conn, business, appointment)
    if a["approval_id"] != data.approval_id:
        conflict("Approval refers to a superseded slot")
    prior, act = a["status"], "amend" if isinstance(data, Amendment) else data.action
    allowed = {
        "pending_approval": {
            "approve",
            "decline",
            "cancel",
            "counteroffer",
            "escalate",
            "amend",
        },
        "approved": {"confirm", "cancel", "counteroffer", "amend", "refresh"},
        "confirmed": {"cancel"},
    }
    invalidated = booking_fence(conn, business, appointment, a["revision"], act)
    if invalidated:
        allowed["pending_approval"].add("refresh")
    if act not in allowed.get(prior, set()):
        conflict("Action is unavailable in the current state")
    now = datetime.now(UTC)
    if act in ("approve", "confirm") and a["starts_at"] <= now:
        conflict("Slot expired")
    if act == "counteroffer" and (
        data.starts_at <= now or data.starts_at == a["starts_at"]
    ):
        conflict("A different future time is required")
    if act == "amend":
        if any(t <= now for t in data.slots):
            raise HTTPException(422, "All requested times must be in the future")
        apply_snapshot(conn, business, a, data)
    if act == "refresh" and a["starts_at"] <= now:
        conflict("Slot expired")
    if act == "confirm":
        a["deadline"] = require_providers(conn, business, a)
    if act == "escalate":
        changed = conn.execute(
            """UPDATE follow_ups SET status='escalated' WHERE business_id=%s AND appointment_id=%s
                              AND status='scheduled' AND due_at<=now()""",
            key,
        ).rowcount
        if not changed:
            conflict("Follow-up is not due or already escalated")
        conn.execute(
            "UPDATE tasks SET next_action='contact_realtor' WHERE business_id=%s AND appointment_id=%s",
            key,
        )
        return a, prior
    result = {
        "approve": "approved",
        "decline": "declined",
        "cancel": "cancelled",
        "confirm": "confirmed",
        "counteroffer": "pending_approval",
        "amend": "pending_approval",
        "refresh": "pending_approval",
    }[act]
    if act != "confirm" and (act != "cancel" or a["approval_status"] == "pending"):
        record = (
            "superseded"
            if result == "pending_approval"
            else ("withdrawn" if act == "cancel" else result)
        )
        source = "signed_hook" if act == "amend" else "local_owner_v2"
        conn.execute(
            """UPDATE approval_requests SET status=%s, source=%s,decided_at=clock_timestamp()
            WHERE business_id=%s AND id=%s""",
            (record, source, business, data.approval_id),
        )
    if result == "pending_approval":
        a["revision"] += 1
        if act == "counteroffer":
            a["starts_at"] = data.starts_at
            a["alternatives"] = []
        request_approval(conn, business, a)
    a["status"] = result
    conn.execute(
        """UPDATE appointments SET status=%s,revision=%s,starts_at=%s,agent=%s,listing_ref=%s,alternatives=%s,updated_at=clock_timestamp()
                    WHERE business_id=%s AND id=%s""",
        (
            result,
            a["revision"],
            a["starts_at"],
            a["agent"],
            a["listing_ref"],
            Jsonb(a["alternatives"]),
            *key,
        ),
    )
    task, step, follow = {
        "approved": ("open", "check_and_confirm", "scheduled"),
        "pending_approval": ("open", "obtain_approval", "scheduled"),
        "declined": ("done", "none", "resolved"),
        "confirmed": ("done", "none", "resolved"),
        "cancelled": ("cancelled", "none", "cancelled"),
    }[result]
    conn.execute(
        """UPDATE tasks SET status=%s,owner_ref=%s,next_action=%s,due_at=least(now()+interval '30 minutes',%s)
                    WHERE business_id=%s AND appointment_id=%s""",
        (task, a["agent"], step, a["starts_at"], *key),
    )
    conn.execute(
        """UPDATE follow_ups SET status=%s,due_at=least(now()+interval '30 minutes',%s)
                    WHERE business_id=%s AND appointment_id=%s""",
        (follow, a["starts_at"], *key),
    )
    return a, prior


def detail(business, appointment):
    with session(business, readonly=True) as conn:
        key = (business, appointment)
        a = conn.execute(
            """SELECT a.*,to_jsonb(c) || k.contact AS customer,to_jsonb(k) - 'contact' AS call,b.tz FROM appointments a
          JOIN calls k ON (k.business_id,k.id)=(a.business_id,a.call_id)
          JOIN customers c ON (c.business_id,c.id)=(k.business_id,k.customer_id)
          JOIN businesses b ON b.business_id=a.business_id WHERE a.business_id=%s AND a.id=%s""",
            key,
        ).fetchone()
        if not a:
            raise HTTPException(404, "Appointment not found")
        a["confirmed"] = False
        a["approvals"] = conn.execute(
            """SELECT * FROM approval_requests WHERE business_id=%s
          AND appointment_id=%s ORDER BY revision""",
            key,
        ).fetchall()
        a["task"] = conn.execute(
            "SELECT * FROM tasks WHERE business_id=%s AND appointment_id=%s", key
        ).fetchone()
        a["follow_up"] = conn.execute(
            "SELECT * FROM follow_ups WHERE business_id=%s AND appointment_id=%s", key
        ).fetchone()
        a["history"] = conn.execute(
            """SELECT action,prior_state,new_state,revision,occurred_at,actor FROM audit_history
                            WHERE business_id=%s AND appointment_id=%s ORDER BY seq""",
            key,
        ).fetchall()
        provider = conn.execute(
            "SELECT provider FROM integration_configs WHERE business_id=%s AND kind='ai'",
            (business,),
        ).fetchone()["provider"]
        local = (
            a["starts_at"].astimezone(ZoneInfo(a["tz"])).strftime("%Y-%m-%d %H:%M %Z")
        )
        a["delivery"] = {
            "status": "preview_only",
            "provider": provider,
            "buyer_text": PROVIDERS[provider].draft(
                a["status"], a["listing_ref"], local
            ),
        }
        return a
