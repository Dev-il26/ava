"""Serialize every decision on the existing review. No external writes."""

import hashlib
import hmac
import json
import os
from functools import lru_cache

from fastapi import HTTPException
from fastapi.responses import JSONResponse

from .config import businesses
from .integrity_contract import CopyCheck, LocationTime


@lru_cache
def grants():
    result = {}
    for tenant in businesses():

        def roles(name, tenant=tenant):
            raw = os.getenv(tenant.upper() + "_REVIEW_" + name, "")
            return set(raw.split(",")) if raw else set()

        current, prior = roles("TRANSFER"), roles("HISTORY")
        if not prior <= current <= {"alice", "bob"}:
            raise RuntimeError("Invalid transfer permission")
        result[tenant] = current, prior
    return result


def state(row):
    held = row["held_at"] is not None
    return dict(
        revision=row["revision"],
        confirmed=False,
        integrity=dict(
            held=held,
            generation=row["hold_generation"],
            reason="delivery_mismatch" if held else None,
            raised_at=row["held_at"],
        ),
    )


def project(row, business, actor):
    obj = state(row)["integrity"]
    row["integrity"] = obj
    del row["held_at"], row["hold_generation"]
    if obj["held"] or actor not in grants()[business][0]:
        row["listing_ref"] = row["starts_at"] = None
    if obj["held"] and "buyer" in row:
        row.update(buyer=None, disputed_fields=[], call_id="withheld")
    return row


def locked_review(db, business, rid):
    row = db.execute(
        """SELECT * FROM review_items WHERE business_id=%s AND review_id=%s
                      FOR UPDATE""",
        (business, rid),
    ).fetchone()
    if not row:
        raise HTTPException(404, "Review unavailable")
    return row


def hold(db, row, event, fingerprint, actor):
    # The caller holds FOR UPDATE on this exact row. Each distinct conflict
    # advances the generation even while held. Deduplication survives clear.
    b, rid = row["business_id"], row["review_id"]
    added = db.execute(
        """INSERT INTO review_conflicts
       (business_id,review_id,event_id,fingerprint,generation) VALUES (%s,%s,%s,%s,%s)
       ON CONFLICT (business_id,review_id,event_id,fingerprint) DO NOTHING""",
        (b, rid, event, fingerprint, row["hold_generation"] + 1),
    )
    if not added.rowcount:
        return state(row)
    updated = db.execute(
        """UPDATE review_items r SET hold_generation=hold_generation+1,
        held_at=clock_timestamp(),updated_at=clock_timestamp(),revision=r.revision+1,
        actor=%s,action='integrity_hold',assignee=NULL,
        status=CASE WHEN resolution='source_closed' THEN 'resolved' ELSE 'open' END,
        resolution=CASE WHEN resolution='source_closed' THEN resolution END,
        invalidated_revision=(SELECT a.revision FROM appointments a
          WHERE a.business_id=r.business_id AND a.id=r.appointment_id)
        WHERE business_id=%s AND review_id=%s RETURNING *""",
        (actor, b, rid),
    ).fetchone()
    return state(updated)


def mismatch():
    # Return, don't raise through the session context. Commit precedes the HTTP 409.
    return JSONResponse(
        {"detail": "Delivery conflict", "confirmed": False}, status_code=409
    )


def source_conflict(db, business, event, route, prior, fingerprint):
    # Only the original server receipt selects the review. Reject collisions
    # with another route or an owner action without touching either review.
    if route == "callback":
        row = db.execute(
            """SELECT r.* FROM review_items r JOIN callback_requests q
           ON (r.business_id,r.callback_id)=(q.business_id,q.id)
           WHERE r.business_id=%s AND q.event_id=%s AND q.id=%s FOR UPDATE OF r""",
            (business, event, prior.get("callback_id")),
        ).fetchone()
    else:
        row = db.execute(
            """SELECT r.* FROM review_items r JOIN audit_history a
           ON (r.business_id,r.appointment_id)=(a.business_id,a.appointment_id)
           WHERE r.business_id=%s AND a.event_id=%s AND a.appointment_id=%s
           AND a.actor='signed_hook' AND a.action=%s FOR UPDATE OF r""",
            (
                business,
                event,
                prior.get("appointment_id"),
                "amend" if route == "amendment" else "requested",
            ),
        ).fetchone()
    if row:
        hold(db, row, event, fingerprint, "intake")
    return mismatch()


def booking_fence(db, business, appointment, revision, action):
    # Booking writes lock appointment then review. Hold/transfer paths only
    # lock review and read the last committed appointment, never in reverse.
    row = db.execute(
        """SELECT held_at,invalidated_revision FROM review_items
        WHERE business_id=%s AND appointment_id=%s FOR UPDATE""",
        (business, appointment),
    ).fetchone()
    if not row or (row["held_at"] and action != "cancel"):
        raise HTTPException(409, "Review unavailable")
    invalidated = row["invalidated_revision"] == revision
    if invalidated and action in ("approve", "confirm"):
        raise HTTPException(409, "Refresh the approval first")
    return invalidated


def clear(db, business, rid, item):
    row = locked_review(db, business, rid)
    if (
        not row["held_at"]
        or row["revision"] != item.expected_revision
        or row["hold_generation"] != item.expected_generation
    ):
        raise HTTPException(409, "Stale adjudication")
    updated = db.execute(
        """UPDATE review_items SET held_at=NULL,revision=revision+1,
        actor='adjudicator',action='integrity_clear',updated_at=clock_timestamp()
        WHERE business_id=%s AND review_id=%s RETURNING *""",
        (business, rid),
    ).fetchone()
    return state(updated)


def transfer(db, business, rid, actor, item, secret):
    current, prior = grants()[business]
    if actor not in current:
        raise HTTPException(403, "No transfer permission")
    row = locked_review(db, business, rid)
    n = item.expected_appointment_revision
    if (
        row["revision"] != item.expected_revision
        or row["held_at"]
        or row["kind"] != "viewing"
        or row["status"] == "resolved"
        or row["assignee"] not in (None, actor)
        or row["invalidated_revision"] == n
    ):
        raise HTTPException(409, "Transfer unavailable")
    # No history lookup without a separate grant. The immutable snapshot and
    # exact approval revision must agree on time, tenant and appointment.
    include = actor in prior and n > 1 and row["invalidated_revision"] != n - 1
    rows = db.execute(
        """SELECT s.listing_ref AS property,s.unit,s.starts_at,
            s.revision AS appointment_revision
        FROM transfer_snapshots s JOIN appointments a
          ON (s.business_id,s.appointment_id)=(a.business_id,a.id)
        JOIN approval_requests p ON (s.business_id,s.appointment_id,s.revision,s.starts_at)=
          (p.business_id,p.appointment_id,p.revision,p.starts_at)
        WHERE s.business_id=%s AND s.appointment_id=%s AND a.revision=%s
          AND a.status IN ('pending_approval','approved') AND a.starts_at>clock_timestamp()
          AND ((s.revision=a.revision AND s.listing_ref=a.listing_ref AND s.starts_at=a.starts_at
                 AND p.status IN ('pending','approved'))
             OR (%s AND s.revision=a.revision-1 AND p.status='superseded'))
        ORDER BY s.revision DESC""",
        (business, row["appointment_id"], n, include),
    ).fetchall()
    if not rows or rows[0]["appointment_revision"] != n:
        raise HTTPException(409, "No current snapshot")

    def location(data):
        return LocationTime(
            **data, unit_status="known" if data["unit"] else "unknown"
        ).model_dump(mode="json")

    projection = dict(
        revision=row["revision"],
        current=location(rows[0]),
        prior_status="superseded" if len(rows) == 2 else "unavailable",
        prior=location(rows[1]) if len(rows) == 2 else None,
        simulation_only=True,
        confirmed=False,
    )
    stamp = json.dumps(
        ["transfer-031", business, str(rid), actor, projection], sort_keys=True
    ).encode()
    tag = hmac.new(secret.encode(), stamp, hashlib.sha256).hexdigest()
    if isinstance(item, CopyCheck) and not hmac.compare_digest(tag, item.preview_tag):
        raise HTTPException(409, "Preview changed")
    return dict(projection, preview_tag=tag)
