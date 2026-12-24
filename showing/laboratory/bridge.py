"""Local, single-tenant AVA showing adapter. No durable state or provider registry."""
import hashlib
import hmac
import json
import os
import time
from datetime import UTC, date, datetime, timedelta
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field

ORIGIN = 'http://127.0.0.1:8784'
TENANT = 'harbour'
PREFIX = '/v1/' + TENANT
TORONTO = ZoneInfo('America/Toronto')
HERE = Path(__file__).resolve().parent
BUYERS = {
    'b1': ('Jamie Example', '+19055550177'),
    'b2': ('Rowan Sample', '+19055550178'),
}
app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)


class Problem(Exception):
    def __init__(self, code, error, **extra):
        self.code = code
        self.body = dict(error=error, **extra, confirmed=False)


def refuse(code, error, **extra):
    raise Problem(code, error, **extra)


def bound(data):
    if not isinstance(data, dict) or data.get('confirmed') is not False:
        refuse(502, 'Unsafe Core response')
    return data


def request_core(path, body=None):
    """Only fixed loopback targets. No redirect handling or inherited proxy."""
    signed = path.startswith('/webhooks/')
    raw = None if body is None else json.dumps(body, ensure_ascii=False, separators=(',', ':')).encode()
    for attempt in range(2):
        headers = {'Content-Type': 'application/json'}
        if signed:
            stamp = str(int(time.time()))
            headers['X-Ava-Timestamp'] = stamp
            headers['X-Ava-Signature'] = hmac.new(
                os.environ['HARBOUR_HOOK'].encode(),
                f'{TENANT}.{stamp}.'.encode('ascii') + raw, hashlib.sha256
            ).hexdigest()
        else:
            headers['Authorization'] = 'Bearer ' + os.environ['HARBOUR_OWNER']
        connection = HTTPConnection('127.0.0.1', 8000, timeout=5)
        try:
            connection.request('GET' if raw is None else 'POST', PREFIX + path, raw, headers)
            response = connection.getresponse()
            status, payload = response.status, response.read()
            if status < 500:
                data = json.loads(payload)
                if status == 200:
                    return data
                if status == 409:
                    reason = data.get('detail')
                    if isinstance(reason, dict) and reason.get('code') == 'provider_verification_required':
                        checks = {k: reason.get('checks', {}).get(k, 'missing')
                                  for k in ('realtor_calendar', 'listing_side')}
                        refuse(409, 'provider_verification_required', checks=checks)
                    refuse(409, 'Core conflict. Review the current record.',
                           reason=reason if isinstance(reason, str) else 'conflict')
                if status in (401, 404, 413, 415, 422):
                    refuse(status, 'Core rejected this request')
                refuse(502, 'Unexpected Core response')
        except (HTTPException, OSError, ValueError):
            pass
        finally:
            connection.close()
        if not attempt:
            time.sleep(0.1)
    refuse(503, 'Reply uncertain. Reread the queue before making a new request.')


def current(appointment):
    key = str(UUID(str(appointment)))
    a = bound(request_core('/appointments/' + key))
    if a['business_id'] != TENANT or a['id'] != key or a['call']['business_id'] != TENANT:
        refuse(502, 'Core identity mismatch')
    approvals = [r for r in a['approvals'] if (
        r['business_id'] == TENANT and r['appointment_id'] == key
        and r['revision'] == a['revision'] and r['starts_at'] == a['starts_at'])]
    if len(approvals) != 1:
        refuse(502, 'No unique current approval')
    row = approvals[0]
    deadline = None
    if a['status'] == 'approved' and row['source'] == 'local_owner_v2' and row['decided_at']:
        deadline = min(datetime.fromisoformat(row['decided_at']) + timedelta(minutes=30),
                       datetime.fromisoformat(a['starts_at'])).isoformat()
    # Deliberately do not forward the delivery preview, contact channels or raw call ID.
    view = dict(id=key, approval_id=row['id'], revision=a['revision'],
                input_revision=a['call']['input_revision'], status=a['status'],
                listing_ref=a['listing_ref'], agent=a['agent'], starts_at=a['starts_at'],
                buyer=a['customer']['full_name'], history=a['history'],
                owner_deadline=deadline, confirmed=False)
    return view, a


class Model(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Slot(Model):
    day: date
    start: str = Field(pattern=r'^1[0-7]:(00|30)$')

    def instant(self):
        return datetime.fromisoformat(f'{self.day}T{self.start}:00').replace(tzinfo=TORONTO).isoformat()


class Selection(Slot):
    buyer: Literal['b1','b2']
    listing: Literal['FIC-HAM-100','FIC-HAM-200','FIC-HAM-300']
    realtor: Literal['r1','r2']

    def replacement(self):
        name, phone = BUYERS[self.buyer]
        return dict(buyer=dict(full_name=name, phone=phone, email=self.buyer+'@example.invalid'),
                    listing_ref=self.listing, agent=self.realtor, slots=[self.instant()])


class Intake(Model):
    event_id: UUID
    call_id: UUID
    selection: Selection


class Revision(Model):
    event_id: UUID
    approval_id: UUID
    revision: int = Field(strict=True, ge=1)
    input_revision: int = Field(strict=True, ge=1)


class Amendment(Revision):
    selection: Selection


class Action(Revision):
    action: Literal['approve','decline','confirm','counteroffer','cancel','refresh','escalate']
    slot: Slot | None = None


@app.middleware('http')
async def local_only(request: Request, call_next):
    h = request.headers
    if (os.getenv('AVA_DISPOSABLE_FIXTURES') != 'yes'
            or request.client is None or request.client.host != '127.0.0.1'
            or h.getlist('host') != ['127.0.0.1:8784']
            or ('origin' in h and h.getlist('origin') != [ORIGIN])
            or h.get('sec-fetch-site','none') not in ('same-origin','none')
            or (request.url.path != '/' and h.get('x-ava-desk') != 'lab-v3')
            or (request.method != 'GET' and
                (h.getlist('origin') != [ORIGIN] or h.get('content-type') != 'application/json'))):
        return JSONResponse({'error':'Local lab only','confirmed':False}, 403)
    try:
        response = await call_next(request)
    except Exception:
        response = JSONResponse({'error':'Local service error','confirmed':False}, 500)
    response.headers.update({'Cache-Control':'no-store', 'X-Content-Type-Options':'nosniff',
        'Referrer-Policy':'no-referrer','Content-Security-Policy':"frame-ancestors 'none'"})
    return response


@app.exception_handler(Problem)
async def failure(request, exc):
    return JSONResponse(exc.body, exc.code)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({'error':'Invalid lab fields','confirmed':False}, 422)


@app.get('/')
def page():
    return HTMLResponse((HERE/'desk.html').read_text(encoding='utf8'))


@app.get('/desk/queue')
def queue():
    items = request_core('/queue')
    return {'confirmed':False,'items':[bound(row) for row in items]}


@app.get('/desk/appointments/{appointment}')
def read(appointment: UUID):
    return current(appointment)[0]


def complete(receipt, target=None, identity=None):
    bound(receipt)
    key = receipt['appointment_id']
    if receipt['business'] != TENANT or (target is not None and key != str(target)):
        refuse(502, 'Receipt identity mismatch')
    view, a = current(key)
    if identity and (a['call']['external_id'], a['call']['source']) != identity:
        refuse(502, 'Inquiry identity mismatch')
    if any(receipt[k] != view[k] for k in ('approval_id','revision','status')):
        refuse(409, 'Record changed during reread', detail=view)
    return dict(confirmed=False, duplicate=receipt['duplicate'], detail=view)


@app.post('/desk/viewings')
def create(cmd: Intake):
    call, event = str(cmd.call_id), str(cmd.event_id)
    body = dict(call_id=call, event_id=event, source='fixture',
                input_revision=1, **cmd.selection.replacement())
    try:
        receipt = request_core('/webhooks/viewing', body)
    except Problem as conflict:
        if conflict.code in (409,503):
            # Reconciliation identifies an inquiry, never a successful payload match.
            try:
                lookup = bound(request_core('/webhooks/reconcile', dict(
                    kind='reconcile', source='fixture', call_id=call, event_id=event)))
                if lookup.get('appointment_id'):
                    view, a = current(lookup['appointment_id'])
                    if (a['call']['external_id'],a['call']['source']) == (call,'fixture'):
                        conflict.body.update(detail=view,event_recorded=lookup['event_recorded'])
            except Problem:
                pass
        raise
    return complete(receipt, identity=(call,'fixture'))


def execute(appointment, cmd):
    view, a = current(appointment)
    if (str(cmd.approval_id),cmd.revision,cmd.input_revision) != (
            view['approval_id'],view['revision'],view['input_revision']):
        refuse(409,'Stale revision. Review before retrying.',detail=view)
    data = dict(event_id=str(cmd.event_id),approval_id=view['approval_id'])
    if isinstance(cmd, Amendment):
        if view['status'] not in ('pending_approval','approved'):
            refuse(409,'Closed or simulated viewing. Manual review required.',detail=view)
        call = a['call']
        data.update(cmd.selection.replacement(), appointment_id=str(appointment),
                    call_id=call['external_id'],source=call['source'],
                    expected_revision=view['revision'],input_revision=view['input_revision']+1)
        path = '/webhooks/amendment'
    else:
        if (cmd.action == 'counteroffer') != (cmd.slot is not None):
            refuse(422, 'Only counteroffers take a slot')
        data['action'] = cmd.action
        if cmd.slot:
            data['starts_at'] = cmd.slot.instant()
        path = f'/appointments/{appointment}/actions'
    try:
        receipt = request_core(path, data)
    except Problem as problem:
        if problem.code in (409,503):
            latest, _ = current(appointment)
            if (latest['revision'],latest['status']) != (view['revision'],view['status']):
                problem.body.pop('checks',None)
                problem.body['error'] = 'Record changed. Review the current detail.'
            problem.body['detail'] = latest
        raise
    return complete(receipt, appointment, (a['call']['external_id'],a['call']['source']))


@app.post('/desk/appointments/{appointment}/actions')
def action(appointment: UUID, cmd: Action):
    return execute(appointment,cmd)


@app.post('/desk/appointments/{appointment}/amendment')
def amend(appointment: UUID, cmd: Amendment):
    return execute(appointment,cmd)
