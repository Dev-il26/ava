"""Local safety policy. No providers are enrolled in the application.

Only trusted backend adapters may implement Authority.read. They must authenticate
the provider response, verify its authority, and read the current decision from
that provider. A caller's claim, event field, owner token or mock calendar is
never admissible evidence. No HTTP route accepts or installs an Authority.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Callable, Literal
from uuid import UUID

from fastapi import HTTPException

Role = Literal["realtor_calendar", "listing_side"]


@dataclass(frozen=True)
class Binding:
    business: str
    appointment: UUID
    approval: UUID
    listing_ref: str
    realtor: str
    revision: int
    start: datetime
    end: datetime

    @classmethod
    def locked(cls, business, row):
        start = row["starts_at"].astimezone(UTC)
        return cls(
            business,
            row["id"],
            row["approval_id"],
            row["listing_ref"],
            row["agent"],
            row["revision"],
            start,
            start + timedelta(minutes=30),
        )


@dataclass(frozen=True)
class Evidence:
    role: Role
    account: str
    verification_id: str
    binding: Binding
    decision: str
    checked_at: datetime
    valid_until: datetime
    travel_verified: bool = False


@dataclass(frozen=True)
class Authority:
    account: str
    read: Callable[[Binding], Evidence | None]


# Only backend code can populate this map. The empty default denies all confirmations.
# Calendar grants are specific to the tenant's realtor, listing grants to the exact property.
AUTHORITIES: dict[tuple[str, Role, str], Authority] = {}
EXPECTED = {"realtor_calendar": "available", "listing_side": "approved"}


OWNER_TTL = timedelta(minutes=30)
PROOF_TTL = timedelta(minutes=5)


def utc_now():
    return datetime.now(UTC)


def owner_deadline(row):
    stamp = row["decided_at"]
    if (
        row["approval_status"] != "approved"
        or row["source"] != "local_owner_v2"
        or not stamp
        or stamp > utc_now()
    ):
        raise HTTPException(409, "Current human approval required")
    return min(stamp + OWNER_TTL, row["starts_at"])


def state_for(role, authority, receipt, binding, approved, now):
    if receipt is None:
        return "missing"
    if (
        not isinstance(receipt, Evidence)
        or receipt.role != role
        or receipt.account != authority.account
        or not isinstance(receipt.verification_id, str)
        or not receipt.verification_id.strip()
    ):
        return "untrusted"
    if receipt.binding != binding:
        return "mismatch"
    start, end = receipt.checked_at, receipt.valid_until
    if (
        not isinstance(start, datetime)
        or not isinstance(end, datetime)
        or start.utcoffset() is None
        or end.utcoffset() is None
        or start > now
        or end <= start
    ):
        return "invalid_time"
    if end <= now or binding.start <= now or start + PROOF_TTL <= now:
        return "expired"
    if start < approved:
        return "stale"
    if receipt.decision in ("revoked", "denied", "pending", "busy"):
        return receipt.decision
    if receipt.decision != EXPECTED[role]:
        return "untrusted"
    if role == "realtor_calendar" and receipt.travel_verified is not True:
        return "travel_unverified"
    return "verified"


def require_providers(conn, business, row, *, replay=False):
    from psycopg.types.json import Jsonb

    binding = Binding.locked(business, row)
    deadline = owner_deadline(row)
    if deadline <= utc_now():
        raise HTTPException(409, "Approval expired")
    if replay:
        saved = conn.execute(
            """SELECT expires_at FROM confirmation_checks
            WHERE business_id=%s AND approval_id=%s AND appointment_id=%s AND revision=%s
            AND listing_ref=%s AND agent=%s AND starts_at=%s AND ends_at=%s""",
            (
                business,
                binding.approval,
                binding.appointment,
                binding.revision,
                binding.listing_ref,
                binding.realtor,
                binding.start,
                binding.end,
            ),
        ).fetchone()
        if not saved:
            raise HTTPException(409, "No current verification record")
        deadline = min(deadline, saved["expires_at"])
    receipts, states = {}, {}
    for role, scope in (
        ("realtor_calendar", binding.realtor),
        ("listing_side", binding.listing_ref),
    ):
        authority = AUTHORITIES.get((business, role, scope))
        if (
            not authority
            or not isinstance(authority.account, str)
            or not authority.account.strip()
        ):
            states[role] = "unconfigured"
            continue
        try:
            receipts[role] = (authority, authority.read(binding))
        except Exception:
            states[role] = "unavailable"
    # Evaluate after both reads so a slow provider cannot preserve an expired check.
    now = utc_now()
    for role, (authority, receipt) in receipts.items():
        states[role] = state_for(
            role, authority, receipt, binding, row["decided_at"], now
        )
    if any(states.get(role) != "verified" for role in EXPECTED):
        raise HTTPException(
            409, {"code": "provider_verification_required", "checks": states}
        )
    proofs = {}
    for role, (_, r) in receipts.items():
        deadline = min(deadline, r.valid_until, r.checked_at + PROOF_TTL)
        proofs[role] = dict(
            account=r.account,
            verification_id=r.verification_id,
            decision=r.decision,
            checked_at=r.checked_at.isoformat(),
            valid_until=r.valid_until.isoformat(),
            travel_verified=r.travel_verified,
        )
    if deadline <= now:
        raise HTTPException(409, "Verification expired")
    if not replay:
        conn.execute(
            """INSERT INTO confirmation_checks
            (business_id,approval_id,appointment_id,revision,listing_ref,agent,
            starts_at,ends_at,verified_at,expires_at,proofs)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                business,
                binding.approval,
                binding.appointment,
                binding.revision,
                binding.listing_ref,
                binding.realtor,
                binding.start,
                binding.end,
                now,
                deadline,
                Jsonb(proofs),
            ),
        )
    return deadline
