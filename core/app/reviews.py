"""Private, synthetic review stream. Review decisions never call booking commands."""

import hashlib
import hmac
import json
import os
import re
from functools import lru_cache
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from psycopg.types.json import Jsonb
from pydantic import TypeAdapter, ValidationError

from . import integrity
from .config import businesses
from .database import session
from .integrity_contract import (
    ClearHold,
    ConflictNotice,
    CopyCheck,
    HoldState,
    Integrity,
    Preview,
    Transfer,
)
from .review_contract import (
    Assign,
    AuditEntry,
    ExceptionIntake,
    Reopen,
    Resolve,
    ReviewAudit,
    ReviewDetail,
    ReviewItem,
    ReviewMetrics,
    ReviewQueue,
    ReviewReceipt,
)
from .security import json_bytes, verify_signed


class Item031(ReviewItem):
    integrity: Integrity


class Detail031(ReviewDetail):
    integrity: Integrity


class Queue031(ReviewQueue):
    items: list[Item031]


class Entry031(AuditEntry):
    actor: Literal["alice", "bob", "core", "voice", "intake", "adjudicator"]
    action: Literal[
        "created",
        "source_changed",
        "source_closed",
        "assign",
        "resolve",
        "reopen",
        "integrity_hold",
        "integrity_clear",
    ]


class Audit031(ReviewAudit):
    entries: list[Entry031]


router = APIRouter(prefix="/v1/{business}")
action_schema = TypeAdapter(Assign | Resolve | Reopen)


@lru_cache
def principals():
    used = {
        value for keys in businesses().values() for value in (keys.owner, keys.hook)
    }
    result = {}
    for tenant in businesses():
        for role in ("alice", "bob", "observer", "hook", "adjudicator"):
            value = os.getenv(f"{tenant}_review_{role}".upper())
            if value is None:
                continue
            if not re.fullmatch("[0-9a-f]{64}", value) or value in used:
                raise RuntimeError("Invalid or reused review credential")
            used.add(value)
            result[tenant, role] = value
    return result


def reviewer(business: str, request: Request):
    values = request.headers.getlist("authorization")
    if len(values) == 1:
        for role in ("alice", "bob", "observer"):
            key = principals().get((business, role))
            if key and hmac.compare_digest(
                values[0].encode(), ("Bearer " + key).encode()
            ):
                return role
    raise HTTPException(401, "Invalid reviewer")


Reviewer = Annotated[str, Depends(reviewer)]


def distinct(pairs):
    result = dict(pairs)
    if len(pairs) != len(result):
        raise ValueError
    return result


def parse(raw):
    try:
        value = json.loads(raw.decode("utf8"), object_pairs_hook=distinct)
        if not isinstance(value, dict):
            raise TypeError
        # Disallow lone surrogates that cannot be stored as UTF-8 JSON.
        json.dumps(value, ensure_ascii=False, allow_nan=False).encode()
        return value
    except (ValueError, TypeError, RecursionError):
        raise HTTPException(422, "Invalid JSON") from None


async def exception_body(business: str, request: Request):
    if request.headers.getlist("authorization"):
        raise HTTPException(401, "Signature only")
    raw = await verify_signed(business, request, principals().get((business, "hook")))
    value = parse(raw)
    try:
        if value.get("synthetic") is not True:
            raise ValueError
        return ExceptionIntake.model_validate(value, strict=True), hashlib.sha256(
            raw
        ).hexdigest()
    except ValueError:
        raise HTTPException(422, "Invalid exception fields") from None


@router.post("/webhooks/review", response_model=ReviewReceipt)
def intake(
    business: str,
    signed: Annotated[tuple[ExceptionIntake, str], Depends(exception_body)],
):
    item, digest = signed
    with session(business) as db:
        # A concurrent winner commits before ON CONFLICT returns. Read the
        # immutable receipt in a new statement at READ COMMITTED.
        row = db.execute(
            """INSERT INTO review_items
              (business_id,kind,reason,actor,event_id,body_digest,source_call,input_revision,disputed_fields)
              VALUES (%s,'manual_review',%s,'voice',%s,%s,%s,%s,%s)
              ON CONFLICT (business_id,event_id) DO NOTHING RETURNING review_id""",
            (
                business,
                item.reason,
                item.event_id,
                digest,
                item.call_id,
                item.input_revision,
                Jsonb([d.model_dump() for d in item.disputed_fields]),
            ),
        ).fetchone()
        duplicate = row is None
        if duplicate:
            row = db.execute(
                """SELECT * FROM review_items
                   WHERE business_id=%s AND event_id=%s FOR UPDATE""",
                (business, item.event_id),
            ).fetchone()
            if not row:
                raise HTTPException(409, "Delivery conflict")
            if row["body_digest"] != digest:
                integrity.hold(db, row, item.event_id, digest, "voice")
                return integrity.mismatch()
        return {
            "review_id": row["review_id"],
            "event_id": item.event_id,
            "duplicate": duplicate,
            "confirmed": False,
        }


SUMMARY = """r.held_at,r.hold_generation,r.review_id,r.kind,r.reason,r.status,r.assignee,r.resolution,r.revision,
    r.created_at,r.updated_at,r.appointment_id,r.callback_id,false AS confirmed,
    coalesce(a.status,c.status) AS source_status,a.revision AS appointment_revision,
    a.listing_ref,a.starts_at"""
SOURCES = """ FROM review_items r
    LEFT JOIN appointments a ON (a.business_id,a.id)=(r.business_id,r.appointment_id)
    LEFT JOIN callback_requests c ON (c.business_id,c.id)=(r.business_id,r.callback_id)"""


def required(row):
    if not row:
        raise HTTPException(404, "Review not found")
    return row


def read(db, business, review_id, detail=False):
    extra = (
        """,coalesce(r.source_call,k.external_id) AS call_id,
        coalesce(r.input_revision,k.input_revision) AS input_revision,k.contact AS buyer,
        coalesce(r.disputed_fields,'[]'::jsonb) AS disputed_fields"""
        if detail
        else ""
    )
    join = (
        """ LEFT JOIN calls k ON (k.business_id,k.id)=
        (r.business_id,coalesce(a.call_id,c.call_id))"""
        if detail
        else ""
    )
    return required(
        db.execute(
            "SELECT "
            + SUMMARY
            + extra
            + SOURCES
            + join
            + " WHERE r.business_id=%s AND r.review_id=%s",
            (business, review_id),
        ).fetchone()
    )


@router.get("/reviews", response_model=Queue031)
def queue(
    business: str,
    actor: Reviewer,
    status: Literal["outstanding", "resolved", "all"] = "outstanding",
):
    with session(business, readonly=True) as db:
        rows = db.execute(
            "SELECT "
            + SUMMARY
            + SOURCES
            + """
            WHERE r.business_id=%s AND (%s='all' OR (r.status='resolved')=(%s='resolved'))
            ORDER BY r.created_at,r.review_id""",
            (business, status, status),
        ).fetchall()
        return {
            "items": [integrity.project(row, business, actor) for row in rows],
            "reviewer": actor,
            "can_decide": actor != "observer",
            "confirmed": False,
        }


@router.get("/reviews/{review_id}", response_model=Detail031)
def detail(business: str, review_id: UUID, actor: Reviewer):
    with session(business, readonly=True) as db:
        return integrity.project(
            read(db, business, review_id, detail=True), business, actor
        )


@router.get("/reviews/{review_id}/audit", response_model=Audit031)
def audit(business: str, review_id: UUID, actor: Reviewer):
    with session(business, readonly=True) as db:
        rows = db.execute(
            """SELECT actor,action,revision,status,assignee,resolution,occurred_at
            FROM review_history WHERE business_id=%s AND review_id=%s ORDER BY revision""",
            (business, review_id),
        ).fetchall()
        return {"review_id": review_id, "entries": required(rows), "confirmed": False}


@router.get("/review-metrics", response_model=ReviewMetrics)
def metrics(business: str, actor: Reviewer):
    with session(business, readonly=True) as db:
        return db.execute(
            """SELECT
            count(*) FILTER (WHERE kind='viewing' AND status<>'resolved') AS viewing,
            count(*) FILTER (WHERE kind='callback' AND status<>'resolved') AS callback,
            count(*) FILTER (WHERE kind='manual_review' AND status<>'resolved') AS manual_review,
            count(*) FILTER (WHERE status='assigned') AS assigned,
            count(*) FILTER (WHERE status='resolved') AS resolved,false AS confirmed
            FROM review_items WHERE business_id=%s""",
            (business,),
        ).fetchone()


async def decision(request: Request, actor: Reviewer):
    if actor == "observer":
        raise HTTPException(403, "Read only")
    try:
        return actor, action_schema.validate_python(
            parse(await json_bytes(request)), strict=True
        )
    except ValidationError:
        raise HTTPException(422, "Invalid action") from None


@router.post("/reviews/{review_id}/actions", response_model=Item031)
def change(
    business: str,
    review_id: UUID,
    command: Annotated[tuple[str, Assign | Resolve | Reopen], Depends(decision)],
):
    actor, item = command
    with session(business) as db:
        row = required(
            db.execute(
                """SELECT status,revision,assignee,resolution,held_at FROM review_items
            WHERE business_id=%s AND review_id=%s FOR UPDATE""",
                (business, review_id),
            ).fetchone()
        )
        if row["held_at"] or row["revision"] != item.expected_revision:
            raise HTTPException(409, "Stale review")
        if isinstance(item, Assign) and row["status"] != "resolved":
            if (business, item.assignee) not in principals() or item.assignee == row[
                "assignee"
            ]:
                raise HTTPException(409, "Assignment unavailable")
            state = ("assigned", item.assignee, None)
        elif isinstance(item, Resolve) and row["status"] == "assigned":
            if row["assignee"] != actor:
                raise HTTPException(403, "Assignee required")
            state = ("resolved", actor, item.resolution)
        elif (
            isinstance(item, Reopen)
            and row["status"] == "resolved"
            and row["resolution"] != "source_closed"
        ):
            state = ("open", None, None)
        else:
            raise HTTPException(409, "Action unavailable")
        updated = db.execute(
            """UPDATE review_items SET status=%s,assignee=%s,resolution=%s,
            actor=%s,action=%s,revision=revision+1,updated_at=clock_timestamp()
            WHERE business_id=%s AND review_id=%s AND revision=%s""",
            (*state, actor, item.action, business, review_id, item.expected_revision),
        )
        if updated.rowcount != 1:
            raise HTTPException(409, "Concurrent change")
        return integrity.project(read(db, business, review_id), business, actor)


def adjudicator(business: str, request: Request):
    key = principals().get((business, "adjudicator"))
    tokens = request.headers.getlist("authorization")
    if (
        len(tokens) != 1
        or not key
        or not hmac.compare_digest(tokens[0].encode(), ("Bearer " + key).encode())
    ):
        raise HTTPException(401, "Adjudicator required")


async def notice_body(business: str, request: Request):
    if request.headers.getlist("authorization"):
        raise HTTPException(401, "Signature only")
    raw = await verify_signed(business, request, principals().get((business, "hook")))
    try:
        item = ConflictNotice.model_validate(parse(raw))
        if item.accepted_sha256 == item.conflict_sha256:
            raise ValueError
        return item
    except ValueError:
        raise HTTPException(422, "Invalid notice") from None


@router.post("/webhooks/review-conflict", response_model=HoldState)
def notify(business: str, item: Annotated[ConflictNotice, Depends(notice_body)]):
    with session(business) as db:
        row = required(
            db.execute(
                """SELECT * FROM review_items WHERE business_id=%s
           AND kind='manual_review' AND event_id=%s AND review_id=%s AND body_digest=%s FOR UPDATE""",
                (business, item.event_id, item.review_id, item.accepted_sha256),
            ).fetchone()
        )
        return integrity.hold(db, row, item.event_id, item.conflict_sha256, "voice")


@router.get(
    "/reviews/{review_id}/integrity",
    response_model=HoldState,
    dependencies=[Depends(adjudicator)],
)
def hold_info(business: str, review_id: UUID):
    with session(business, readonly=True) as db:
        row = required(
            db.execute(
                """SELECT revision,hold_generation,held_at FROM review_items
            WHERE business_id=%s AND review_id=%s""",
                (business, review_id),
            ).fetchone()
        )
        return integrity.state(row)


async def clear_body(request: Request, auth: Annotated[None, Depends(adjudicator)]):
    try:
        return ClearHold.model_validate(parse(await json_bytes(request)), strict=True)
    except ValidationError:
        raise HTTPException(422, "Invalid adjudication") from None


@router.post("/reviews/{review_id}/integrity/clear", response_model=HoldState)
def adjudicate(
    business: str, review_id: UUID, item: Annotated[ClearHold, Depends(clear_body)]
):
    with session(business) as db:
        return integrity.clear(db, business, review_id, item)


transfer_schema = TypeAdapter(Preview | CopyCheck)


async def transfer_body(request: Request, actor: Reviewer):
    try:
        return actor, transfer_schema.validate_python(
            parse(await json_bytes(request)), strict=True
        )
    except ValidationError:
        raise HTTPException(422, "Invalid transfer") from None


@router.post("/reviews/{review_id}/transfer", response_model=Transfer)
def checked_transfer(
    business: str,
    review_id: UUID,
    cmd: Annotated[tuple[str, Preview | CopyCheck], Depends(transfer_body)],
):
    actor, item = cmd
    with session(business) as db:
        return integrity.transfer(
            db, business, review_id, actor, item, principals()[(business, actor)]
        )
