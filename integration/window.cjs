'use strict';
const assert=require('node:assert/strict');
const {createInterface}=require('node:readline');
const {launch,openSession}=require('../showing/connected/host.cjs');
const input=createInterface({input:process.stdin})[Symbol.asyncIterator]();
const next=async()=> (await input.next()).value;
const sessions=[],faults=[],responses=[];
const claim={action:'assign',assignee:'alice',expected_revision:1};
const path=id=>'/items/'+id;
let browser,stage='setup';

async function screen(business,reviewer,key) {
  const s=await openSession({business,reviewer,key});
  sessions.push(s);
  const ctx=await browser.newContext({serviceWorkers:'block',viewport:{width:1360,height:885}});
  const denied=await s.attach(ctx);
  const page=await ctx.newPage();

  page.setDefaultTimeout(7000);
  page.on('pageerror',()=>faults.push('page'));
  page.on('console',m=>{
    if(m.type()!=='error'||!m.text().includes('Failed to load resource'))faults.push('console');
  });
  page.on('request',r=>{
    if(new URL(r.url()).origin!==s.origin ||
      Object.keys(r.headers()).some(h=>/authorization|cookie|session|signature/.test(h)))faults.push('request');
  });
  page.on('response',r=>{
    if('set-cookie' in r.headers())faults.push('cookie');
    if(!r.url().startsWith(s.origin+'/items/') && !r.url().endsWith('/queue'))return;
    responses.push(r.json().then(v=>{
      if(v.confirmed!==false || /"call_id"|"appointment_id"|"callback_id"|Bearer |[0-9a-f]{64}/.test(JSON.stringify(v)))
        faults.push('reply');
    }).catch(()=>faults.push('response')));
  });
  // Test destination only. No HTTP responses are replaced.
  const copies=[];
  await page.exposeFunction('recordNote',text=>{copies.push(text);});
  await page.addInitScript(()=>Object.defineProperty(navigator,'clipboard',{
    value:{writeText:text=>window.recordNote(text)}
  }));
  const q=x=>page.locator(x);
  const ready=()=>q('.layout[aria-busy=false]').waitFor();
  await page.goto(s.origin);
  await ready();
  const click=async name=>{await page.getByRole('button',{name,exact:true}).click();await ready();};
  const choose=async(name,id)=>{
    const selected=page.waitForResponse(r=>r.url()===s.origin+path(id) && r.status()===200);
    await q('.row').filter({hasText:name}).click();
    await ready();
    assert.equal((await (await selected).json()).item.review_id,id);
    assert.equal(await q('#who').textContent(),name);
  };
  const probe=(url,body)=>page.evaluate(async([url,body])=>{const res=await fetch(url,{
    method:body?'POST':'GET',headers:{'X-Workspace':'review-v1','Content-Type':'application/json'},
    body:body?JSON.stringify(body):undefined});return (await res.json()).confirmed===false ? res.status : -1;},[url,body]);
  return {s,page,q,click,choose,probe,copies,ctx,denied};
}

async function audit({page,denied,ctx}){
  stage='reply audit';
  let timer;
  try {
    await Promise.race([Promise.all(responses),new Promise((_,reject)=>{
      timer=setTimeout(()=>reject(Error('response timeout')),8000);
    })]);
  } finally { clearTimeout(timer); }
  assert.deepEqual(denied,[]);
  stage='origin storage audit';
  assert.deepEqual(await page.evaluate(async()=>[
    document.cookie.length,localStorage.length,sessionStorage.length,
    (await indexedDB.databases()).length,(await caches.keys()).length]),[0,0,0,0,0]);
  assert.deepEqual(await ctx.cookies(),[]);
  assert.doesNotMatch(await page.content(),/Bearer |[0-9a-f]{64}|HARBOUR_|CEDAR_/);
  assert.match(await page.locator('header').innerText(),/Customer confirmed=false/);
  assert.deepEqual(faults,[]);
}

async function guards(c) {
  stage='session guards';
  const actions=path(c.ref)+'/actions';
  await assert.rejects(openSession({business:'cedar',reviewer:'alice',key:c.alice}));
  const foreign=await screen('cedar','alice',c.cedar);
  assert.equal(await foreign.q('.row').count(),0);
  assert.equal(await foreign.probe(path(c.ref)),404);
  assert.equal(await foreign.probe(actions,claim),404);
  await audit(foreign);
  const o=await screen('harbour','observer',c.observer);
  assert.match(await o.q('#session').innerText(),/Read only/);
  assert.equal(await o.q('.actions button').count(),0);
  assert.ok(await o.q('#preview').isHidden());
  assert.equal(await o.probe(actions,claim),403);
  assert.equal((await fetch(o.s.origin+'/queue')).status,401);
  await audit(o);
}

async function resolve(c,a) {
  stage='review lifecycle';
  const headers={'x-workspace':'review-v1','content-type':'application/json',origin:sessions[0].origin};
  assert.equal((await a.s.relay(path(c.ref)+'/actions','POST',headers,JSON.stringify(claim))).status,403);
  assert.equal(await a.q('.row').count(),3);
  await a.choose('Conflicting changes',c.ref);
  assert.equal(c.pairs.filter(d=>d.field==='slots').length,2);
  assert.deepEqual(await a.q('#body dd').allTextContents(),
    c.pairs.map(d=>'Original: '+d.original+' / Proposed: '+d.proposed));
  await a.click('Claim review');
  await a.click('Resolve · Referred');
  assert.match(await a.q('#body').innerText(),/Review resolved/);
  await a.click('Reopen review');
  assert.match(await a.q('.owner').innerText(),/Unassigned.*Open/);
  assert.equal(await a.q('#body li').count(),4);
  stage='callback';
  await a.choose('Callback request',c.cb);
  await a.click('Claim review');
  await a.click('Resolve · Handled');
  assert.match(await a.q('#body').innerText(),/Callback resolved/);
  await a.click('Open 2');
}

async function benchmark(a) {
  // A blank local tab and an explicit in-memory paste button, no system clipboard.
  const mock=await a.page.context().newPage();
  await mock.exposeFunction('latest',()=>a.copies.at(-1)||'');
  await mock.setContent('<title>Mock CRM</title><h1>Fictional CRM note</h1><p>Local rehearsal only. Nothing is saved or sent.</p><textarea rows="10" cols="90"></textarea><br><button>Paste recorded note</button>');
  await mock.evaluate(()=>document.querySelector('button').onclick=async()=>{
    document.querySelector('textarea').value=await window.latest();
  });
  await a.page.bringToFront();
  await a.page.waitForEvent('close',{timeout:1700000});
}

(async()=>{
  const c=JSON.parse(await next());
  browser=await launch(!c.benchmark);
  if(!c.benchmark)await guards(c);
  const a=await screen('harbour','alice',c.alice);
  if(!c.benchmark)await resolve(c,a);
  stage='old preview';
  await a.choose('DEMO-UNIT-3',c.view);
  await a.click('Claim review');
  assert.match(await a.q('#body .kind').textContent(),/revision 3/);
  await a.click('Preview note');
  assert.match(await a.q('#text').textContent(),/Reviewed · booking pending/);
  console.log('amend');
  const start=await next();
  assert.equal(Date.parse(start),Date.parse('2032-02-04T10:30:00-05:00'));
  stage='stale copy';
  await a.page.bringToFront();
  await a.click('Copy note');
  assert.deepEqual(a.copies,[]);
  assert.ok(await a.q('#draft').isHidden());
  assert.match(await a.q('#notice').innerText(),/changed/);
  assert.equal(await a.probe(path(c.view)+'/actions',
    {action:'resolve',resolution:'handled',expected_revision:3}),409);
  await a.click('Refresh queue');
  await a.choose('DEMO-UNIT-4',c.view);
  assert.match(await a.q('#body').innerText(),/Booking revision 2/i);
  assert.match(await a.q('#body').innerText(),/Earlier values are unavailable/);
  assert.match(await a.q('#body').innerText(),/Provider proof.*unavailable/);
  stage='current note';
  if(c.benchmark){await audit(a); await benchmark(a);}
  else {
    await a.click('Preview note');
    const expected=['SIMULATION ONLY | Fictional | Customer confirmed=false',
      'Showing | Needs your review | Review revision 4','Owner: Unassigned | Open',
      'Requested: '+new Intl.DateTimeFormat('en-CA',{timeZone:'America/Toronto',
        dateStyle:'medium',timeStyle:'short'}).format(new Date(start))+' ET',
      'Verification required. Check the current request with the team before anyone travels.'].join('\n');
    assert.equal(await a.q('#text').textContent(),expected);
    assert.deepEqual(a.copies,[]);
    await a.click('Copy note');
    assert.deepEqual(a.copies,[expected]);
  }
  if(!c.benchmark)await audit(a);
  console.log(JSON.stringify({ports:sessions.map(s=>Number(new URL(s.origin).port)),
    version:browser.version(),replies:responses.length}));
})().catch(e=>{
  console.error(stage,e.name,e.stack.match(/window\.cjs:\d+/)?.[0]);
  process.exitCode=1;
}).finally(async()=>{
  await browser?.close();
  for(const s of sessions)await s.close();
  process.stdin.destroy();
});
