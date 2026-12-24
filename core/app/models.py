from datetime import UTC
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

Ref = Annotated[str, Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_:.~-]{0,99}$")]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Buyer(Model):
    full_name: str = Field(min_length=2, max_length=100, pattern=r"^[^\x00-\x1f]+$")
    phone: str = Field(pattern=r"^\+[1-9][0-9]{7,14}$")
    email: str | None = Field(
        default=None, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )

    @field_validator("email")
    @classmethod
    def lower_email(cls, v):
        return v.lower() if v else None


def aligned(t):
    if t.astimezone(UTC).minute not in (0, 30) or t.second or t.microsecond:
        raise ValueError("Only half-hour boundaries are supported")
    return t.astimezone(UTC)


Revision = Annotated[int, Field(strict=True, ge=1, le=2147483647)]


class Inquiry(Model):
    event_id: Ref
    call_id: Ref
    source: Literal["fixture", "vapi-adapter", "local-adapter"]
    buyer: Buyer
    input_revision: Revision = 1


class Callback(Inquiry):
    kind: Literal["callback"]


class Reconcile(Model):
    event_id: Ref
    kind: Literal["reconcile"]
    call_id: Ref
    source: Literal["fixture", "vapi-adapter", "local-adapter"]


class Intake(Inquiry):
    listing_ref: Ref
    agent: Ref
    slots: list[AwareDatetime] = Field(min_length=1, max_length=3)

    @field_validator("slots")
    @classmethod
    def normalize(cls, values):
        times = [aligned(v) for v in values]
        if len(times) != len(set(times)):
            raise ValueError("Each proposed time must differ")
        return times


class Amendment(Intake):
    appointment_id: UUID
    expected_revision: Revision
    approval_id: UUID
    input_revision: Revision


class Decision(Model):
    event_id: Ref
    action: Literal[
        "approve", "decline", "confirm", "cancel", "counteroffer", "escalate", "refresh"
    ]
    approval_id: UUID
    starts_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def proposal(self):
        if (self.action == "counteroffer") != (self.starts_at is not None):
            raise ValueError("Only a counteroffer includes a new time")
        if self.starts_at:
            self.starts_at = aligned(self.starts_at)
        return self
