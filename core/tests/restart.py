"""Pipe the synthetic probe's JSON to verify after restarting API and database."""

import json
import sys

from .client import act, get, http, send, unique, viewing
from .test_safety import callback_data, lookup


def create():
    d = viewing()
    row = send(d)
    e = unique()
    act(row, "approve", event=e)
    act(row, "cancel")
    c = callback_data()
    r = send(c, path="callback")
    return dict(request=d, row=row, approval_event=e, callback=c, receipt=r)


def verify(state):
    row = state["row"]
    assert lookup(state["request"])["status"] == "cancelled"
    assert len(get(row["appointment_id"])["history"]) == 3
    act(row, "approve", 409, event=state["approval_event"])
    act(row, "confirm", 409)
    saved = send(state["callback"], path="callback")
    assert saved == dict(state["receipt"], duplicate=True)
    assert lookup(state["callback"])["callback_id"] == saved["callback_id"]
    assert (
        http("GET", "/callbacks/" + saved["callback_id"])["status"] == "pending_review"
    )
    print(
        "PASS restart: cancellation, stale replay rejection, callback and duplicate receipt"
    )


if __name__ == "__main__":
    if sys.argv[1:] == ["create"]:
        print(json.dumps(create()))
    elif sys.argv[1:] == ["verify"]:
        verify(json.load(sys.stdin))
    else:
        raise SystemExit("Specify create or verify")
