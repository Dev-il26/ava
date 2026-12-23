"""Produce a single-use, short-lived n8n fixture without exporting a signing key."""

import hashlib
import hmac
import json
import os
import sys
import time
import uuid

from app.database import session

from .client import get, viewing


def render(host="api"):
    if host not in ("api", "127.0.0.1"):
        raise ValueError("Local fixture only")
    data = viewing()
    ident = uuid.uuid4().hex[:16]
    data["event_id"] = "flow-" + ident
    body = json.dumps(data, separators=(",", ":"))
    stamp = str(int(time.time()))
    signature = hmac.new(
        os.environ["HARBOUR_HOOK"].encode(),
        f"harbour.{stamp}.{body}".encode(),
        hashlib.sha256,
    ).hexdigest()
    start = "Manual test"
    submit = "Request a viewing"
    nodes = [
        {
            "parameters": {},
            "type": "n8n-nodes-base.manualTrigger",
            "typeVersion": 1,
            "position": [0, 0],
            "id": str(uuid.uuid4()),
            "name": start,
        },
        {
            "parameters": {
                "method": "POST",
                "url": f"http://{host}:8000/v1/harbour/webhooks/viewing",
                "sendHeaders": True,
                "headerParameters": {
                    "parameters": [
                        {"name": "X-Ava-Timestamp", "value": stamp},
                        {"name": "X-Ava-Signature", "value": signature},
                    ]
                },
                "sendBody": True,
                "contentType": "raw",
                "rawContentType": "application/json",
                "body": body,
                "options": {"timeout": 10000},
            },
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.2,
            "position": [260, 0],
            "id": str(uuid.uuid4()),
            "name": submit,
        },
    ]
    return {
        "id": ident,
        "name": "Ava local fixture " + ident,
        "active": False,
        "nodes": nodes,
        "connections": {
            start: {"main": [[{"node": submit, "type": "main", "index": 0}]]}
        },
        "settings": {"executionOrder": "v1"},
        "pinData": {},
    }


def verify(fid):
    with session("harbour", readonly=True) as db:
        event = db.execute(
            """SELECT response FROM events WHERE business_id='harbour' AND event_id=%s""",
            ("flow-" + fid,),
        ).fetchone()
    if not event:
        raise RuntimeError("No signed intake was recorded for this workflow")
    appointment = event["response"]["appointment_id"]
    detail = get(appointment)
    if (
        detail["status"] != "pending_approval"
        or detail["history"][0]["actor"] != "signed_hook"
    ):
        raise RuntimeError(
            "Viewing did not reach pending approval through a signed webhook"
        )
    print(f"PASS: workflow {fid} created pending appointment {appointment}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["verify"]:
        verify(sys.argv[2])
    else:
        print(json.dumps(render()))
