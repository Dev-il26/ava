"""Describe raw signed bodies and domain responses that FastAPI cannot infer."""

from .models import Amendment, Callback, Intake, Reconcile


def annotate(doc):
    doc["info"]["description"] = (
        "Fictional use only. Local confirmed status never establishes a real booking. The confirmed boolean is always false."
    )
    doc["servers"] = [{"url": "http://127.0.0.1:8000"}]
    doc["components"]["securitySchemes"] = {
        "Owner": {
            "type": "http",
            "scheme": "bearer",
            "description": "Opaque tenant owner key. Never distribute to a phone/browser client.",
        },
        "SignedIntake": {
            "type": "apiKey",
            "in": "header",
            "name": "X-Ava-Signature",
            "description": "Lowercase 64-character hex HMAC-SHA256 using tenant hook key text over UTF-8 business + '.' + epochSeconds + '.' then exact unmodified body bytes. X-Ava-Timestamp required. Body limit 16384 bytes.",
        },
    }
    schemas = doc["components"]["schemas"]
    for x in ("ValidationError", "HTTPValidationError"):
        schemas.pop(x, None)

    for model in (Intake, Callback, Reconcile, Amendment):
        spec = model.model_json_schema(ref_template="#/components/schemas/{model}")
        schemas.update(spec.pop("$defs", {}))
        schemas[model.__name__] = spec
    for name in ("Intake", "Amendment"):
        schemas[name]["properties"]["slots"].update(
            uniqueItems=True,
            description="Future distinct instants aligned to UTC half-hour boundaries. First is requested.",
        )
    schemas["Decision"]["allOf"] = [
        {
            "if": {"properties": {"action": {"const": "counteroffer"}}},
            "then": {
                "required": ["starts_at"],
                "properties": {"starts_at": {"type": "string", "format": "date-time"}},
            },
            "else": {"properties": {"starts_at": {"type": "null"}}},
        }
    ]
    schemas["Decision"]["description"] = (
        "Use the approval_id for the current slot revision. Only counteroffer uses a new starts_at. Do not send provider evidence or a revision field."
    )

    def ref(name):
        return {"$ref": "#/components/schemas/" + name}

    def obj(**props):
        return {
            "type": "object",
            "required": list(props),
            "properties": props,
            "additionalProperties": False,
        }

    def array(schema):
        return {"type": "array", "items": schema}

    def enum(*choices):
        return {"type": "string", "enum": list(choices)}

    def nullable(x):
        return {"anyOf": [x, {"type": "null"}]}

    s = {"type": "string"}
    b = {"type": "boolean"}
    tm = {"type": "string", "format": "date-time"}
    uid = {"type": "string", "format": "uuid"}
    rev = {"type": "integer", "minimum": 1}
    status = enum("pending_approval", "approved", "confirmed", "declined", "cancelled")
    action = enum(
        "requested",
        "amend",
        "refresh",
        "approve",
        "decline",
        "counteroffer",
        "confirm",
        "cancel",
        "escalate",
    )
    base = dict(
        confirmed={"const": False},
        business=s,
        appointment_id=uid,
        approval_id=uid,
        revision=rev,
        status=status,
        duplicate=b,
    )
    row = dict(business_id=s, id=uid)
    linked = dict(**row, appointment_id=uid)
    schemas.update(
        {
            "ActionReceipt": obj(**base),
            "IntakeReceipt": obj(**base, customer_created=b, customer_id=uid),
            "Customer": obj(
                **row, full_name=s, phone=s, email=nullable(s), created_at=tm
            ),
            "Call": obj(
                **row,
                input_revision=rev,
                customer_id=uid,
                external_id=s,
                source=s,
                received_at=tm,
            ),
            "Approval": obj(
                **linked,
                revision=rev,
                starts_at=tm,
                status=enum(
                    "pending", "approved", "withdrawn", "superseded", "declined"
                ),
                source=nullable(s),
                decided_at=nullable(tm),
                created_at=tm,
            ),
            "Task": obj(
                **linked,
                owner_ref=s,
                next_action=s,
                status=enum("open", "done", "cancelled"),
                due_at=tm,
            ),
            "FollowUp": obj(
                **linked,
                due_at=tm,
                status=enum("scheduled", "escalated", "resolved", "cancelled"),
            ),
            "Audit": obj(
                action=action,
                prior_state=nullable(status),
                new_state=status,
                revision=rev,
                occurred_at=tm,
                actor=enum("signed_hook", "local_owner"),
            ),
            "DeliveryPreview": obj(status=enum("preview_only"), provider=s, buyer_text=s),
            "Appointment": obj(
                **row,
                confirmed={"const": False},
                call_id=uid,
                listing_ref=s,
                agent=s,
                starts_at=tm,
                alternatives=array(tm),
                revision=rev,
                status=status,
                updated_at=tm,
                tz=s,
                customer=ref("Customer"),
                call=ref("Call"),
                approvals=array(ref("Approval")),
                task=ref("Task"),
                follow_up=ref("FollowUp"),
                history=array(ref("Audit")),
                delivery=ref("DeliveryPreview"),
            ),
            "QueueRow": obj(
                revision=rev,
                confirmed={"const": False},
                id=uid,
                listing_ref=s,
                status=status,
                starts_at=tm,
                owner_ref=s,
                next_action=s,
                due_at=tm,
                overdue=b,
                approval_id=uid,
            ),
            "Integration": obj(kind=s, provider=s),
            "Live": obj(
                service=enum("ava-core"), status=enum("alive"), version=enum(doc["info"]["version"])
            ),
            "Ready": obj(service=enum("ava-core"), status=enum("ready")),
            "Error": {
                "type": "object",
                "required": ["detail"],
                "properties": {
                    "detail": {"anyOf": [s, ref("ProviderError")]},
                    "request_id": s,
                },
            },
        }
    )

    schemas.update(
        {
            "ProviderError": obj(
                code=enum("provider_verification_required"),
                checks=obj(realtor_calendar=s, listing_side=s),
            ),
            "AmendmentReceipt": obj(**base, input_revision=rev),
            "CallbackReceipt": obj(
                business=s,
                callback_id=uid,
                input_revision=rev,
                duplicate=b,
                status=enum("pending_review"),
                confirmed={"const": False},
            ),
            "CallbackRow": obj(
                callback_id=uid,
                call_id=s,
                input_revision=rev,
                source=s,
                buyer=ref("Buyer"),
                status=enum("pending_review"),
                created_at=tm,
                confirmed={"const": False},
            ),
            "Reconciliation": obj(
                input_revision=rev,
                appointment_id=nullable(uid),
                approval_id=nullable(uid),
                revision=nullable(rev),
                callback_id=nullable(uid),
                event_recorded=b,
                status=enum(*status["enum"], "pending_review"),
                confirmed={"const": False},
            ),
        }
    )
    signed = {
        "viewing": ("Intake", "IntakeReceipt", "Create a fictional viewing request"),
        "amendment": (
            "Amendment",
            "AmendmentReceipt",
            "Replace the current open request and require new approvals",
        ),
        "callback": (
            "Callback",
            "CallbackReceipt",
            "Queue a callback for human review without a viewing",
        ),
        "reconcile": (
            "Reconcile",
            "Reconciliation",
            "Read current inquiry and check event association without contact details",
        ),
    }
    responses = {
        "healthz": ref("Live"),
        "readyz": ref("Ready"),
        "actions": ref("ActionReceipt"),
        "{appointment}": ref("Appointment"),
        "callbacks": array(ref("CallbackRow")),
        "{callback_id}": ref("CallbackRow"),
        "queue": array(ref("QueueRow")),
        "integrations": array(ref("Integration")),
        "{provider}": ref("Integration"),
    }

    def media(schema):
        return {"application/json": {"schema": schema}}

    errors = {
        401: "Invalid signature, timestamp, business or bearer key",
        404: "Unknown or foreign inquiry",
        409: "State, time, duplicate ID, conflicting call or slot",
        413: "Body exceeds 16384 bytes",
        415: "Expected application/json",
        422: "Invalid fields",
        500: "Internal error",
        503: "Database or readiness failure",
    }

    for route, methods in doc["paths"].items():
        for operation in methods.values():
            short = route.split("/")[-1]
            codes = {500}
            if short != "healthz":
                codes.add(503)
            if route.startswith("/v1/"):
                codes.update((401, 422))
                operation["security"] = [{"Owner": []}]
            for parameter in operation.get("parameters", []):
                if parameter["name"] == "business":
                    parameter["schema"] = enum("harbour", "cedar")
            if short in signed:
                model, reply, summary = signed[short]
                operation["summary"] = summary
                operation["security"] = [{"SignedIntake": []}]
                operation["parameters"].append(
                    {
                        "name": "X-Ava-Timestamp",
                        "in": "header",
                        "required": True,
                        "schema": {"type": "string", "pattern": "^[0-9]{1,12}$"},
                        "description": "ASCII epoch seconds within 300 seconds of server time.",
                    }
                )
                operation["requestBody"] = {
                    "required": True,
                    "content": media(ref(model)),
                }
                codes.update((413, 415))
                schema = ref(reply)
            else:
                schema = responses[short]
            if short in ("actions", "viewing", "amendment", "callback"):
                codes.add(409)
            if short in (
                "actions",
                "{appointment}",
                "{callback_id}",
                "amendment",
                "reconcile",
            ):
                codes.add(404)
            operation["responses"] = {
                "200": {"description": operation["summary"], "content": media(schema)},
                **{
                    str(code): {
                        "description": errors[code],
                        "content": media(ref("Error")),
                    }
                    for code in sorted(codes)
                },
            }
    return doc
