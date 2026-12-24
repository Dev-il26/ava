"""HTTP through Showing and Core with independent, read-only PostgreSQL assertions."""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from http.client import HTTPConnection
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'core'))
from tests.client import send, get, act

if (not __debug__ or os.getenv('AVA_DISPOSABLE_FIXTURES') != 'yes'
        or os.environ.get('PGHOST') != '127.0.0.1' or os.environ.get('PGPORT') != '56434'):
    raise SystemExit('Requires disposable Linux harness, assertions enabled')

fixture = sys.argv[1] == 'fixture'
scenario = 'fixture' if fixture else 'default'
db = psycopg.connect(host='127.0.0.1', port=56434, dbname='ava_core', user='postgres',
                      autocommit=True, row_factory=dict_row, options='-c default_transaction_read_only=on')
def one(sql,args):
    rows = db.execute(sql,args).fetchall()
    assert len(rows) == 1
    return rows[0]

def uid():
    return str(uuid4())

def desk(path, body=None, expected=200, drop=False, origin='http://127.0.0.1:8784'):
    c = HTTPConnection('127.0.0.1',8784,timeout=10)
    headers={'X-AVA-Desk':'lab-v3','Origin':origin,'Content-Type':'application/json'}
    try:
        c.request('POST' if body is not None else 'GET','/desk/'+path,
                  None if body is None else json.dumps(body),headers)
        r=c.getresponse()
        assert r.status==expected, (path,r.status,expected)
        if drop:  # discard the entire reply body after successful delivery
            return
        raw=r.read()
        assert all(os.environ[k].encode() not in raw for k in ['HARBOUR_OWNER','HARBOUR_HOOK'])
        data=json.loads(raw)
        assert data['confirmed'] is False
        return data
    finally:
        c.close()

def check(label):
    print('PASS',scenario,label,flush=True)

def confirm_row(a, status):
    ident=a['id']
    detail=get(ident)
    row=one("""SELECT a.id,a.status,a.revision,a.starts_at,r.id AS approval_id,k.input_revision
        FROM appointments a JOIN approval_requests r
        ON (a.business_id,a.id,a.revision,a.starts_at)=(r.business_id,r.appointment_id,r.revision,r.starts_at)
        JOIN calls k ON (a.business_id,a.call_id)=(k.business_id,k.id)
        WHERE a.business_id='harbour' AND a.id=%s""",(ident,))
    assert str(row['id'])==detail['id']==ident
    assert a['confirmed'] is detail['confirmed'] is False
    assert a['status']==row['status']==detail['status']==status
    assert a['revision']==row['revision']==detail['revision']
    assert a['input_revision']==row['input_revision']==detail['call']['input_revision']
    assert row['starts_at']==datetime.fromisoformat(a['starts_at'])
    assert str(row['approval_id'])==a['approval_id']==detail['approvals'][-1]['id']
    q=[x for x in desk('queue')['items'] if x['id']==ident]
    assert len(q)==int(status in ('pending_approval','approved'))
    if q:
        assert all(a[k]==q[0][k] for k in ('id','approval_id','revision','status','starts_at','confirmed'))
    print('MATCH',scenario,ident,'approval',a['approval_id'],'r'+str(a['revision']),status,'confirmed=false')
    return detail

def revision(a):
    return dict(event_id=uid(),**{k:a[k] for k in ('approval_id','revision','input_revision')})
def action(a,op,code=200,**extra):
    return desk('appointments/'+a['id']+'/actions',dict(revision(a),action=op,**extra),code)
def correct(a,choice,code=200):
    return desk('appointments/'+a['id']+'/amendment',dict(revision(a),selection=choice),code)
def intake():
    return dict(event_id=uid(),call_id=uid(),selection=choice)
def now(a):
    return desk('appointments/'+a['id'])

day=(datetime.now(UTC)+timedelta(days=20)).date().isoformat()
choice=dict(buyer='b1',realtor='r1',listing='FIC-HAM-100',day=day,start='14:00')
restart = Path(sys.argv[2])
if fixture:
    saved=json.loads(restart.read_text())
    recovered=desk('appointments/'+saved['id'])
    assert saved == {k:recovered[k] for k in saved}
    confirm_row(recovered,'cancelled')
    check('identical cancelled appointment, approval and revision after PostgreSQL and Core restart')
data=intake()
desk('viewings',data,drop=True)
replay=desk('viewings',data)
assert replay['duplicate'] is True
a=replay['detail']
assert one("SELECT count(*) AS n FROM calls WHERE business_id='harbour' AND external_id=%s",(data['call_id'],))['n']==1
assert len(confirm_row(a,'pending_approval')['history'])==1
check('lost response and exact replay create one call, one appointment, one audit')
approved=action(a,'approve')['detail']
proof=confirm_row(approved,'approved')
deadline=datetime.fromisoformat(approved['owner_deadline'])
assert deadline-datetime.fromisoformat(proof['approvals'][-1]['decided_at'])==timedelta(minutes=30)
check('owner deadline derived from current decision')
if fixture:
    command=dict(revision(approved),action='confirm')
    path='appointments/'+a['id']+'/actions'
    sim=desk(path,command)['detail']
    confirm_row(sim,'confirmed')
    assert desk(path,command)['duplicate']
    stored=one("""SELECT * FROM confirmation_checks WHERE business_id='harbour' AND
        appointment_id=%s AND approval_id=%s""",(sim['id'],sim['approval_id']))
    assert stored['revision']==sim['revision'] and stored['agent']==sim['agent']
    assert stored['listing_ref']==sim['listing_ref'] and stored['starts_at']==datetime.fromisoformat(sim['starts_at'])
    assert stored['ends_at']-stored['starts_at']==timedelta(minutes=30)
    assert stored['verified_at']<stored['expires_at']<=stored['verified_at']+timedelta(minutes=5)
    assert stored['proofs']['realtor_calendar']['travel_verified'] is True
    assert stored['proofs']['listing_side']['decision']=='approved'
    check('fixture-only simulation, matching proof interval, travel, listing, deadline and replay')
    correct(sim,choice,409)
    action(sim,'counteroffer',409,slot=dict(day=day,start='15:00'))
    cancel=action(sim,'cancel')['detail']
    confirm_row(cancel,'cancelled')
    assert desk(path,command,409)['detail']['status']=='cancelled'
    assert now(sim)['confirmed'] is False
    check('post-simulation correction and move blocked, stale confirmation replay after cancel denied')
else:
    denied=action(approved,'confirm',409)
    assert denied['error']=='provider_verification_required'
    assert denied['checks']=={'realtor_calendar':'unconfigured','listing_side':'unconfigured'}
    assert confirm_row(denied['detail'],'approved')['history']==proof['history']
    assert one('SELECT count(*) AS n FROM confirmation_checks WHERE appointment_id=%s',(a['id'],))['n']==0
    print('DENIAL',json.dumps(denied['checks'],sort_keys=True))
    check('missing proof 409 on unmodified normal Core, no false receipt or evidence')
    action(approved,'confirm',422,proofs={'listing_side':'approved'})
    desk('viewings',{**data,'business':'cedar'},422)
    desk('viewings',data,403,origin='https://example.invalid')
    root=HTTPConnection('127.0.0.1',8784,timeout=10)
    root.request('GET','/')
    with root.getresponse() as doc:
        html=doc.read()
        assert doc.status==200 and all(os.environ[k].encode() not in html
            for k in ('HARBOUR_OWNER','HARBOUR_HOOK','CEDAR_OWNER','CEDAR_HOOK','AVA_DB_PASSWORD'))
    root.close()
    check('page excludes all runtime tokens and database password')
    check('reject injected proof, tenant override and cross-origin request')
    changed=correct(approved,dict(choice,buyer='b2'))['detail']
    detail=confirm_row(changed,'pending_approval')
    assert changed['input_revision']==2 and changed['revision']==2 and changed['buyer']=='Rowan Sample'
    assert changed['starts_at']==approved['starts_at'] and changed['approval_id']!=approved['approval_id']
    assert detail['approvals'][0]['status']=='superseded' and changed['owner_deadline'] is None
    assert 'checks' not in changed and action(approved,'confirm',409)['detail']==changed
    assert action(changed,'confirm',409)['detail']['status']=='pending_approval'
    check('contact-only correction invalidates approval and old denial, stale owner action refused')
    b=action(changed,'approve')['detail']
    rotated=action(b,'refresh')['detail']
    assert rotated['revision']==3 and rotated['input_revision']==2
    assert rotated['approval_id']!=b['approval_id'] and rotated['starts_at']==b['starts_at']
    confirm_row(rotated,'pending_approval')
    check('refresh rotates approval at same instant without advancing input counter')
    moved=action(rotated,'counteroffer',slot=dict(day=day,start='16:00'))['detail']
    assert moved['revision']==4 and moved['input_revision']==2 and moved['starts_at']!=rotated['starts_at']
    confirm_row(moved,'pending_approval')
    assert correct(rotated,choice,409)['detail']==moved
    check('counteroffer rotates, stale amendment never rebased')
    def competing(realtor):
        c=HTTPConnection('127.0.0.1',8784,timeout=10)
        try:
            c.request('POST','/desk/appointments/'+a['id']+'/amendment',
                      json.dumps(dict(revision(moved),selection=dict(choice,realtor=realtor,listing='FIC-HAM-300'))),
                      {'X-AVA-Desk':'lab-v3','Content-Type':'application/json','Origin':'http://127.0.0.1:8784'})
            r=c.getresponse()
            return r.status,json.loads(r.read())
        finally:
            c.close()
    with ThreadPoolExecutor(2) as pool:
        results=list(pool.map(competing,['r1','r2']))
    assert sorted(code for code,_ in results)==[200,409]
    winner=now(moved)
    assert all(out['detail']['id']==winner['id'] and out['confirmed'] is False for _,out in results)
    assert winner['revision']==5 and winner['input_revision']==3
    confirm_row(winner,'pending_approval')
    check('concurrent corrections yield one success and one 409')
    fresh=action(winner,'approve')['detail']
    assert action(fresh,'confirm',409)['error']=='provider_verification_required'
    cancelled=action(fresh,'cancel')['detail']
    confirm_row(cancelled,'cancelled')
    action(cancelled,'approve',409)
    correct(cancelled,choice,409)
    stale=desk('viewings',data,409)
    assert stale['detail']==cancelled and stale['event_recorded'] is True
    assert now(approved)['status']=='cancelled'
    restart.write_text(json.dumps({k:cancelled[k] for k in
        ('id','approval_id','revision','input_revision','status','confirmed')}))
    check('signed reconciliation returns same cancelled ID, no revival')
    other=desk('viewings',intake())['detail']
    assert other['id']!=a['id']
    action(other,'approve',409,approval_id=a['approval_id'])
    confirm_row(action(other,'decline')['detail'],'declined')
    check('approval from another appointment rejected, decline terminal')
    # A separate writer uses the actual Core phone fixture. The desk must discover it.
    phone=json.loads((ROOT/'docs/fixtures/phone-normalized.json').read_text())
    phone.update(event_id=uid(),call_id=uid())
    intake_reply=send(phone)
    ref=intake_reply['appointment_id']
    assert any(r['id']==ref for r in desk('queue')['items'])
    found=desk('appointments/'+ref)
    assert found['approval_id']==intake_reply['approval_id']
    confirm_row(found,'pending_approval')
    act(intake_reply,'approve')
    replacement=json.loads((ROOT/'docs/fixtures/amendment.json').read_text())
    replacement.update(event_id=uid(),call_id=phone['call_id'],appointment_id=ref,approval_id=found['approval_id'])
    edit=send(replacement,path='amendment')
    stale=action(found,'approve',409)['detail']
    assert stale['approval_id']==edit['approval_id'] and stale['revision']==2 and stale['id']==ref
    confirm_row(stale,'pending_approval')
    action(stale,'cancel')
    check('external synthetic phone inquiry and external correction visible through authoritative queue and detail')
    foreign=send(dict(phone,event_id=uid(),call_id=uid()),business='cedar')
    desk('appointments/'+foreign['appointment_id'],expected=404)
    assert all(r['id']!=foreign['appointment_id'] for r in desk('queue')['items'])
    check('foreign appointment absent from queue and detail')
db.close()
