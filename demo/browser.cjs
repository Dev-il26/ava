// Managed Desk window. The epoch identifies a run, never an owner or provider.
'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const readline=require('node:readline');
const origin='http://127.0.0.1:8784';
const epoch=process.argv[2];
const send=value=>process.stdout.write(JSON.stringify(value)+'\n');
(async()=>{
  const browser=await chromium.launch({
    executablePath:process.env.CHROMIUM_PATH || undefined,
    headless:process.argv[3]!=='headed',
    args:['--disable-gpu','--disable-background-networking','--no-first-run']
  });
  try {
    const context=await browser.newContext({serviceWorkers:'block',viewport:{width:1360,height:900}});
    const page=await context.newPage();
    const faults=[];
    let commandId;
    page.setDefaultTimeout(7000);
    page.on('pageerror',()=>faults.push('runtime'));
    await context.route('**/*',route=>{
      const q=route.request(), headers=q.headers();
      if(new URL(q.url()).origin!==origin || headers.authorization || headers.cookie ||
        headers['x-ava-signature'] || headers['x-ava-timestamp']){
        faults.push('origin or credential');
        return route.abort();
      }
      // Supply the scenario's correlation ID for the real Desk button.
      // Neither the action nor any response is mocked.
      const opts={headers:{...headers,'x-ava-run':epoch}};
      if(commandId && q.method()==='POST' && q.url().endsWith('/actions')){
        const data=q.postDataJSON();
        assert.equal(data.action,'confirm');
        opts.postData=JSON.stringify({...data,event_id:commandId});
        commandId=null;
      }
      return route.continue(opts);
    });
    const ready=()=>page.waitForSelector('#mock:not([inert])',{state:'attached'});
    async function audit(){
      assert.equal(faults.length,0);
      const storage=await context.storageState();
      assert.deepEqual(storage.cookies,[]);
      assert.deepEqual(storage.origins,[]);
      assert.equal(await page.evaluate(()=>sessionStorage.length),0);
      assert.doesNotMatch(await page.content(),/HARBOUR_OWNER|HARBOUR_HOOK|X-Ava-Signature|Bearer /i);
    }
    await page.goto(origin);
    await ready();
    await audit();
    assert.equal(await page.locator('#queue .item').count(),0);
    send({ready:true,version:browser.version()});
    for await (const line of readline.createInterface({input:process.stdin})){
      const info=JSON.parse(line);
      let denial;
      if(info.close) break;
      if(info.refresh){
        await page.goto(origin);
        await ready();
        if(info.id){
          if(['confirmed','cancelled','declined'].includes(info.status)){
            await page.locator('details:has(#lookupForm) summary').click();
            await page.fill('#lookupId',info.id);
            await page.click('#lookupForm button');
          }else{
            await page.locator('#queue button[data-id="'+info.id+'"]').click();
          }
          await ready();
          const card=page.locator('#selected article');
          assert.equal(await card.getAttribute('data-id'),info.id);
          assert.equal(await card.getAttribute('data-status'),info.status);
          assert.equal(await card.getAttribute('data-revision'),String(info.revision));
          const h=JSON.parse(await card.locator('pre').textContent());
          assert.equal(h.approval_id,info.approval_id);
          assert.equal(h.confirmed,false);
          assert.match(await card.innerText(),/No real showing is confirmed/);
          if(info.status==='confirmed')assert.match(await card.innerText(),/Simulation only/);
          if(info.blocked){
            commandId=info.blocked;
            const pending=page.waitForResponse(r=>r.url().endsWith('/actions'));
            await page.locator('[data-op="confirm"]').click();
            await ready();
            const reply=await pending;
            assert.equal(reply.status(),409);
            assert.equal(commandId,null);
            const {checks,error,confirmed}=await reply.json();
            denial={checks,error,confirmed};
            assert.match(await page.locator('#note').innerText(),/409/);
            assert.match(await card.innerText(),/Calendar and travel: unconfigured.*Listing: unconfigured/);
          }
        }else assert.equal(await page.locator('#queue .item').count(),0);
      }
      await audit();
      send({ready:true,clean:true,denial});
    }
    await context.close();
  }finally{await browser.close();}
})().catch(()=>{process.exitCode=1;});
