"""Run with python -m tests.demo [create | verify UUID]. Only synthetic traffic."""

import hashlib
import json
import sys
from uuid import UUID

from .client import act, get, send, unique, viewing


def log(**values):
    print(json.dumps(values, separators=(",", ":")), flush=True)


def proof(ref):
    saved = get(str(UUID(ref)))
    assert saved["status"] == "cancelled"
    assert saved["task"]["status"] == saved["follow_up"]["status"] == "cancelled"
    assert saved["approvals"][-1]["status"] == "approved"
    assert [a["action"] for a in saved["history"]] == [
        "requested",
        "approve",
        "cancel",
    ]
    assert (
        saved["customer"]["phone"] == "+19055550177"
        and saved["call"]["source"] == "fixture"
    )
    return hashlib.sha256(json.dumps(saved, sort_keys=True).encode()).hexdigest()


def run():
    data = viewing()
    data["buyer"]["phone"] = "+19055550177"
    row = send(data)
    ref = row["appointment_id"]
    detail = get(ref)
    assert row["status"] == "pending_approval"
    assert (
        detail["task"]["status"] == "open"
        and detail["follow_up"]["status"] == "scheduled"
    )
    assert detail["approvals"][0]["status"] == "pending"
    log(
        step="request",
        business="harbour",
        customer_created=row["customer_created"],
        buyer=detail["customer"]["full_name"],
        customer_id=detail["customer"]["id"],
        call_id=detail["call"]["id"],
        listing=detail["listing_ref"],
        options=data["slots"],
        status=row["status"],
        appointment_id=ref,
        approval_id=row["approval_id"],
        next_action=detail["task"]["next_action"],
        follow_up=detail["follow_up"]["status"],
    )
    replay = send(data)
    assert replay["duplicate"] and replay["appointment_id"] == ref
    act(row, "confirm", 409)
    log(step="guards", duplicate_ignored=True, unapproved_confirmation="blocked")
    for action, status in [
        ("approve", "approved"),
        ("cancel", "cancelled"),
    ]:
        token = unique()
        row = act(row, action, event=token)
        assert row["status"] == status
        if action == "approve":
            assert (
                act(row, "confirm", 409)["detail"]["code"]
                == "provider_verification_required"
            )
            assert act(row, action, event=token)["duplicate"]
        detail = get(ref)
        assert detail["status"] == status
        log(
            step=action,
            status=status,
            task=detail["task"]["status"],
            delivery=detail["delivery"],
        )
    act(row, "approve", 409)
    log(
        step="saved",
        appointment_id=ref,
        late_approval="blocked",
        history_count=3,
        checksum=proof(ref),
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["verify"]:
        log(
            step="verified",
            appointment_id=sys.argv[2],
            status="cancelled",
            history_count=3,
            checksum=proof(sys.argv[2]),
        )
    else:
        run()
