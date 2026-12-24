// Keep a second browser context open across reset to model an abandoned tab.
'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const readline=require('node:readline');
const origin='http://127.0.0.1:8784';
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH || undefined,
    args:['--disable-gpu','--disable-background-networking']});
  try {
    const page=await browser.newPage({serviceWorkers:'block'});
    page.setDefaultTimeout(9000);
    const old=process.argv[2];
    await page.route('**/*',r=>{
      const q=r.request();
      if(new URL(q.url()).origin!==origin)return r.abort();
      return r.continue({headers:{...q.headers(),'x-ava-run':old}});
    });
    await page.goto(origin);
    await page.waitForSelector('[data-op="cancel"]');
    const waiter=readline.createInterface({input:process.stdin});
    console.log('loaded');
    for await (const line of waiter){
      assert.equal(line,'reset');
      const response=page.waitForResponse(r=>r.url().endsWith('/actions'));
      await page.locator('[data-op="cancel"]').click();
      const result=await response;
      assert.equal(result.status(),409);
      assert.equal((await result.json()).error,'Inactive demo context');
      const create=await page.evaluate(async()=>{
        const body={event_id:crypto.randomUUID(),call_id:crypto.randomUUID(),
          selection:{day:'2032-02-03',start:'14:00',buyer:'b1',listing:'FIC-HAM-100',realtor:'r1'}};
        const r=await fetch('/desk/viewings',{method:'POST',headers:{'X-AVA-Desk':'lab-v3',
          'Content-Type':'application/json'},body:JSON.stringify(body)});
        return [r.status,(await r.json()).error];
      });
      assert.deepEqual(create,[409,'Inactive demo context']);
      console.log('409 409');
      break;
    }
  }finally{await browser.close();}
})().catch(()=>{process.exitCode=1;});
