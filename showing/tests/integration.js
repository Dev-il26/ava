'use strict';
const assert=require('node:assert/strict'),crypto=require('node:crypto');
const C=require('../src/contract'),D=require('../src/desk');
const {intake:e,west,revision}=require('./fixtures.json');
const body=D.request(e), biz='harbour';
const fail=(promise,status)=>assert.rejects(promise,err=>err.status===status);
const tests=[],test=(name,fn)=>tests.push([name,fn]);
const signed=(b=body)=>C.signed(biz,b);
const send=(m,a,action,event_id=C.uuid(),extra={})=>m.handle(C.owner(biz,a.id,
  {action,event_id,approval_id:C.current(a).id,...extra}));
const detail=async(d,event=e)=>(await d.submit(event)).detail;
async function approved(d,event=e){return (await d.act(await detail(d,event),'approve')).detail;}
async function checks(d,a){ for(const k of ['listing','calendar']) await d.receive(d.issue(a,k)); }
test('Toronto winter, summer, missing and repeated hours',()=>{
 assert.equal(body.slots[0],'2026-12-29T14:00:00-05:00');
 assert.equal(D.toronto('2027-07-14','14:30'),'2027-07-14T14:30:00-04:00');
 for(const [day,t] of [['2027-03-14','02:30'],['2027-11-07','01:30'],['2027-02-29','14:30'],[e.date,'14:15']])
   assert.throws(()=>D.toronto(day,t),x=>x.status===422);
});
test('signed fixture matches independent Node HMAC and Core wire names',async()=>{
 const p=await signed(), h=p.headers;
 assert.equal(p.path,'/v1/harbour/webhooks/viewing');
 assert.equal(h['X-Ava-Signature'],crypto.createHmac('sha256','public-example-harbour-hook'.padEnd(64,'0'))
 .update('harbour.'+h['X-Ava-Timestamp']+'.'+p.raw).digest('hex'));
 assert.deepEqual(Object.keys(body).sort(),['agent','buyer','call_id','event_id','listing_ref','slots','source']);
});
test('bad signature, signed tenant swap, stale clock, altered raw bytes, media type and size',async()=>{
 const m=C.mock(),p=await signed();
 await fail(m.handle({...p,headers:{...p.headers,'X-Ava-Signature':'bad'}}),401);
 await fail(m.handle({...p,path:p.path.replace('harbour','cedar')}),401);
 await fail(m.handle(await C.signed(biz,body,C.demoNow-301000)),401);
 await fail(m.handle({...p,raw:p.raw+' '}),401);
 await fail(m.handle({...p,headers:{...p.headers,'Content-Type':'text/plain'}}),415);
 await fail(m.handle({...p,raw:'x'.repeat(16385)}),413);
 assert.equal((await m.handle(p)).duplicate,false);
});
test('unknown fields, source, phone, unaligned, duplicate, naive, expired or excessive slots rejected',async()=>{
 const m=C.mock(),slot=body.slots[0];
 for(const changes of [{source:'vapi'},{notes:'x'},{buyer:{...body.buyer,phone:'905'}},
   ...[[],[slot,slot],[slot,'2026-12-29T19:00:00Z'],[slot.slice(0,19)],[slot.replace(':00:',':15:')],
   ['2025-12-29T14:00:00Z'],[slot,slot,slot,slot]].map(slots=>({slots}))])
   await fail(m.handle(await signed({...body,...changes})),422);
});
test('owner auth, tenant separation, missing resources, unsupported endpoints',async()=>{
 const m=C.mock(),r=await m.handle(await signed()),p=C.owner(biz,r.appointment_id);
 await fail(m.handle({...p,headers:{}}),401);
 await fail(m.handle(C.owner('cedar',r.appointment_id)),404);
 await fail(m.handle({...p,path:p.path+'/reschedule'}),404);
 await fail(m.handle(C.owner(biz,'no-uuid')),422);
 assert.equal((await m.handle(await C.signed('cedar',body))).duplicate,false);
});
test('five concurrent copies produce one appointment, audit and original receipt',async()=>{
 const d=D.create(),results=await Promise.all(Array.from({length:5},()=>d.submit(e)));
 assert.equal(results.filter(x=>!x.receipt.duplicate).length,1);
 assert.equal(d.rows().length,1);assert.equal(d.rows()[0].history.length,1);
});
test('equivalent UTC and normalized buyer fields deduplicate, changed content and call reuse conflict',async()=>{
 const m=C.mock();await m.handle(await signed());
 assert((await m.handle(await signed({...body,buyer:{...body.buyer,email:body.buyer.email.toUpperCase()},
   slots:['2026-12-29T19:00:00Z']}))).duplicate);
 await fail(m.handle(await signed({...body,agent:'r2'})),409);
 await fail(m.handle(await signed({...body,event_id:'changed'})),409);
});
test('receipt follows phone identity and corrections update detail',async()=>{
 const m=C.mock(),p=await m.handle(await signed());
 const r=await m.handle(await signed({...body,event_id:'new',call_id:'next',buyer:{...body.buyer,full_name:'Alex Example'}}));
 assert.equal(r.customer_id,p.customer_id);assert(!r.customer_created);
 assert.equal((await m.handle(C.owner(biz,p.appointment_id))).customer.full_name,'Alex Example');
});
test('action retry deduplicates, target reuse fails, failed operation leaves event ID free',async()=>{
 const m=C.mock(),d=D.create(biz,m),a=await detail(d),b=await detail(d,west);
 await fail(send(m,a,'confirm','decision'),409);
 await send(m,a,'approve','decision');assert((await send(m,a,'approve','decision')).duplicate);
 await fail(send(m,b,'approve','decision'),409);
 assert.equal((await d.refresh(a.id)).history.length,2);
});
test('only counteroffer takes a new time and it must differ and be future',async()=>{
 const m=C.mock(),a=await detail(D.create(biz,m));
 for(const action of ['approve','cancel','reschedule','reject','decline','confirm'])
   await fail(send(m,a,action,'id',{starts_at:a.starts_at}),422);
 await fail(send(m,a,'counteroffer'),422);
 for(const starts_at of [a.starts_at,'2026-11-01T18:00:00Z'])
   await fail(send(m,a,'counteroffer','id',{starts_at}),409);
});
test('counteroffer creates a fresh pending approval, no buyer acceptance endpoint',async()=>{
 const d=D.create(),a=await detail(d),r=(await d.act(a,'counter',revision)).detail;
 assert.equal(r.revision,2);assert.equal(r.approvals[0].status,'superseded');assert.equal(C.current(r).status,'pending');
 assert.equal(r.starts_at,'2026-12-29T21:00:00.000Z');await fail(d.act(r,'accept_counter'),422);
});
test('reschedule invalidates owner, CRM and both proofs, stale approval and callback rejected',async()=>{
 const m=C.mock(),d=D.create(biz,m),a=await approved(d);
 await checks(d,a);await d.receive(d.issue(a,'crm'));const delayed=d.issue(a,'listing');
 assert(d.inspect(a).ready);
 const b=(await d.act(a,'reschedule',revision)).detail;
 assert.equal(b.status,'pending_approval');assert.notEqual(C.current(b).id,C.current(a).id);
 for(const k of ['ready','crm','listing','calendar'])assert.equal(d.inspect(b)[k],false);
 await fail(send(m,a,'approve'),409);await fail(d.receive(delayed),409);
 await fail(d.act(a,'approve'),409);await fail(d.act(b,'confirm'),409);
 assert.throws(()=>d.inspect(a),x=>x.status===409);
});
test('returning to the original time never reuses revision one',async()=>{
 const d=D.create(),a=await approved(d),p=d.issue(a,'calendar');await checks(d,a);
 const b=(await d.act(a,'reschedule',revision)).detail,c=(await d.act(b,'counter',{date:e.date,time:e.time})).detail;
 assert.equal(c.revision,3);assert.equal(c.starts_at,a.starts_at);await fail(d.receive(p),409);
 const latest=(await d.act(c,'approve')).detail;await fail(d.act(latest,'confirm'),409);
});
test('CRM acknowledgement and replay do not authorize any showing',async()=>{
 const d=D.create(),a=await detail(d),p=d.issue(a,'crm');await d.receive(p);
 assert((await d.receive(p)).duplicate);assert(d.inspect(a).crm);assert(!d.inspect(a).ready);
 await fail(d.act(a,'confirm'),409);assert.equal(d.rows()[0].history.length,1);
});
test('neither provider alone is enough, denial never counts',async()=>{
 for(const k of ['listing','calendar']){
   const d=D.create(),a=await approved(d);await d.receive(d.issue(a,k));await fail(d.act(a,'confirm'),409);
   await d.receive(d.issue(a,k==='listing'?'calendar':'listing',false));await fail(d.act(a,'confirm'),409);
 }
});
test('wrong property, time, agent, business, appointment, revision or approval fails closed',async()=>{
 const d=D.create(),a=await approved(d);
 for(const k of Object.keys(D.binding(a))){
  const p=d.issue(a,'listing');await fail(d.receive({...p,[k]:'other'}),401);
 }
 const b={...a,listing_ref:'FIC-HAM-300'};await fail(d.receive(d.issue(b,'listing')),409);
 const other={...a,starts_at:'2026-12-29T23:00:00.000Z',approvals:a.approvals.map(r=>({...r,starts_at:'2026-12-29T23:00:00.000Z'}))};
 await fail(d.receive(d.issue(other,'calendar')),409);
 assert(!d.inspect(a).ready);
});
test('unknown event, wrong issuer and altered authority cannot grant access',async()=>{
 const d=D.create(),a=await approved(d),p=d.issue(a,'calendar');
 for(const patch of [{event_id:'bogus'},{source:'fixture-crm'},{authorized:false},{travel:false},{available:false}])
  await fail(d.receive({...p,...patch}),401);
 assert(!d.inspect(a).calendar);
});
test('full interval, account scope, issuer reference, check time and expiry bind both proofs',async()=>{
 const d=D.create(),a=await approved(d),b=D.binding(a);
 assert.equal(Date.parse(b.ends_at)-Date.parse(b.starts_at),1800000);
 for(const kind of ['calendar','listing']){
  const p=d.issue(a,kind);
  assert(D.validProof(p,kind,b,C.demoNow));
  for(const patch of [{account:'cedar/other'},{provider_ref:''},{expires_at:C.demoNow},
    {checked_at:C.demoNow+1},{expires_at:NaN},{checked_at:null},{ends_at:b.starts_at},
    {authorized:false},{allowed:false},{kind:'crm'},{listing_ref:'FIC-HAM-100-UNIT-2'}])
    assert(!D.validProof({...p,...patch},kind,b,C.demoNow));
 }
});
test('expired evidence, delayed callback and future-dated evidence block confirmation',async()=>{
 let now=C.demoNow;const clock=()=>now,d=D.create(biz,C.mock(clock),clock),a=await approved(d);
 await checks(d,a);const p=d.issue(a,'listing');assert(d.inspect(a).ready);
 now--;await fail(d.receive(p),409);await fail(d.act(a,'confirm'),409);
 now=C.demoNow+300000;await fail(d.receive(p),409);await fail(d.act(a,'confirm'),409);
 await checks(d,a);assert(d.inspect(a).ready);
});
test('replayed historical confirmation after cancellation cannot re-open the record',async()=>{
 const m=C.mock(),d=D.create(biz,m),a=await approved(d);await checks(d,a);
 const b=(await d.act(a,'confirm',{eventId:'one-confirm'})).detail;
 await d.act(b,'cancel');
 const receipt=await send(m,a,'confirm','one-confirm');assert(receipt.duplicate);
 assert.equal(receipt.status,'confirmed');const latest=await d.refresh(a.id);
 assert.equal(latest.status,'cancelled');assert.equal(latest.history.length,4);
 assert.equal(d.inspect(latest).simulated,false);
});
test('late grant cannot overwrite a more recent denial, identical replay remains inert',async()=>{
 const d=D.create(),a=await approved(d),p=d.issue(a,'listing'),delayed=d.issue(a,'listing');
 await d.receive(p);await d.receive(d.issue(a,'listing',false));await fail(d.receive(delayed),409);
 assert((await d.receive(p)).duplicate);assert(!d.inspect(a).listing);
});
test('positive path is explicitly simulated, delivery stays preview only and confirmed cannot move',async()=>{
 const d=D.create(),a=await approved(d);await checks(d,a);assert(d.inspect(a).ready);
 const r=(await d.act(a,'confirm')).detail;
 assert(d.inspect(r).simulated);assert(!d.inspect(r).actualConfirmed);assert.equal(r.delivery.status,'preview_only');
 await fail(d.act(r,'reschedule',revision),409);assert.equal((await d.act(r,'cancel')).detail.status,'cancelled');
});
test('raw Core fixture can confirm without provider proof, desk labels it unverified',async()=>{
 const m=C.mock(),d=D.create(biz,m),a=await approved(d);
 await send(m,a,'confirm');const v=d.inspect(await d.refresh(a.id));
 assert.equal(v.label,'Unverified Core status');assert(!v.simulated && !v.actualConfirmed);
});
test('cancel is terminal and old intake or approval receipts never replace latest detail',async()=>{
 const d=D.create(),a=await detail(d),opts={eventId:'approved-once'},b=(await d.act(a,'approve',opts)).detail;
 const p=d.issue(b,'listing');await d.act(b,'cancel');
 for(const type of ['approve','confirm','cancel','counter','reschedule','reject'])await fail(d.act(b,type,revision),409);
 await fail(d.receive(p),409);
 for(const r of [await d.submit(e),await d.act(a,'approve',opts)]){
  assert(r.receipt.duplicate);assert.equal(r.detail.status,'cancelled');assert.equal(r.detail.history.length,3);
 }
});
test('reject maps to terminal decline and withdraws any ability to act',async()=>{
 const d=D.create(),a=await detail(d),r=(await d.act(a,'reject')).detail;
 assert.equal(r.status,'declined');assert.equal(C.current(r).status,'declined');
 await fail(d.act(r,'approve'),409);await fail(d.act(r,'cancel'),409);
});
test('travel rechecked when another showing is confirmed after availability',async()=>{
 const d=D.create(),a=await approved(d),b=await approved(d,west);await checks(d,a);await checks(d,b);
 assert(d.inspect(b).ready);await d.act(a,'confirm');
 assert.match(d.inspect(b).slot.reason,/20 minutes/);await fail(d.act(b,'confirm'),409);
});
test('simultaneous adjacent confirmations are serialized within one desk',async()=>{
 const d=D.create(),a=await approved(d),b=await approved(d,west);await checks(d,a);await checks(d,b);
 const settled=await Promise.allSettled([d.act(a,'confirm'),d.act(b,'confirm')]);
 assert.equal(settled.filter(r=>r.status==='fulfilled').length,1);
 assert.equal(settled.find(r=>r.status==='rejected').reason.status,409);
 assert.equal(d.rows().filter(r=>r.status==='confirmed').length,1);
});
test('fixture blackout, fixed realtor event, adjacent travel and weekend block simulation',async()=>{
 for(const event of [{...west,time:'12:00'},{...e,time:'11:00'},{...e,time:'11:30'},{...e,date:'2027-01-02'}]){
   const d=D.create(),a=await approved(d,event);await checks(d,a);
   assert(!d.inspect(a).calendar);await fail(d.act(a,'confirm'),409);
 }
});
test('mock calendar veto and unique confirmed agent slot match Core',async()=>{
 const m=C.mock(undefined,['2026-12-29T19:00:00.000Z']),a=await approved(D.create(biz,m));
 await fail(send(m,a,'confirm'),409);
 const raw=C.mock(),d=D.create(biz,raw),b=await approved(d),c=await approved(d,{...west,time:e.time});
 await send(raw,b,'confirm');await fail(send(raw,c,'confirm'),409);
});
test('escalate due only once, approval denied after slot expiry',async()=>{
 let now=C.demoNow;const clock=()=>now,m=C.mock(clock),d=D.create(biz,m,clock),a=await detail(d);
 await fail(send(m,a,'escalate'),409);now+=1800000;await send(m,a,'escalate');await fail(send(m,a,'escalate'),409);
 now=Date.parse(a.starts_at);await fail(send(m,a,'approve'),409);
});
test('lost intake response recovers via same ID without duplicating row',async()=>{
 const m=C.mock();let drop=true;
 const d=D.create(biz,{handle:async p=>{const r=await m.handle(p);if(drop){drop=false;C.reject(503,'Synthetic loss');}return r;}});
 await fail(d.submit(e),503);const r=await d.submit(e);assert(r.receipt.duplicate);assert.equal(r.detail.history.length,1);
});
test('owner actions carry only Core fields and trace excludes bearer and signatures',async()=>{
 const d=D.create(),a=await approved(d);await checks(d,a);await d.act(a,'confirm');
 const trace=d.trace();assert(!/Bearer|public-example|signature/i.test(JSON.stringify(trace)));
 for(const t of trace.filter(x=>x.path && x.path.endsWith('/actions')))
  assert.deepEqual(Object.keys(t.body).sort(),['action','approval_id','event_id']);
});
(async()=>{for(const [name,fn] of tests){await fn();console.log('PASS '+name);}console.log(tests.length+' integration tests passed');})()
.catch(e=>{console.error(e);process.exitCode=1;});
