"""Use ONLY the pinned supplied source. No server, lifespan, driver, socket or database."""
import asyncio
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from datetime import datetime, UTC
from unittest.mock import patch, Mock
from uuid import uuid4, UUID
import zipfile

import fastapi
import pydantic
from starlette.requests import Request

if not __debug__:
    raise SystemExit('Assertions required. Run without -O.')
zip_path = Path(sys.argv[1])
digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
assert digest == '7dbc1c00211e85f18b1a8c96ee8575b56943052ea9e281b57206f0abd9d38712'
print('PASS supplied Core ZIP SHA-256', digest)
fixture = json.loads(subprocess.check_output(['node', str(Path(__file__).with_name('packets.js'))]))
tmp = tempfile.TemporaryDirectory()
with zipfile.ZipFile(zip_path) as z:
    for n in z.namelist():
        if n.startswith('Core-0.1/app/') and n.endswith('.py'):
            z.extract(n, tmp.name)
root = Path(tmp.name) / 'Core-0.1'
sys.path.insert(0, str(root))
sys.dont_write_bytecode = True
from app import models, security
from app.config import Keys

# Skip unavailable DB import only. Core's decide(), providers.available() and all SQL
# branching execute against the fake cursor below. No SQL is executed.
with patch.dict(sys.modules, {'app.database':Mock(), 'psycopg.types.json':Mock()}):
    from app import service

routes = set()
for node in ast.parse((root/'app/main.py').read_text()).body:
    for dec in getattr(node,'decorator_list',[]):
        if isinstance(dec,ast.Call) and isinstance(dec.func,ast.Attribute) and dec.func.attr in ('get','post'):
            routes.add((dec.func.attr.upper(),dec.args[0].value))
keys = Keys(owner='public-example-harbour-owner'.ljust(64,'0'), hook='public-example-harbour-hook'.ljust(64,'0'))
def request(p):
    async def receive():
        return {'type':'http.request','body':p['raw'].encode(),'more_body':False}
    headers=[(k.lower().encode(),v.encode()) for k,v in p['headers'].items()]
    return Request({'type':'http','headers':headers}, receive)
def expect_status(status, fn):
    try:
        fn()
    except fastapi.HTTPException as e:
        assert e.status_code == status
    else:
        raise AssertionError('Expected HTTP '+str(status))

seen=set()
with patch.object(security,'businesses',return_value={'harbour':keys}), patch.object(security.time,'time',return_value=fixture['clock']):
    for pair in fixture['packets']:
        p=pair['packet']
        path=p['path'].replace('/harbour/','/{business}/')
        if path.endswith('/viewing'):
            raw=asyncio.run(security.signed_body('harbour',request(p)))
            data=models.Intake.model_validate_json(raw)
            assert data.source=='fixture'
            expect_status(401, lambda: asyncio.run(security.signed_body('harbour',request(dict(p,raw=p['raw']+' ')))))
        else:
            security.authorize('harbour',request(p))
            expect_status(401, lambda: security.authorize('cedar',request(p)))
            appt=path.split('/')[4]
            UUID(appt)
            path=path.replace(appt,'{appointment}')
            if p['method']=='POST':
                d=models.Decision.model_validate_json(p['raw'])
                assert pair['response']['status']=={
                    'approve':'approved','confirm':'confirmed','counteroffer':'pending_approval',
                    'cancel':'cancelled','decline':'declined'
                }[d.action]
                seen.add(d.action)
        assert (p['method'],path) in routes
assert seen=={'approve','decline','counteroffer','confirm','cancel'}
print('PASS',len(fixture['packets']),'generated packets match supplied route decorators, owner auth, raw signed_body, Intake and Decision')
print('PASS actual security helpers reject altered bytes and wrong business')
print('PASS actual Decision accepts',sorted(seen))
for d in [{'action':'reschedule'},{'action':'approve','starts_at':'2026-12-29T19:00:00Z'},
          {'action':'approve','verified':True},{'action':'counteroffer'},{'action':'accept_counter'}]:
    try:
        models.Decision(event_id='probe',approval_id=uuid4(),**d)
    except pydantic.ValidationError:
        continue
    raise AssertionError(d)
print('PASS five invalid owner shapes rejected by supplied Decision')

class Clock(datetime):
    @classmethod
    def now(cls,tz=None):
        return datetime.fromtimestamp(fixture['clock'],tz)
class Cursor:
    def __init__(self,row):
        self.row=row
        self.rowcount=0  # follow-up is not due in these fixtures
    def execute(self,sql,params):
        if 'SELECT a.*' in sql:
            self.value=dict(self.row)
        elif 'SELECT provider,settings' in sql:
            self.value={'provider':'fixture','settings':{}}
        elif 'INSERT INTO approval_requests' in sql:
            self.value={'id':uuid4()}
        elif sql.strip().startswith('UPDATE '):
            self.value=None
        else:
            raise AssertionError(sql)
        return self
    def fetchone(self):
        return self.value

def decide(status,action,stale=False):
    id_,approval=uuid4(),uuid4()
    row={'id':id_,'approval_id':approval,'revision':1,'status':status,
         'approval_status':'approved' if status in ('approved','confirmed') else 'pending',
         'starts_at':datetime(2026,12,29,19,tzinfo=UTC)}
    command=models.Decision(event_id='decision',approval_id=uuid4() if stale else approval,action=action,
        starts_at=datetime(2026,12,29,21,tzinfo=UTC) if action=='counteroffer' else None)
    try:
        a,_=service.decide(Cursor(row),'harbour',id_,command)
        return [200,a['status'],a['revision']]
    except fastapi.HTTPException as exc:
        return [exc.status_code]
with patch.object(service,'datetime',Clock):
    for case in fixture['matrix']:
        result=decide(case['status'],case['action'])
        assert result==case['result'],(case,result)
    assert decide('pending_approval','approve',True)==[409]
    assert decide('approved','confirm')==[200,'confirmed',1]
assert len(fixture['matrix'])==30
print('PASS 30/30 JS state/action outcomes match supplied service.decide using a fake cursor, no SQL')
print('PASS stale approval rejected by supplied decide')
print('GAP supplied decide accepts owner approval plus fixture calendar without listing or travel proof')
print('Python',sys.version.split()[0],'FastAPI',fastapi.__version__,'Pydantic',pydantic.__version__)
tmp.cleanup()
