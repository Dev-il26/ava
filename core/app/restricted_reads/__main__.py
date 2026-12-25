"""Synthetic SEC-02B process. Launch explicitly from core with python -B -m app.restricted_reads."""
import hashlib
import os
import re

import psycopg
import uvicorn
from psycopg.rows import dict_row
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse

PATH = "/restricted/reviews"
PROFILE = "synthetic-02b"
DENIED = (404, {"detail": "Unavailable"})
OFFLINE = (503, {"detail": "Unavailable"})
CATEGORIES = {"viewing": "check_request", "callback": "review_callback",
              "manual_review": "review_exception"}


def page(query):
    if len(query.multi_items()) != len(query) or set(query) - {"category", "limit", "offset"}:
        return None
    category = query.get("category")
    if category is not None and category not in CATEGORIES:
        return None
    limit, offset = query.get("limit", "20"), query.get("offset", "0")
    if not re.fullmatch(r"[1-9][0-9]?", limit) or int(limit) > 50:
        return None
    if not re.fullmatch(r"0|[1-9][0-9]{0,3}", offset):
        return None
    return category, int(limit), int(offset)


def project(row, role, detail):
    data = dict(opaque_ref=row["opaque_ref"].hex, category=row["category"])
    if role == "reviewer":
        data.update(status="assigned", revision=row["revision"])
        if detail:
            return dict(data, sanitized_reason=CATEGORIES[row["category"]], checks_needed=["human_review"])
    else:
        data["held"] = row["held"]
        if role == "dispatcher":
            data["assigned"] = row["assigned"]
    return dict(data, age_bucket=row["age_bucket"])


def read(password, digest, ref, query):
    # One fresh principal and grant snapshot for both identity and visible rows.
    with psycopg.connect(host="127.0.0.1", port=56437, dbname="ava_core",
                         user="rr_reader", password=password, connect_timeout=2,
                         options="-c statement_timeout=2500", row_factory=dict_row) as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        db.execute("SELECT set_config('rr.digest',%s,true)", (digest,))
        who = db.execute("SELECT tenant,role_name FROM rr.context").fetchall()
        if len(who) != 1 or who[0]["role_name"] not in ("reviewer","triage","dispatcher"):
            return DENIED
        role = who[0]["role_name"]
        db.execute("SELECT set_config('ava.business',%s,true)", (who[0]["tenant"],))
        if ref is not None:
            if role != "reviewer" or query or not re.fullmatch("[0-9a-f]{32}", ref):
                return DENIED
            row = db.execute("SELECT * FROM rr.visible WHERE opaque_ref=%s::uuid", (ref,)).fetchone()
            return (200, project(row, role, True)) if row else DENIED
        params = page(query)
        if not params:
            return 400, {"detail": "Invalid query"}
        rows = db.execute("""SELECT * FROM rr.visible WHERE category=coalesce(%s::text,category)
                            ORDER BY opaque_ref LIMIT %s OFFSET %s""", params).fetchall()
        return 200, {"items": [project(row, role, False) for row in rows]}


def application(password):
    async def app(scope, receive, send):
        status, body = DENIED
        try:
            request = Request(scope)
            path = scope["path"]
            if scope["method"] == "GET" and (path == PATH or path.startswith(PATH+"/")):
                auth = request.headers.getlist("authorization")
                if len(auth) == 1 and re.fullmatch("Bearer [0-9a-f]{64}", auth[0]):
                    digest = hashlib.sha256(auth[0][7:].encode("ascii")).hexdigest()
                    ref = None if path == PATH else path[len(PATH)+1:]
                    status, body = await run_in_threadpool(read, password, digest, ref, request.query_params)
        except Exception:
            status, body = OFFLINE
        response = JSONResponse(body, status, headers={"Cache-Control": "no-store", "Pragma": "no-cache"})
        await response(scope, receive, send)
    return app


if __name__ == "__main__":
    password = os.environ.get("AVA_READ_PASSWORD", "")
    if os.environ.get("AVA_READ_PROFILE") != PROFILE or not re.fullmatch("[0-9a-f]{64}", password):
        raise SystemExit("Restricted profile unavailable")
    uvicorn.run(application(password), host="127.0.0.1", port=18062, lifespan="off",
                ws="none", proxy_headers=False, access_log=False, log_level="error")
