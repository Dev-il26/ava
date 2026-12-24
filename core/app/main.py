import json
import os
import time
import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Literal

import anyio
import psycopg
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from .config import businesses
from .contract import annotate
from .database import session
from .inquiries import callback_queue, reconcile
from .integrity import grants
from .integrity_contract import integrity_spec
from .models import Amendment, Callback, Decision, Intake, Reconcile
from .reviews import principals, router
from .security import authorize, signed_body
from .service import command, detail


@asynccontextmanager
async def lifespan(app):
    businesses()
    principals()
    grants()
    if not os.environ.get("AVA_DB_PASSWORD"):
        raise RuntimeError("Missing runtime DB password")
    anyio.to_thread.current_default_thread_limiter().total_tokens = 6
    yield


app = FastAPI(
    title="Ava Core", version="0.3.1", docs_url=None, redoc_url=None, lifespan=lifespan
)
owner = [Depends(authorize)]


@app.middleware("http")
async def access_log(request: Request, call_next):
    start = time.monotonic()
    rid = str(uuid.uuid4())
    error = None
    try:
        response = await call_next(request)
    except Exception as exc:  # noqa: BLE001 - redact all unexpected errors at the HTTP boundary.
        # Do not echo SQL statements, request bodies, credentials or untrusted error text.
        error = type(exc).__name__
        response = JSONResponse(
            {"detail": "Internal error", "request_id": rid}, status_code=500
        )
    response.headers["X-Request-ID"] = rid
    response.headers["Cache-Control"] = "no-store"
    route = getattr(request.scope.get("route"), "path", "unmatched")
    if route not in ("/readyz", "/healthz") or response.status_code >= 400:
        print(
            json.dumps(
                {
                    "time": datetime.now(UTC).isoformat(),
                    "request_id": rid,
                    "method": request.method,
                    "route": route,
                    "status": response.status_code,
                    "ms": round((time.monotonic() - start) * 1000, 1),
                    "error": error,
                }
            ),
            flush=True,
        )
    return response


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({"detail": "Invalid request fields"}, status_code=422)


@app.exception_handler(psycopg.Error)
async def database_error(request, exc):
    if isinstance(exc, psycopg.errors.UniqueViolation):
        return JSONResponse(
            {"detail": "Call already processed or time slot occupied"}, status_code=409
        )
    if isinstance(
        exc, (psycopg.errors.SerializationFailure, psycopg.errors.DeadlockDetected)
    ):
        return JSONResponse(
            {"detail": "Concurrent change, retry the event"}, status_code=409
        )
    return JSONResponse({"detail": "Database operation failed"}, status_code=503)


@app.get("/healthz")
def live():
    return {"service": "ava-core", "version": "0.3.1", "status": "alive"}


@app.get("/readyz")
def ready():
    with session("harbour", readonly=True) as db:
        row = db.execute("""SELECT EXISTS(SELECT FROM schema_migrations WHERE version=4)
          AND row_security_active('review_conflicts') AND row_security_active('transfer_snapshots')
          AND row_security_active('transfer_units')
          AND row_security_active('review_items') AND row_security_active('review_history')
          AND EXISTS(SELECT FROM businesses WHERE business_id='harbour')
          AND row_security_active('appointments') AND row_security_active('callback_requests') AND row_security_active('confirmation_checks') AS ok""").fetchone()
        if not row["ok"]:
            raise HTTPException(503, "Schema or isolation unavailable")
    return {"service": "ava-core", "status": "ready"}


def validated(model, raw):
    try:
        return model.model_validate_json(raw)
    except ValidationError:
        raise HTTPException(422, "Invalid signed event") from None


@app.post("/v1/{business}/webhooks/viewing")
def webhook(business: str, raw: bytes = Depends(signed_body)):
    return command(business, validated(Intake, raw), raw=raw)


@app.post("/v1/{business}/webhooks/amendment")
def correct(business: str, raw: bytes = Depends(signed_body)):
    return command(business, validated(Amendment, raw), raw=raw)


@app.post("/v1/{business}/webhooks/callback")
def request_callback(business: str, raw: bytes = Depends(signed_body)):
    return command(business, validated(Callback, raw), raw=raw)


@app.post("/v1/{business}/webhooks/reconcile")
def lookup(business: str, raw: bytes = Depends(signed_body)):
    return reconcile(business, validated(Reconcile, raw))


@app.get("/v1/{business}/callbacks", dependencies=owner)
def callbacks(business: str):
    return callback_queue(business)


@app.get("/v1/{business}/callbacks/{callback_id}", dependencies=owner)
def read_callback(business: str, callback_id: uuid.UUID):
    return callback_queue(business, callback_id)


@app.post("/v1/{business}/appointments/{appointment}/actions", dependencies=owner)
def change(business: str, appointment: uuid.UUID, data: Decision):
    return command(business, data, appointment)


@app.get("/v1/{business}/appointments/{appointment}", dependencies=owner)
def read(business: str, appointment: uuid.UUID):
    return detail(business, appointment)


@app.get("/v1/{business}/queue", dependencies=owner)
def queue(business: str):
    with session(business, readonly=True) as db:
        return db.execute(
            """SELECT a.id,a.listing_ref,a.status,a.starts_at,t.owner_ref,t.next_action,
            false AS confirmed,a.revision,t.due_at,t.due_at<=now() AS overdue,r.id AS approval_id FROM appointments a
            JOIN tasks t ON (a.business_id,a.id)=(t.business_id,t.appointment_id)
            JOIN approval_requests r ON (a.business_id,a.id,a.revision)=(r.business_id,r.appointment_id,r.revision)
            WHERE a.business_id=%s AND t.status='open' ORDER BY t.due_at LIMIT 100""",
            (business,),
        ).fetchall()


@app.get("/v1/{business}/integrations", dependencies=owner)
def integrations(business: str):
    with session(business, readonly=True) as db:
        return db.execute(
            "SELECT kind, provider FROM integration_configs WHERE business_id=%s ORDER BY kind",
            (business,),
        ).fetchall()


@app.put("/v1/{business}/integrations/ai/{provider}", dependencies=owner)
def switch_provider(business: str, provider: Literal["short", "template"]):
    with session(business) as db:
        return db.execute(
            """UPDATE integration_configs SET provider=%s WHERE business_id=%s
                           AND kind='ai' RETURNING kind,provider""",
            (provider, business),
        ).fetchone()


# Build once after route registration. Keep the runtime and checked-in contract equal.
app.include_router(router, include_in_schema=False)
app.openapi_schema = annotate(app.openapi())

# Preserve the old path definitions, then attach the exact private supplement.
review_spec = integrity_spec()
app.openapi_schema["paths"].update(review_spec["paths"])
for section, definitions in review_spec["components"].items():
    existing = app.openapi_schema["components"][section]
    if existing.keys() & definitions.keys():
        raise RuntimeError("Conflicting OpenAPI definitions")
    existing.update(definitions)
