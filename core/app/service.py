"""The domain writes data, audit and the idempotency receipt in a single transaction."""

import hashlib
import json
from datetime import UTC, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from psycopg.types.json import Jsonb

from .database import session
from .models import Decision, Intake
from .providers import PROVIDERS, available


def conflict(message):
    raise HTTPException(409, message)


def command(business: str, data: Intake | Decision, appointment: UUID | None = None):
    target = str(appointment or "intake")
    content = json.dumps(
        [target, data.model_dump(mode="json")], sort_keys=True, separators=(",", ":")
    )
    digest = hashlib.sha256(content.encode()).hexdigest()
    with session(business) as conn:
        # Serialize simultaneous delivery even before a receipt for this ID exists.
        conn.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s,17))",
            (business + "/" + data.event_id,),
        )
        prior = conn.execute(
            "SELECT digest,response FROM events WHERE business_id=%s AND event_id=%s",
            (business, data.event_id),
        ).fetchone()
        if prior:
            if prior["digest"] != digest:
                conflict("An event ID cannot be reused for different content")
            return {**prior["response"], "duplicate": True}
        if isinstance(data, Intake):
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
        }
        if isinstance(data, Intake):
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
        conn.execute(
            "INSERT INTO events(business_id,event_id,digest,response) VALUES (%s,%s,%s,%s)",
            (business, data.event_id, digest, Jsonb(out)),
        )
        return out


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
    buyer = data.buyer
    customer = conn.execute(
        """INSERT INTO customers(business_id,full_name,phone,email) VALUES (%s,%s,%s,%s)
      ON CONFLICT(business_id,phone) DO NOTHING RETURNING id""",
        (business, buyer.full_name, buyer.phone, buyer.email),
    ).fetchone()
    created = customer is not None
    if not created:
        customer = conn.execute(
            """UPDATE customers SET full_name=%s, email=COALESCE(%s,email)
            WHERE business_id=%s AND phone=%s RETURNING id""",
            (buyer.full_name, buyer.email, business, buyer.phone),
        ).fetchone()
    call = conn.execute(
        """INSERT INTO calls(business_id,customer_id,external_id,source)
      VALUES (%s,%s,%s,%s) RETURNING id""",
        (business, customer["id"], data.call_id, data.source),
    ).fetchone()
    appt = conn.execute(
        """INSERT INTO appointments
      (business_id,call_id,listing_ref,agent,starts_at,alternatives,status)
      VALUES(%s,%s,%s,%s,%s,%s,'pending_approval') RETURNING *""",
        (
            business,
            call["id"],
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
    appt.update(customer_created=created, customer_id=customer["id"])
    return request_approval(conn, business, appt)


def decide(conn, business, appointment, data):
    key = (business, appointment)
    a = conn.execute(
        """SELECT a.*,r.id AS approval_id,r.status AS approval_status
        FROM appointments a JOIN approval_requests r ON (a.business_id,a.id,a.revision,a.starts_at)
        = (r.business_id,r.appointment_id,r.revision,r.starts_at)
        WHERE a.business_id=%s AND a.id=%s FOR UPDATE OF a,r""",
        key,
    ).fetchone()
    if not a:
        raise HTTPException(404, "Appointment not found")
    if a["approval_id"] != data.approval_id:
        conflict("Approval refers to a superseded slot")
    prior, act = a["status"], data.action
    allowed = {
        "pending_approval": {
            "approve",
            "decline",
            "cancel",
            "counteroffer",
            "escalate",
        },
        "approved": {"confirm", "cancel", "counteroffer"},
        "confirmed": {"cancel"},
    }
    if act not in allowed.get(prior, set()):
        conflict("Action is unavailable in the current state")
    now = datetime.now(UTC)
    if act in ("approve", "confirm") and a["starts_at"] <= now:
        conflict("Slot expired")
    if act == "counteroffer" and (
        data.starts_at <= now or data.starts_at == a["starts_at"]
    ):
        conflict("A different future time is required")
    if act == "confirm" and (
        a["approval_status"] != "approved" or not available(conn, business, a)
    ):
        conflict("Calendar or approval check failed")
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
    }[act]
    if act != "confirm" and (act != "cancel" or a["approval_status"] == "pending"):
        record = {"counteroffer": "superseded", "cancel": "withdrawn"}.get(act, result)
        conn.execute(
            """UPDATE approval_requests SET status=%s,source='local_owner',decided_at=now()
                       WHERE business_id=%s AND id=%s""",
            (record, business, data.approval_id),
        )
    if act == "counteroffer":
        a["revision"] += 1
        a["starts_at"] = data.starts_at
        request_approval(conn, business, a)
    a["status"] = result
    conn.execute(
        """UPDATE appointments SET status=%s,revision=%s,starts_at=%s,updated_at=now()
                    WHERE business_id=%s AND id=%s""",
        (result, a["revision"], a["starts_at"], *key),
    )
    task, step, follow = {
        "approved": ("open", "check_and_confirm", "scheduled"),
        "pending_approval": ("open", "obtain_approval", "scheduled"),
        "declined": ("done", "none", "resolved"),
        "confirmed": ("done", "none", "resolved"),
        "cancelled": ("cancelled", "none", "cancelled"),
    }[result]
    conn.execute(
        """UPDATE tasks SET status=%s,next_action=%s,due_at=least(now()+interval '30 minutes',%s)
                    WHERE business_id=%s AND appointment_id=%s""",
        (task, step, a["starts_at"], *key),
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
            """SELECT a.*,to_jsonb(c) AS customer,to_jsonb(k) AS call,b.tz FROM appointments a
          JOIN calls k ON (k.business_id,k.id)=(a.business_id,a.call_id)
          JOIN customers c ON (c.business_id,c.id)=(k.business_id,k.customer_id)
          JOIN businesses b ON b.business_id=a.business_id WHERE a.business_id=%s AND a.id=%s""",
            key,
        ).fetchone()
        if not a:
            raise HTTPException(404, "Appointment not found")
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
