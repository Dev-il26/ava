"""Validate synthetic request and response bodies on all local routes.

Run under a development Python with jsonschema while the disposable default API
is up. The API runtime itself does not depend on jsonschema.
"""

import json
import os
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from .client import act, get, http, opener, send, unique

DOCS = Path(__file__).resolve().parents[2] / "docs"


def run():
    if os.getenv("AVA_DISPOSABLE_FIXTURES") != "yes":
        raise SystemExit("Disposable PostgreSQL required")
    doc = json.loads((DOCS / "Ava-Core-v0.2.openapi.json").read_text())

    def read(path):
        with opener.open("http://127.0.0.1:8000/" + path, timeout=5) as response:
            return json.load(response)

    assert read("openapi.json") == doc
    seen = set()

    def check(name, obj, status="200"):
        (route,) = [p for p in doc["paths"] if p.endswith("/" + name)]
        (operation,) = doc["paths"][route].values()
        spec = operation["responses"][status] if status else operation["requestBody"]
        schema = spec["content"]["application/json"]["schema"]
        Draft202012Validator(
            {"components": doc["components"], **schema}, format_checker=FormatChecker()
        ).validate(obj)
        if status == "200":
            seen.add(route)
        return obj

    def fixture(name):
        return json.loads((DOCS / "fixtures" / (name + ".json")).read_text())

    check("healthz", read("healthz"))
    check("readyz", read("readyz"))
    check("viewing", fixture("viewing"), None)
    for action in fixture("actions").values():
        check("actions", action, None)
    suffix = unique()[:10]

    def deliver(path, body):
        check(path, body, None)
        return check(path, send(body, path=path))

    d = fixture("phone-normalized")
    d.update(call_id="phone-" + suffix, event_id="request-" + suffix)
    a = deliver("viewing", d)
    deliver(
        "reconcile",
        dict(fixture("reconcile"), call_id=d["call_id"], event_id=d["event_id"]),
    )
    b = deliver(
        "amendment",
        dict(
            fixture("amendment"),
            call_id=d["call_id"],
            event_id="edit-" + suffix,
            appointment_id=a["appointment_id"],
            approval_id=a["approval_id"],
        ),
    )
    check("actions", act(b, "approve"))
    check("actions", act(b, "confirm", 409), "409")
    check("queue", http("GET", "/queue"))
    check("actions", act(b, "cancel"))
    check("{appointment}", get(a["appointment_id"]))
    c = deliver(
        "callback",
        dict(fixture("callback"), event_id="cb-" + suffix, call_id="cb-" + suffix),
    )
    check("callbacks", http("GET", "/callbacks"))
    check("{callback_id}", http("GET", "/callbacks/" + c["callback_id"]))
    integrations = check("integrations", http("GET", "/integrations"))
    current = next(x["provider"] for x in integrations if x["kind"] == "ai")
    check("{provider}", http("PUT", "/integrations/ai/" + current))
    assert seen == set(doc["paths"])
    print(
        "PASS OpenAPI parity, signed fixtures, provider denial and",
        len(seen),
        "response schemas",
    )


if __name__ == "__main__":
    run()
