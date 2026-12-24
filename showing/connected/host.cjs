// Private lab only. One authenticated process principal and one managed window per session.
'use strict';
const http = require('node:http');
const {randomBytes} = require('node:crypto');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const {chromium} = require('playwright');
const loop = '127.0.0.1';
const {broker}=require('./broker.cjs');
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
async function openSession({business,reviewer,key,onEscalate}) {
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
  const desk=broker({core,business,reviewer,onEscalate});
  await desk.queue();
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
    check(url==='/desk',404);
    check(method==='POST' && h.origin===origin && (!h['sec-fetch-site'] || h['sec-fetch-site']==='same-origin'),403);
    check(h['content-type']==='application/json',415);
    let raw='';
    for await(const chunk of req){
      raw+=chunk.toString();
      check(raw.length<=1024,413);
    }
    let data;
    try { data=JSON.parse(raw); } catch { fail(422); }
    check(data && typeof data.op==='string' && JSON.stringify(data)===raw,422);
    const result=await desk.run(data);
    res.writeHead(200,{...safeHeaders,'content-type':'application/json'});
    res.end(JSON.stringify(result));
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
  async function attach(context,inspectReply) {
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
        if(inspectReply && u.pathname==='/desk')inspectReply(result.body.toString());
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
  const session=await openSession({business,reviewer,key,onEscalate});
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
