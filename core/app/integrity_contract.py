"""AVA-031-CORE additive contract over the pinned v0.3 review API."""

from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, Field

from .models import Ref, Revision
from .review_contract import Wire, supplement


class Integrity(Wire):
    held: bool
    generation: int = Field(ge=0)
    reason: Literal["delivery_mismatch"] | None
    raised_at: AwareDatetime | None


class ConflictNotice(Wire):
    kind: Literal["review_conflict"]
    event_id: Ref
    review_id: UUID
    accepted_sha256: str = Field(pattern="^[0-9a-f]{64}$")
    conflict_sha256: str = Field(pattern="^[0-9a-f]{64}$")


class HoldState(Wire):
    revision: Revision
    integrity: Integrity
    confirmed: Literal[False]


class ClearHold(Wire):
    action: Literal["retain_original"]
    expected_revision: Revision
    expected_generation: Revision


class Preview(Wire):
    action: Literal["preview"]
    expected_revision: Revision
    expected_appointment_revision: Revision


class CopyCheck(Wire):
    action: Literal["copy_check"]
    expected_revision: Revision
    expected_appointment_revision: Revision
    preview_tag: str = Field(pattern="^[0-9a-f]{64}$")


class LocationTime(Wire):
    property: str
    unit: str | None
    unit_status: Literal["known", "unknown"]
    starts_at: AwareDatetime
    appointment_revision: Revision


class Transfer(Wire):
    revision: Revision
    current: LocationTime
    prior_status: Literal["superseded", "unavailable"]
    prior: LocationTime | None
    preview_tag: str
    confirmed: Literal[False]
    simulation_only: Literal[True]


def integrity_spec():
    doc = supplement()
    doc["info"] = {
        "title": "AVA private reviews, integrity and transfer",
        "version": "0.3.1",
    }
    schemas = doc["components"]["schemas"]

    def ref(name):
        return {"$ref": "#/components/schemas/" + name}

    for model in (ConflictNotice, HoldState, ClearHold, Preview, CopyCheck, Transfer):
        spec = model.model_json_schema(ref_template="#/components/schemas/{model}")
        schemas.update(spec.pop("$defs", {}))
        schemas[model.__name__] = spec
    schemas["TransferRequest"] = {"oneOf": [ref("Preview"), ref("CopyCheck")]}
    for name in ("ReviewItem", "ReviewDetail"):
        schemas[name]["properties"]["integrity"] = ref("Integrity")
        schemas[name]["required"].append("integrity")
    fields = schemas["AuditEntry"]["properties"]
    fields["actor"]["enum"].extend(["adjudicator", "intake"])
    fields["action"]["enum"].extend(["integrity_hold", "integrity_clear"])
    schemes = doc["components"]["securitySchemes"]
    schemes["Adjudicator"] = {
        "type": "http",
        "scheme": "bearer",
        "description": "Separate tenant adjudicator",
    }
    prefix = "/v1/{business}/"
    item = "reviews/{review_id}"
    paths = doc["paths"]
    paths[prefix + "webhooks/review"]["post"]["responses"]["409"]["description"] = (
        "Changed accepted delivery. Hold committed before response."
    )

    def media(name):
        return {"application/json": {"schema": ref(name)}}

    for route, auth, request, result in (
        ("webhooks/review-conflict", "VoiceReview", "ConflictNotice", "HoldState"),
        (item + "/integrity", "Adjudicator", None, "HoldState"),
        (item + "/integrity/clear", "Adjudicator", "ClearHold", "HoldState"),
        (item + "/transfer", "Reviewer", "TransferRequest", "Transfer"),
    ):
        args = (
            paths[prefix + "webhooks/review"]["post"]["parameters"]
            if auth == "VoiceReview"
            else paths[prefix + item]["get"]["parameters"]
        )
        op = {
            "parameters": args,
            "security": [{auth: []}],
            "responses": {
                "200": {"description": result, "content": media(result)},
                "401": {"description": "Invalid credentials"},
                "403": {"description": "Insufficient permission"},
                "404": {"description": "No matching scoped binding"},
                "409": {"description": "Held, stale, closed or invalid transition"},
                "422": {"description": "Invalid fields"},
                "503": {"description": "Unavailable"},
            },
        }
        if request:
            op["requestBody"] = {"required": True, "content": media(request)}
            op["responses"].update(
                {
                    "413": {"description": "Too large"},
                    "415": {"description": "JSON required"},
                }
            )
        paths[prefix + route] = {"post" if request else "get": op}
    return doc
