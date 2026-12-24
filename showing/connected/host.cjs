// Private lab only. One authenticated process principal and one managed window per session.
'use strict';
const http = require('node:http');
const {randomBytes} = require('node:crypto');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const {chromium} = require('playwright');
const loop = '127.0.0.1';
const uuid = '[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}';
const card = new RegExp('^/items/('+uuid+')(/actions)?$');
const writers = ['alice','bob'];
const clientIdentity = /^(authorization|cookie|forwarded|actor|business|tenant|reviewer|x-(?!workspace$))/;
const assets = new Map([
  ['/', ['index.html','text/html']],
  ['/desk.js',['desk.js','text/javascript']],
  ['/desk.css',['desk.css','text/css']],
  ['/workspace.css',['../workspace/workspace.css','text/css']]
]);
const fail = code => { throw Object.assign(new Error('Unavailable'),{status:code}); };
const check = (ok,code=502) => { if (!ok) fail(code); };
const safeHeaders = {
  'cache-control':'no-store', 'referrer-policy':'no-referrer',
  'x-content-type-options':'nosniff','x-frame-options':'DENY',
  'content-security-policy':"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; form-action 'none'; frame-ancestors 'none'; base-uri 'none'",
  'cross-origin-resource-policy':'same-origin'
};
function request(port, path, method, headers, body) {
  return new Promise((resolve,reject)=>{
    const req = http.request({host:loop,port,path,method,headers,agent:false},res=>{
      const parts = [];
      res.on('data',block=>parts.push(block));
      res.on('error',reject);
      res.on('end',()=>resolve({status:res.statusCode,headers:res.headers,body:Buffer.concat(parts)}));
    });
    req.on('error',reject);
    req.setTimeout(6000,()=>req.destroy(new Error('Timeout')));
    req.end(body);
  });
}
function command(raw) {
  check(raw.length<=16384,413);
  let data;
  try { data=JSON.parse(raw); } catch { fail(422); }
  // The Desk emits compact JSON. Reject ambiguous duplicate keys and unknown fields.
  check(data && typeof data==='object' && JSON.stringify(data)===raw,422);
  const {action,expected_revision:n} = data;
  check(Number.isInteger(n) && n>0 && n<=2147483647,422);
  const fields = ['action','expected_revision'];
  if (action==='assign') {
    check(writers.includes(data.assignee),422);
    fields.push('assignee');
  } else if (action==='resolve') {
    check(['duplicate','handled','referred'].includes(data.resolution),422);
    fields.push('resolution');
  } else check(action==='reopen',422);
  check(Object.keys(data).every(k=>fields.includes(k)),422);
  return data;
}
// Select fields deliberately. Never forward the call, appointment, callback or credential IDs.
function item(r) {
  const {review_id,revision,kind,reason,status,assignee,resolution,source_status,
    appointment_revision,listing_ref,starts_at,created_at,confirmed} = r;
  check(confirmed===false && Number.isInteger(revision) && revision>0);
  check(['viewing','callback','manual_review'].includes(kind) &&
    ['open','assigned','resolved'].includes(status) && (assignee===null || writers.includes(assignee)) &&
    [null,'referred','handled','duplicate','source_closed'].includes(resolution));
  return {review_id,revision,kind,reason,status,assignee,resolution,source_status,
    appointment_revision,listing_ref,starts_at,created_at,confirmed};
}
async function openSession({business,reviewer,key}) {
  check(['harbour','cedar'].includes(business) && [...writers,'observer'].includes(reviewer) &&
    typeof key==='string' && /^[0-9a-f]{64}$/.test(key),401);
  const writable = writers.includes(reviewer);
  async function core(path, action) {
    const reply = await request(8000,'/v1/'+business+path,action?'POST':'GET',
      {authorization:'Bearer '+key,'content-type':'application/json'},action?JSON.stringify(action):undefined);
    if (reply.status!==200) fail([401,403,404,409,422].includes(reply.status)?reply.status:502);
    const data = JSON.parse(reply.body);
    check(data.confirmed===false);
    return data;
  }
  async function identity() {
    const q = await core('/reviews?status=all');
    check(q.reviewer===reviewer && q.can_decide===writable,403);
    return q;
  }
  await identity(); // Refuse disabled, mismatched, tenant-foreign and non-review credentials.
  const channel = randomBytes(32).toString('hex');
  let origin, closed=false;
  const until=Date.now()+30*60*1000;
  async function serve(req,res) {
    const {headers:h,url,method}=req;
    check(!closed && Date.now()<until && h['x-local-session']===channel,401);
    check(h.host===origin.slice(7) && (!h.origin || h.origin===origin) &&
      (!h['sec-fetch-site'] || ['same-origin','none'].includes(h['sec-fetch-site'])),403);
    check(!Object.keys(h).some(k=>k!=='x-local-session' && clientIdentity.test(k)),403);
    if(method==='GET' && assets.has(url)) {
      const [file,mime]=assets.get(url);
      res.writeHead(200,{...safeHeaders,'content-type':mime+'; charset=utf-8'});
      return res.end(readFileSync(join(__dirname,file)));
    }
    check(h['x-workspace']==='review-v1',403);
    const json = obj=>{
      res.writeHead(200,{...safeHeaders,'content-type':'application/json'});
      res.end(JSON.stringify({...obj,confirmed:false}));
    };
    if(url==='/queue' && method==='GET') {
      const [q,metrics]=await Promise.all([identity(),core('/review-metrics')]);
      return json({reviewer,writable,items:q.items.map(item),metrics});
    }
    const match = card.exec(url);
    check(match,404);
    const [,id,act]=match;
    const path='/reviews/'+id;
    if (act) {
      check(method==='POST' && h.origin===origin && (!h['sec-fetch-site'] || h['sec-fetch-site']==='same-origin'),403);
      check(writable,403);
      check(h['content-type']==='application/json',415);
      let raw='';
      for await(const chunk of req) {
        raw+=chunk.toString();
        check(raw.length<=16384,413);
      }
      const body=command(raw);
      await identity();
      // Core enforces enabled target, assignee, transition, tenant and review CAS atomically.
      const result=await core(path+'/actions',body);
      check(result.review_id===id && result.revision===body.expected_revision+1);
      return json({item:item(result)});
    }
    check(method==='GET',405);
    const [q,d,a]=await Promise.all([identity(),core(path),core(path+'/audit')]);
    const row=q.items.find(r=>r.review_id===id);
    check(row && a.review_id===id && d.review_id===id &&
      JSON.stringify(item(row))===JSON.stringify(item(d)) && a.entries.at(-1)?.revision===d.revision,409);
    return json({reviewer,writable,item:item(d),input:d.input_revision,
      disputes:d.disputed_fields.map(({field,original,proposed})=>({field,original,proposed})),
      callbackNumber:d.kind==='callback' && writable ? d.buyer?.phone : undefined,
      audit:a.entries.map(({actor,action,revision,occurred_at,assignee,resolution})=>
        ({actor,action,revision,occurred_at,assignee,resolution}))});
  }
  const server=http.createServer((req,res)=>serve(req,res).catch(error=>{
    if (!res.headersSent) res.writeHead(error.status || 502,{...safeHeaders,'content-type':'application/json'});
    res.end('{"confirmed":false,"error":"Unavailable"}');
  }));
  server.requestTimeout=10000;
  await new Promise((resolve,reject)=>server.once('error',reject).listen(0,loop,resolve));
  const port=server.address().port;
  origin='http://'+loop+':'+port;
  // This channel is held by the trusted Node host only. No route.continue, cookies or browser auth.
  function relay(path,method,headers,body) {
    return request(port,path,method,{...headers,'x-local-session':channel},body);
  }
  let bound=false;
  async function attach(context) {
    check(!bound && !closed,403);
    bound=true;
    const faults=[];
    await context.route('**/*',async route=>{
      const r=route.request(), u=new URL(r.url()), h=await r.allHeaders();
      if(u.origin!==origin || u.username || u.password ||
        (!assets.has(u.pathname) && new URL(r.frame().url()).origin!==origin) ||
        Object.keys(h).some(k=>clientIdentity.test(k))) {
        faults.push('Blocked request');
        return route.abort();
      }
      try {
        const headers={};
        for(const k of ['origin','sec-fetch-site','content-type','x-workspace'])
          if(h[k]!==undefined) headers[k]=h[k];
        const result=await relay(u.pathname+u.search,r.method(),headers,r.postDataBuffer());
        await route.fulfill({status:result.status,headers:result.headers,body:result.body});
      } catch { await route.abort().catch(()=>{}); }
    });
    return faults;
  }
  return {origin,relay,attach,close:()=>new Promise(resolve=>{
    closed=true;
    server.close(resolve);
    server.closeAllConnections();
  })};
}
function launch(headless=true) {
  const env={};
  for(const k of ['PATH','HOME','DISPLAY','LANG','XAUTHORITY','LD_LIBRARY_PATH','XDG_RUNTIME_DIR'])
    if(process.env[k])env[k]=process.env[k];
  return chromium.launch({headless,env,executablePath:process.env.CHROMIUM_PATH || undefined,
    args:['--disable-background-networking','--disable-gpu','--no-first-run']});
}
module.exports={openSession,launch};
if(require.main===module) (async()=>{
  const {AVA_REVIEW_BUSINESS:business,AVA_REVIEW_PRINCIPAL:reviewer,AVA_REVIEW_KEY:key}=process.env;
  delete process.env.AVA_REVIEW_KEY;
  const session=await openSession({business,reviewer,key});
  let browser;
  try {
    browser=await launch(false);
    const context=await browser.newContext({serviceWorkers:'block'});
    await session.attach(context);
    const page=await context.newPage();
    const exit=new Promise(resolve=>page.once('close',resolve));
    await page.goto(session.origin);
    await exit;
  } finally {
    await browser?.close();
    await session.close();
  }
})().catch(()=>{console.error('Workspace unavailable. Check private configuration, Core and display.');process.exitCode=1;});
