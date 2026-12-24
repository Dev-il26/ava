"""Tiny stdlib test client. Loopback only, never use system proxies for these fixtures."""

import hashlib
import hmac
import json
import os
import time
import uuid
from datetime import datetime, timedelta
from urllib import error, request
from zoneinfo import ZoneInfo

BASE = "http://127.0.0.1:8000"
opener = request.build_opener(request.ProxyHandler({}))


def http(
    method,
    path,
    payload=None,
    business="harbour",
    expected=200,
    headers=None,
    owner=None,
):
    body = (
        json.dumps(payload, separators=(",", ":")).encode()
        if payload is not None
        else None
    )
    if headers is None:
        key = os.environ[(owner or business).upper() + "_OWNER"]
        headers = {"Authorization": "Bearer " + key}
    headers["Content-Type"] = "application/json"
    req = request.Request(
        BASE + "/v1/" + business + path, data=body, method=method, headers=headers
    )
    try:
        res = opener.open(req, timeout=10)
    except error.HTTPError as exc:
        res = exc
    with res:
        content = res.read()
        assert res.status == expected, (
            method,
            path,
            res.status,
            expected,
            content[:130],
        )
        return json.loads(content)


def send(
    data,
    business="harbour",
    expected=200,
    secret=None,
    age=0,
    change=False,
    path="viewing",
):
    stamp = str(int(time.time()) - age)
    key = secret or os.environ[business.upper() + "_HOOK"]
    raw = json.dumps(data, separators=(",", ":")).encode()
    mac = hmac.new(
        key.encode(), f"{business}.{stamp}.".encode() + raw, hashlib.sha256
    ).hexdigest()
    if change:
        data = dict(data, listing_ref="tampered")
    return http(
        "POST",
        "/webhooks/" + path,
        data,
        business,
        expected,
        {"X-Ava-Timestamp": stamp, "X-Ava-Signature": mac},
    )


def unique():
    return uuid.uuid4().hex


def viewing():
    run = unique()
    start = (datetime.now(ZoneInfo("America/Toronto")) + timedelta(days=7)).replace(
        hour=14, minute=0, second=0, microsecond=0
    )
    return {
        "event_id": "view-" + run,
        "call_id": "call-" + run,
        "source": "fixture",
        "buyer": {
            "full_name": "Jamie Example",
            "phone": "+19055550142",
            "email": "jamie@example.invalid",
        },
        "listing_ref": "HAM-DEMO-42-UNIT-3",
        "agent": "realtor-" + run[:12],
        "slots": [start.isoformat(), (start + timedelta(hours=2)).isoformat()],
    }


def get(ref, business="harbour", expected=200):
    return http("GET", "/appointments/" + ref, business=business, expected=expected)


def act(record, action, expected=200, business="harbour", event=None, **extra):
    return http(
        "POST",
        "/appointments/" + record["appointment_id"] + "/actions",
        dict(
            event_id=event or unique(),
            action=action,
            approval_id=record["approval_id"],
            **extra,
        ),
        business,
        expected,
    )
