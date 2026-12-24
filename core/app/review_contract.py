"""Review-only wire types and standalone OpenAPI 3.1 supplement."""
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from .models import Ref, Revision

Writer = Literal["alice", "bob"]
Kind = Literal["viewing", "callback", "manual_review"]
State = Literal["open", "assigned", "resolved"]
Reason = Literal[
    "mixed_intent", "revision_conflict", "correction_after_attempt",
    "post_confirmation_correction", "uncertain_identity", "ambiguous_details",
    "delivery_uncertain", "other",
]
Outcome = Literal["handled", "duplicate", "referred"]
Value = Annotated[str, Field(min_length=1, max_length=160, pattern=r"^[^\x00-\x1f]+$")]


class Wire(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Dispute(Wire):
    field: Literal["intent", "full_name", "phone", "email", "listing_ref", "unit",
                   "agent", "slots", "identity", "other"]
    original: Value | None
    proposed: Value | None


class ExceptionIntake(Wire):
    source: Literal["voice"]
    synthetic: Literal[True]
    event_id: Ref
    call_id: Ref
    input_revision: Revision
    reason: Reason
    disputed_fields: list[Dispute] = Field(min_length=1, max_length=12)


class Assign(Wire):
    action: Literal["assign"]
    expected_revision: Revision
    assignee: Writer


class Resolve(Wire):
    action: Literal["resolve"]
    expected_revision: Revision
    resolution: Outcome


class Reopen(Wire):
    action: Literal["reopen"]
    expected_revision: Revision


class ReviewReceipt(Wire):
    review_id: UUID
    event_id: Ref
    duplicate: bool
    confirmed: Literal[False]


class ReviewItem(Wire):
    review_id: UUID
    kind: Kind
    reason: Reason | Literal["viewing_request", "callback_requested"]
    status: State
    assignee: Writer | None
    resolution: Outcome | Literal["source_closed"] | None
    revision: Revision
    created_at: AwareDatetime
    updated_at: AwareDatetime
    appointment_id: UUID | None
    callback_id: UUID | None
    source_status: Literal["pending_approval", "approved", "cancelled", "declined",
                           "confirmed", "pending_review"] | None
    appointment_revision: Revision | None
    listing_ref: str | None
    starts_at: AwareDatetime | None
    confirmed: Literal[False]


class Contact(Wire):
    full_name: str
    phone: str
    email: str | None


class ReviewDetail(ReviewItem):
    call_id: str
    input_revision: Revision
    buyer: Contact | None
    disputed_fields: list[Dispute]


class ReviewQueue(Wire):
    reviewer: Literal["alice", "bob", "observer"]
    can_decide: bool
    items: list[ReviewItem]
    confirmed: Literal[False]


class AuditEntry(Wire):
    actor: Literal["alice", "bob", "core", "voice"]
    action: Literal["created", "source_changed", "source_closed", "assign", "resolve", "reopen"]
    revision: Revision
    status: State
    assignee: Writer | None
    resolution: Outcome | Literal["source_closed"] | None
    occurred_at: AwareDatetime


class ReviewAudit(Wire):
    review_id: UUID
    entries: list[AuditEntry]
    confirmed: Literal[False]


class ReviewMetrics(Wire):
    viewing: int
    callback: int
    manual_review: int
    assigned: int
    resolved: int
    confirmed: Literal[False]


def supplement():
    schemas = {}
    def ref(name):
        return {"$ref": "#/components/schemas/" + name}

    for model in (ExceptionIntake, Assign, Resolve, Reopen, ReviewReceipt,
                  ReviewQueue, ReviewDetail, ReviewAudit, ReviewMetrics):
        item = model.model_json_schema(ref_template="#/components/schemas/{model}")
        schemas.update(item.pop("$defs", {}))
        schemas[model.__name__] = item
    schemas["ReviewAction"] = {"oneOf": [ref(x) for x in ("Assign", "Resolve", "Reopen")]}
    schemes = {
        "Reviewer": {"type": "http", "scheme": "bearer", "description": "Individual tenant reviewer, server only."},
        "VoiceReview": {"type": "apiKey", "in": "header", "name": "X-Ava-Signature",
                        "description": "Dedicated tenant review hook. Lowercase hex HMAC-SHA256 of UTF-8 business.timestamp. followed by exact JSON bytes. Max 16384 bytes."},
    }
    paths = {}
    for suffix, reply, body in (
        ("reviews", "ReviewQueue", None),
        ("reviews/{review_id}", "ReviewDetail", None),
        ("reviews/{review_id}/audit", "ReviewAudit", None),
        ("reviews/{review_id}/actions", "ReviewItem", "ReviewAction"),
        ("review-metrics", "ReviewMetrics", None),
        ("webhooks/review", "ReviewReceipt", "ExceptionIntake"),
    ):
        voice = body == "ExceptionIntake"
        def param(name, where, schema):
            return {"name": name, "in": where, "required": where != "query", "schema": schema}
        args = [param("business", "path", {"type": "string", "enum": ["harbour", "cedar"]})]
        if "{review_id}" in suffix:
            args.append(param("review_id", "path", {"type": "string", "format": "uuid"}))
        if suffix == "reviews":
            args.append(param("status", "query", {"type": "string", "enum": ["outstanding", "resolved", "all"], "default": "outstanding"}))
        if voice:
            args.append(param("X-Ava-Timestamp", "header", {"type": "string", "pattern": "^[0-9]{1,12}$", "description": "Unix seconds within 300 seconds"}))
        def media(name):
            return {"application/json": {"schema": ref(name)}}
        responses = {"200": {"description": reply, "content": media(reply)}}
        errors = {401: "Invalid credentials", 422: "Invalid fields", 503: "Unavailable"}
        if "{review_id}" in suffix:
            errors[404] = "Unknown review"
        if body:
            errors.update({409: "Conflict", 413: "Too large", 415: "JSON required"})
            if not voice:
                errors[403] = "Not permitted"
        responses.update({str(k): {"description": v} for k, v in errors.items()})
        op = {"parameters": args, "security": [{"VoiceReview" if voice else "Reviewer": []}], "responses": responses}
        if body:
            op["requestBody"] = {"required": True, "content": media(body)}
        paths["/v1/{business}/" + suffix] = {"post" if body else "get": op}
    return {"openapi": "3.1.0", "info": {"title": "AVA Core private review supplement", "version": "0.3.0"},
            "servers": [{"url": "http://127.0.0.1:8000"}], "paths": paths,
            "components": {"schemas": schemas, "securitySchemes": schemes}}
