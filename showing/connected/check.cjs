// Called only by lab.py with fresh credentials over an anonymous pipe. No payload logs.
'use strict';
const assert=require('node:assert/strict');
const {createInterface}=require('node:readline');
const {openSession,launch}=require('./host.cjs');
const input=createInterface({input:process.stdin})[Symbol.asyncIterator]();
const next=async()=>(await input.next()).value;
const pass=message=>console.error('PASS '+message);
const sessions={},screens=[],faults=[];
const {writeSync}=require('node:fs');
const privatePattern=/[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}|[a-f0-9]{32}|review_id|appointment_id|preview_tag|event_id|call_id|fingerprint|disputed_fields|Jamie Example|5550142|example\.invalid|fictional-dispute-private|PRIVATE-DIVERGENCE|changed-private-example|Bearer /i;
let replies=0;
let browser,stage='configuration';
async function sync(marker){
  console.log(marker);
  assert.equal(await next(),'ready');
}
async function screen(session,width,height,headed=false) {
  const context=await browser.newContext({viewport:{width,height},serviceWorkers:'block'});
  let turn;
  // Observe the exact response bytes at the managed context boundary, before fulfillment.
  const denied=await session.attach(context,raw=>{
    const data=JSON.parse(raw);
    if(privatePattern.test(raw) || data.confirmed!==false ||
      data.items?.some(row=>row.confirmed!==false || !row.integrity))faults.push('reply');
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
  if(!headed)await fit();
  return {p,q,ready,click,choose,request,copies,preview,held};
}
(async()=>{
  const {keys,cedar,headed}=JSON.parse(await next());
  const config={business:'harbour',reviewer:'alice',key:keys.alice};
  if(headed){
    sessions.alice=await openSession(config);
    browser=await launch(false);
    const a=await screen(sessions.alice,1360,885,true);
    await new Promise(resolve=>a.p.once('close',resolve));
    return;
  }
  setTimeout(()=>{console.error('FAIL timeout',stage);process.exit(1);},75000).unref();
  for(const bad of [{key:undefined},{key:keys.bob},{business:'cedar'},{reviewer:'adjudicator'}])
    await assert.rejects(openSession({...config,...bad}));
  const inbox=[];
  sessions.alice=await openSession({...config,onEscalate:async signal=>{
    // Separate private pipe to the server-side supervisor. No payload on stdout/stderr.
    writeSync(Number(process.env.AVA_ESCALATION_FD),JSON.stringify(signal)+'\n');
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
  stage='scoped UI';
  const o=await screen(sessions.observer,390,844);
  const c=await screen(sessions.cedar,390,844);
  const b=await screen(sessions.bob,320,720);
  const a=await screen(s,1360,885);
  assert.equal(await a.q('.row').count(),5);
  assert.equal(await c.q('.row').count(),1);
  assert.ok(await o.q('.summary').isHidden());
  assert.equal(await o.request('preview'),403);
  assert.equal(await o.request('assign',{assignee:'alice'}),403);
  assert.ok(await c.q('.summary').isHidden());
  assert.equal(await c.request('preview'),403);
  assert.doesNotMatch(await c.p.content(),/DEMO-UNIT|CEDAR-PRIVATE/);
  assert.doesNotMatch(await o.p.content(),/DEMO-UNIT/);
  assert.equal(await a.request('clear'),403);
  assert.equal(await a.request('preview',{actor:'alice'}),422);
  assert.equal(await a.request('preview',{tenant:'cedar'}),422);
  assert.equal(await a.request('preview',{position:0}),422);
  pass('managed session, origin, foreign credential, client claims, observer and no-grant writer');
  stage='correction';
  const old=await a.preview();
  assert.match(old,/DEMO-UNIT-3\nUnit: 3/);
  assert.match(old,/Prior details: Unavailable/);
  await sync('correct');
  await a.click('Copy note');
  assert.deepEqual(await a.copies(),[]);
  assert.equal(await a.q('#who').innerText(),'DEMO-UNIT-4');
  const note=await a.preview();
  assert.match(note,/CURRENT REQUEST · Revision 2\nProperty: DEMO-UNIT-4\nUnit: 4\nTime: Feb 4, 2032.*10:30.*GMT-5 · America\/Toronto/i);
  assert.match(note,/SUPERSEDED · DO NOT USE · Revision 1\nProperty: DEMO-UNIT-3\nUnit: 3\nTime: Feb 3, 2032.*2:00.*GMT-5 · America\/Toronto/i);
  await a.p.evaluate(()=>document.getElementById('copy').click());
  assert.deepEqual(await a.copies(),[]);
  await a.p.keyboard.press('Tab');
  assert.ok(await a.q('#copy').evaluate(b=>b===document.activeElement));
  await a.p.keyboard.press('Enter');
  await a.ready();
  assert.deepEqual(await a.copies(),[note]);
  await b.click('Refresh queue');
  const bob=await b.preview();
  assert.match(bob,/DEMO-UNIT-4\nUnit: 4/);
  assert.doesNotMatch(bob,/SUPERSEDED|DEMO-UNIT-3/);
  await b.click('Copy note');
  assert.deepEqual(await b.copies(),[bob]);
  pass('correction blocked stale copy, Alice superseded property/unit/time, Bob current-only, keyboard and pointer');
  stage='unknown unit and visible mismatch';
  await a.choose('UNMAPPED-UNIT-99');
  const unknown=await a.preview();
  assert.match(unknown,/Unit: Unavailable \(unknown\)/);
  assert.match(unknown,/Prior details: Unavailable/);
  await a.click('Copy note');
  assert.deepEqual(await a.copies(),[note,unknown]);
  for(const selector of ['#text','#body .kind','.row[aria-current=true] b','#body dd']){
    await a.preview();
    await a.q(selector).first().evaluate(n=>n.textContent='Changed');
    await a.click('Copy note');
    assert.equal((await a.copies()).length,2);
    assert.ok(await a.q('#draft').isHidden());
  }
  await a.preview();
  await a.p.evaluate(()=>{window.deny=true;});
  await a.click('Copy note');
  assert.match(await a.q('#notice').innerText(),/unavailable/);
  await a.p.evaluate(()=>{window.deny=false;});
  await a.preview();
  await b.choose('UNMAPPED-UNIT-99');
  await b.click('Claim review');
  await a.p.bringToFront();
  await a.click('Copy note');
  assert.equal(await a.request('preview'),403);
  assert.equal((await a.copies()).length,2);
  pass('unknown unit, visible text/selection/revision changes, clipboard denial and assignment race');
  stage='hold';
  await a.choose('DEMO-HOLD');
  await a.preview();
  await sync('hold');
  await a.click('Copy note');
  await a.held();
  for(const [op,data] of [['assign',{assignee:'alice'}],['resolve',{resolution:'handled'}],['reopen'],['preview'],['copy_check'],['clear']])
    assert.equal(await a.request(op,data),409);
  await a.click('Escalate to adjudicator');
  assert.equal(inbox.length,1);
  await sync('escalated');
  await a.click('Refresh queue');
  await a.held();
  await a.click('Escalate to adjudicator');
  assert.equal(inbox[1].review_id,inbox[0].review_id);
  assert.equal(inbox[1].generation,2);
  assert.equal(inbox[1].revision,inbox[0].revision+1);
  await sync('adjudicate');
  await a.held();
  await a.click('Refresh queue');
  assert.match(await a.q('#body').innerText(),/Transfer still locked/);
  assert.ok(await a.q('.summary').isHidden());
  await sync('refresh');
  await a.click('Refresh queue');
  const fresh=await a.preview();
  assert.match(fresh,/Prior details: Unavailable/);
  assert.doesNotMatch(fresh,/SUPERSEDED/);
  assert.match(await a.q('#body').innerText(),/Needs your review/);
  pass('same viewing quarantined, generation race, separate escalation and clearance, explicit refresh');
  stage='manual and callback';
  await a.choose('Human review');
  await a.click('Claim review');
  await sync('manual');
  await a.click('Resolve · Handled');
  await a.held();
  await sync('clear-manual');
  await a.click('Refresh queue');
  assert.match(await a.q('.owner').innerText(),/Unassigned/);
  await a.click('Claim review');
  await a.click('Resolve · Referred');
  assert.equal(await a.request('preview'),403);
  await a.choose('DEMO-CLOSED');
  assert.equal(await a.request('preview'),403);
  assert.ok(await a.q('.summary').isHidden());
  await a.click('Open 4');
  await a.choose('Callback request');
  assert.equal(await a.request('preview'),403);
  assert.equal((await a.copies()).length,2);
  pass('manual stale resolution blocked, distinct post-clear decision, closed viewing and callback transfer denied');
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
  pass(replies+' replies, no external page requests or private markers, empty storage, confirmed=false · Chromium '+browser.version());
  console.log('finished');
})().catch(e=>{
  const line=e.stack.split('\n').find(s=>s.includes('check.cjs:'))?.match(/check.cjs:\d+/)?.[0];
  console.error('FAIL',stage,e.name,line);
  process.exitCode=1;
}).finally(async()=>{
  await browser?.close();
  for(const session of Object.values(sessions))await session.close();
  process.stdin.destroy();
});
