// Called only by lab.py with fresh credentials over an anonymous pipe. No payload logs.
'use strict';
const assert=require('node:assert/strict');
const {createInterface}=require('node:readline');
const {openSession,launch}=require('./host.cjs');
const input=createInterface({input:process.stdin})[Symbol.asyncIterator]();
const next=async()=>(await input.next()).value;
const pass=message=>console.error('PASS '+message);
const sessions={},screens=[],faults=[];
const path=id=>'/items/'+id;
let browser,stage='configuration';

async function screen(session,width,height) {
  const context=await browser.newContext({viewport:{width,height},serviceWorkers:'block'});
  const denied=await session.attach(context);
  const p=await context.newPage();
  screens.push({context,p,denied});
  p.on('pageerror',()=>faults.push('page'));
  p.on('console',m=>{if(m.type()!=='error'||!m.text().includes('Failed to load resource'))faults.push('console');});
  p.on('request',r=>{
    assert.equal(new URL(r.url()).origin,session.origin);
    if(Object.keys(r.headers()).some(k=>/authorization|cookie|session|signature/.test(k)))faults.push('credential');
  });
  p.on('response',async r=>{
    if(!r.url().includes('/items/') && !r.url().endsWith('/queue'))return;
    try {
      const value=await r.json();
      if(value.confirmed!==false || /"call_id"|"appointment_id"|"callback_id"|Bearer |[0-9a-f]{64}/.test(JSON.stringify(value)))
        faults.push('reply');
    } catch { faults.push('response'); }
  });
  // Stub only OS clipboard access. Network responses are all from the live private lab.
  await p.addInitScript(()=>{
    window.copies=[];
    Object.defineProperty(navigator,'clipboard',{value:{writeText:async s=>{
      if(window.denied)throw Error();
      window.copies.push(s);
    }}});
  });
  p.setDefaultTimeout(5000);
  await p.goto(session.origin);
  const q=s=>p.locator(s);
  const ready=async()=>{await q('.layout[aria-busy=false]').waitFor();};
  await ready();
  const fit=async()=>assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth &&
    [...document.querySelectorAll('button')].filter(n=>n.offsetWidth).every(n=>n.offsetHeight>=44)));
  const click=async name=>{
    await p.getByRole('button',{name,exact:true}).click();
    await ready();
  };
  const choose=async name=>{
    await q('.row').filter({hasText:name}).click();
    await ready();
    await fit();
  };
  const fetchAs=(url,body,headers={})=>p.evaluate(async({url,body,headers})=>{
    const response=await fetch(url,{method:body?'POST':'GET',headers:{'X-Workspace':'review-v1',
      'Content-Type':'application/json',...headers},body:body?JSON.stringify(body):undefined});
    return response.status;
  },{url,body,headers});
  const copies=()=>p.evaluate(()=>window.copies);
  assert.equal(await q('.row').count(),5);
  await fit();
  return {p,q,click,choose,fetchAs,copies,fit,ready};
}

(async()=>{
  const {keys,foreign,exception,callback,correction}=JSON.parse(await next());
  const config={business:'harbour',reviewer:'alice',key:keys.alice};
  for(const bad of [{key:undefined},{key:keys.bob},{business:'cedar'},{reviewer:'owner'}])
    await assert.rejects(openSession({...config,...bad}));
  for(const [reviewer,key] of Object.entries(keys))
    sessions[reviewer]=await openSession({...config,reviewer,key});
  const s=sessions.alice;
  assert.equal((await fetch(s.origin+'/queue')).status,401);
  const h={'x-workspace':'review-v1','content-type':'application/json','sec-fetch-site':'same-origin',origin:s.origin};
  const claim={action:'assign',assignee:'alice',expected_revision:1};
  const actions=path(exception)+'/actions';
  for(const extra of [{origin:'http://127.0.0.1:1'},{origin:''},{'x-reviewer':'alice'},
    {'x-tenant':'harbour'},{'x-workspace':''},{'sec-fetch-site':'cross-site'}])
    assert.equal((await s.relay(actions,'POST',{...h,...extra},JSON.stringify(claim))).status,403);
  pass('unconfigured, wrong principal, cross-tenant credential, unmanaged session and origin guards');
  stage='browser queue';
  browser=await launch();
  const o=await screen(sessions.observer,390,844);
  await assert.rejects(sessions.observer.attach(o.p.context()));
  assert.match(await o.q('#session').innerText(),/Read only/);
  assert.equal(await o.q('#body').getByText('Fictional callback number').count(),0);
  assert.equal(await o.q('.actions button').count(),0);
  assert.ok(await o.q('#preview').isHidden());
  assert.equal(await o.fetchAs(actions,claim),403);
  const b=await screen(sessions.bob,320,720);
  const a=await screen(s,1360,885);
  for(const field of ['tenant','business','reviewer','actor','appointment_revision','confirmed'])
    assert.equal(await a.fetchAs(actions,{...claim,[field]:'alice'}),422);
  assert.equal(await a.fetchAs('/queue?tenant=cedar'),404);
  assert.equal(await a.fetchAs(path(foreign)),404);
  assert.equal(await a.fetchAs(path(foreign)+'/actions',claim),404);
  pass('observer read only, foreign read/write denial and injected identity/unknown fields');
  stage='simultaneous claims';
  const race=await Promise.all([a.fetchAs(actions,claim),b.fetchAs(actions,{...claim,assignee:'bob'})]);
  assert.deepEqual(race.slice().sort(),[200,409]);
  const [winner,other]=race[0]===200?[a,b]:[b,a];
  assert.equal(await other.fetchAs(actions,{action:'resolve',resolution:'handled',expected_revision:2}),403);
  await winner.choose('Conflicting changes');
  assert.match(await winner.q('#body').innerText(),/Original: 4A \/ Proposed: 4B/);
  await winner.click('Preview note');
  assert.doesNotMatch(await winner.q('#text').innerText(),/4A|4B|viewing|[0-9a-f]{8}-/);
  await winner.click('Resolve · Referred');
  assert.match(await winner.q('#body').innerText(),/Review resolved/);
  assert.equal(await winner.q('#body li').count(),3);
  await winner.click('Open 4');
  pass('concurrent claims 200/409, only assignee resolves, disputes visible and excluded from note');
  stage='callback and keyboard copy';
  await a.p.bringToFront();
  await a.choose('Callback request');
  assert.equal(await a.q('#body').getByText('Fictional callback number').count(),1);
  await a.click('Claim review');
  await a.click('Preview note');
  const note=await a.q('#text').textContent();
  assert.match(note,/Customer confirmed=false/);
  assert.doesNotMatch(note,/Jamie|555|@|DEMO|[0-9a-f]{8}-/);
  assert.deepEqual(await a.copies(),[]);
  await a.p.evaluate(()=>document.querySelector('#copy').click());
  assert.deepEqual(await a.copies(),[]);
  await a.p.keyboard.press('Tab');
  assert.ok(await a.q('#copy').evaluate(el=>document.activeElement===el));
  await a.p.keyboard.press('Enter');
  await a.ready();
  assert.deepEqual(await a.copies(),[note]);
  await a.click('Assign to Bob');
  assert.ok(await a.q('#draft').isHidden());
  assert.equal(await a.q('.actions').getByText('Resolve · Handled').count(),0);
  await b.choose('Callback request');
  await b.click('Resolve · Handled');
  assert.match(await b.q('#body').innerText(),/Callback resolved/);
  await b.click('Reopen review');
  assert.match(await b.q('.owner').innerText(),/Unassigned.*Open/);
  assert.equal(await b.q('#body li').count(),5);
  await b.click('← Team queue');
  assert.ok(await b.q('.row[aria-current=true]').evaluate(el=>document.activeElement===el));
  await b.fit();
  await a.choose('Callback request');
  await a.click('Preview note');
  await b.click('Claim review');
  await a.click('Copy note');
  assert.deepEqual(await a.copies(),[note]);
  assert.ok(await a.q('#draft').isHidden());
  await b.click('Resolve · Referred');
  await b.click('Reopen review');
  pass('callback claim, reassign, resolve, reopen, mobile focus, keyboard copy and stale owner denial');
  stage='showing review isolation';
  await a.click('Refresh queue');
  await a.choose('DEMO-UNIT-2');
  assert.match(await a.q('#body').innerText(),/Reviewed · booking pending/);
  assert.match(await a.q('#body').innerText(),/Verification required/);
  await a.choose('DEMO-UNIT-1');
  await a.click('Claim review');
  await a.click('Resolve · Handled');
  await a.click('Reopen review');
  await a.choose('DEMO-UNIT-3');
  await a.click('Claim review');
  await a.click('Preview note');
  const rev=Number((await a.q('#body .kind').textContent()).match(/revision (\d+)/)[1]);
  assert.equal(rev,3);
  console.log('correct');
  assert.equal(await next(),'changed');
  stage='correction stale copy';
  await a.p.bringToFront();
  await a.click('Copy note');
  assert.deepEqual(await a.copies(),[note]);
  assert.ok(await a.q('#draft').isHidden());
  assert.match(await a.q('#notice').innerText(),/changed/);
  assert.equal(await a.fetchAs(path(correction)+'/actions',
    {action:'resolve',resolution:'handled',expected_revision:rev}),409);
  await a.click('Refresh queue');
  await a.choose('DEMO-UNIT-4');
  assert.match(await a.q('#body').innerText(),/Needs your review/);
  assert.match(await a.q('.owner').innerText(),/Unassigned/);
  assert.match(await a.q('.kind').innerText(),/revision 4/i);
  assert.match(await a.q('#body').innerText(),/Booking revision 2/i);
  assert.equal(await a.q('#body .change').count(),2);
  await a.click('Preview note');
  await a.p.evaluate(()=>{window.denied=true;});
  await a.click('Copy note');
  assert.match(await a.q('#notice').innerText(),/unavailable/);
  assert.ok(await a.q('#draft').isHidden());
  pass('source reset on same review, review revision 4 vs appointment 2, stale decision/copy and clipboard denial');
  console.log('cancel');
  assert.equal(await next(),'cancelled');
  stage='source closed';
  await a.click('Refresh queue');
  await a.click('Done 2');
  await a.choose('DEMO-UNIT-4');
  assert.match(await a.q('#body').innerText(),/Cancelled/);
  assert.equal(await a.q('#body button').count(),0);
  assert.equal(await a.fetchAs(path(correction)+'/actions',{action:'reopen',expected_revision:5}),409);
  for(const {context,p,denied} of screens) {
    assert.deepEqual(denied,[]);
    assert.deepEqual(await context.storageState(),{cookies:[],origins:[]});
    assert.equal(await p.evaluate(()=>sessionStorage.length+localStorage.length),0);
    assert.doesNotMatch(await p.content(),/Bearer |[0-9a-f]{64}|HARBOUR_|CEDAR_/);
    assert.match(await p.locator('header').innerText(),/Customer confirmed=false/);
  }
  assert.deepEqual(faults,[]);
  pass('terminal denial, zero external page requests, empty storage, no credential markers · Chromium '+browser.version());
})().catch(e=>{
  const line=e.stack.split('\n').find(s=>s.includes('check.cjs:'))?.match(/check.cjs:\d+/)?.[0];
  console.error('FAIL',stage,e.name,line);
  process.exitCode=1;
}).finally(async()=>{
  await browser?.close();
  for(const session of Object.values(sessions))await session.close();
  process.stdin.destroy();
});
