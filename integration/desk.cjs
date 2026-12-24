// Called only by gate.py with fresh credentials over an anonymous pipe. No payload logs.
'use strict';
const assert=require('node:assert/strict');
const {createInterface}=require('node:readline');
const {openSession,launch}=require('../showing/connected/host.cjs');
const input=createInterface({input:process.stdin})[Symbol.asyncIterator]();
const next=async()=>(await input.next()).value;

const sessions={},screens=[],faults=[];

const privatePattern=/[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}|[a-f0-9]{32}|review_id|appointment_id|preview_tag|event_id|call_id|fingerprint|disputed_fields|Jamie Example|5550142|example\.invalid|lab-02|hold-02|later r3|DEMO-UNIT-[78]|PRIVATE-DIVERGENCE|changed-private-example|Bearer /i;
let replies=0;
let browser,stage='configuration';
async function sync(marker){
  console.log(JSON.stringify(marker));
  assert.equal(await next(),'ready');
}
async function screen(session,width,height) {
  const context=await browser.newContext({viewport:{width,height},serviceWorkers:'block'});
  let turn;
  // Observe the exact response bytes at the managed context boundary, before fulfillment.
  const denied=await session.attach(context,raw=>{
    const data=JSON.parse(raw);
    if(privatePattern.test(raw) || data.confirmed!==false ||
      data.items?.some(row=>row.confirmed!==false || !row.integrity))faults.push('reply');
    if(data.items?.some(r=>r.integrity.held && (r.listing_ref!==null || r.starts_at!==null)))faults.push('held');
    if(stage==='integrity' && /DEMO-UNIT|2032-02/.test(raw))faults.push('dispute');
    if(data.turn)turn=data.turn;
    replies++;
  });
  const p=await context.newPage();
  screens.push({context,p,denied});
  p.setDefaultTimeout(5500);
  p.on('pageerror',()=>faults.push('page'));
  p.on('console',m=>{if(!m.text().includes('Failed to load resource'))faults.push('console');});
  p.on('request',r=>{
    if(new URL(r.url()).origin!==session.origin || privatePattern.test(r.url()+JSON.stringify(r.headers())+r.postData()))
      faults.push('request');
  });
  await p.addInitScript(()=>{
    window.copies=[];
    Object.defineProperty(navigator,'clipboard',{value:{writeText:async s=>{
      if(window.deny)throw Error();
      window.copies.push(s);
    }}});
  });
  const q=css=>p.locator(css);
  const ready=async()=>{await q('.layout[aria-busy=false]').waitFor();};
  const click=async name=>{
    await p.getByRole('button',{name,exact:true}).click();
    await ready();
  };
  const fit=async()=>assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  const choose=async name=>{
    await q('.row').filter({hasText:name}).click();
    await ready();
    await fit();
  };
  const request=async(op,extra={})=>p.evaluate(async data=>(await fetch('/desk',{
    method:'POST',headers:{'Content-Type':'application/json','X-Workspace':'review-v1'},
    body:JSON.stringify(data)})).status,{op,turn,...extra});
  const copies=()=>p.evaluate(()=>window.copies);
  const preview=async()=>{
    await p.bringToFront();
    await click('Preview note');
    assert.ok(await q('#draft').isVisible());
    const text=await q('#text').innerText();
    assert.match(text,/SIMULATION ONLY · Customer confirmed=false/);
    assert.doesNotMatch(text,privatePattern);
    await fit();
    return text;
  };
  const held=async()=>{
    assert.match(await q('.hold h3').innerText(),/Conflicting information · review required/);
    assert.equal(await q('#body .actions button').count(),0);
    assert.ok(await q('.summary').isHidden());
    assert.equal(await q('#text').textContent(),'');
    assert.doesNotMatch(await q('#body').innerText(),/DEMO-HOLD|PRIVATE-DIVERGENCE/);
  };
  await p.goto(session.origin);
  await ready();
  await fit();
  return {p,q,ready,click,choose,request,copies,preview,held};
}
(async()=>{
  const {keys,cedar}=JSON.parse(await next());
  const config={business:'harbour',reviewer:'alice',key:keys.alice};
  setTimeout(()=>{console.error('FAIL timeout',stage);process.exit(1);},75000).unref();
  for(const bad of [{key:undefined},{key:keys.bob},{business:'cedar'},{reviewer:'adjudicator'}])
    await assert.rejects(openSession({...config,...bad}));
  const inbox=[];
  sessions.alice=await openSession({...config,onEscalate:async signal=>{
    inbox.push(signal);
  }});
  sessions.bob=await openSession({...config,reviewer:'bob',key:keys.bob});
  sessions.observer=await openSession({...config,reviewer:'observer',key:keys.observer});
  sessions.cedar=await openSession({business:'cedar',reviewer:'alice',key:cedar});
  const s=sessions.alice;
  const h={'x-workspace':'review-v1','content-type':'application/json','sec-fetch-site':'same-origin',origin:s.origin};
  for(const extra of [{origin:'http://127.0.0.1:1'},{origin:''},{'x-workspace':''},{'sec-fetch-site':'cross-site'}])
    assert.equal((await s.relay('/desk','POST',{...h,...extra},'{"op":"load"}')).status,403);
  assert.equal((await fetch(s.origin+'/desk')).status,401);
  browser=await launch();
  stage='integrity';
  const a=await screen(s,1360,885);
  assert.equal(await a.q('.row').count(),1);
  assert.equal(await a.q('#who').innerText(),'Human review');
  for(const generation of [1,2]){
    await a.held();
    assert.doesNotMatch(await a.p.content(),/DEMO-UNIT|2032-02/);
    for(const [op,data] of [['assign',{assignee:'alice'}],['resolve',{resolution:'handled'}],
      ['reopen'],['preview'],['copy_check'],['clear']])assert.equal(await a.request(op,data),409);
    await a.click('Escalate to adjudicator');
    assert.equal(inbox.length,generation);
    const signal=inbox.at(-1);
    assert.equal(signal.generation,generation);
    await sync(signal);
    await a.held();
    await a.click('Refresh queue');
  }
  stage='review';
  assert.match(await a.q('.owner').innerText(),/Unassigned/);
  assert.equal(await a.request('clear'),403);
  await a.click('Claim review');
  await a.click('Resolve · Referred');
  assert.equal(await a.request('preview'),403);
  await sync('resolved');
  await a.click('Refresh queue');
  await a.click('Open 1');
  stage='scope';
  const c=await screen(sessions.cedar,390,844);
  assert.equal(await c.q('.row').count(),0);
  assert.doesNotMatch(await c.p.content(),/DEMO-UNIT/);
  const o=await screen(sessions.observer,390,844);
  assert.ok(await o.q('.summary').isHidden());
  assert.equal(await o.request('preview'),403);
  assert.equal(await o.request('assign',{assignee:'alice'}),403);
  assert.doesNotMatch(await o.p.content(),/DEMO-UNIT/);
  for(const extra of [{actor:'alice'},{tenant:'cedar'},{position:0}])
    assert.equal(await a.request('preview',extra),422);
  stage='correction';
  const old=await a.preview();
  assert.match(old,/DEMO-UNIT-3\nUnit: 3/);
  await sync('correct');
  await a.click('Copy note');
  assert.deepEqual(await a.copies(),[]);
  assert.equal(await a.q('#who').innerText(),'DEMO-UNIT-4');
  const note=await a.preview();
  const current=/CURRENT REQUEST · Revision 2\nProperty: DEMO-UNIT-4\nUnit: 4\nTime: Feb 4, 2032.*10:30.*GMT-5 · America\/Toronto/i;
  assert.match(note,current);
  assert.match(note,/SUPERSEDED · DO NOT USE · Revision 1\nProperty: DEMO-UNIT-3\nUnit: 3\nTime: Feb 3, 2032.*2:00.*GMT-5 · America\/Toronto/i);
  assert.match(note,/No booking or access verified/);
  await a.click('Copy note');
  assert.deepEqual(await a.copies(),[note]);
  const b=await screen(sessions.bob,1360,885);
  const bob=await b.preview();
  assert.match(bob,current);
  assert.match(bob,/Prior details: Unavailable/);
  assert.doesNotMatch(bob,/SUPERSEDED|DEMO-UNIT-3|Feb 3,/);
  await b.click('Copy note');
  assert.deepEqual(await b.copies(),[bob]);
  stage='held copy';
  assert.equal(await a.preview(),note);
  await sync('hold');
  await a.click('Copy note');
  assert.deepEqual(await a.copies(),[note]);
  await a.held();
  assert.doesNotMatch(await a.q('#body').innerText(),/DEMO-UNIT/);
  await sync('blocked');
  await a.click('Refresh queue');
  assert.match(await a.q('#body').innerText(),/Transfer still locked/);
  assert.ok(await a.q('.summary').isHidden());
  stage='leak scan';
  for(const {p,context,denied} of screens){
    assert.deepEqual(denied,[]);
    stage='cookies';
    assert.deepEqual(await context.cookies(),[]);
    stage='page storage';
    assert.equal(await p.evaluate(async()=>(await indexedDB.databases()).length),0);
    assert.equal(await p.evaluate(()=>sessionStorage.length+localStorage.length),0);
    stage='markup';
    assert.doesNotMatch(await p.content(),privatePattern);
  }
  assert.ok(replies>30);
  assert.deepEqual(faults,[]);
  const ports=Object.values(sessions).map(x=>Number(new URL(x.origin).port));
  console.log(JSON.stringify({ports,version:browser.version(),replies}));
})().catch(e=>{
  const line=e.stack.match(/desk\.cjs:(\d+)/)?.[1] || '0';
  console.error('FAIL desk '+line);
  process.exitCode=1;
}).finally(async()=>{
  await browser?.close();
  for(const session of Object.values(sessions))await session.close();
  process.stdin.destroy();
});
