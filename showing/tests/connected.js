// Run only from lab.sh --browser, with the normal server and ephemeral roles removed.
'use strict';
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const base='http://127.0.0.1:8784';
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
  console.log('Browser',browser.version());
  try{
    for(const [width,height] of [[1280,900],[390,844],[320,740]]){
      const page=await browser.newPage({viewport:{width,height}});
      page.setDefaultTimeout(7000);
      const violations=[];
      page.on('pageerror',e=>violations.push(e.message));
      await page.route('**/*',route=>{
        const req=route.request();
        if(new URL(req.url()).origin!==base || req.headers().authorization || req.headers()['x-ava-signature']){
          violations.push('Unexpected origin or credential');return route.abort();
        }
        return route.continue();
      });
      const wait=async()=>page.waitForSelector('#mock:not([inert])',{state:'attached'});
      async function click(selector){
        await page.locator(selector).click();await wait();
      }
      const op=k=>click('[data-op="'+k+'"]');
      const card=()=>page.locator('#selected article');
      const state=async(status,revision)=>{
        assert.equal(await card().getAttribute('data-status'),status);
        assert.equal(await card().getAttribute('data-revision'),String(revision));
        assert.match(await card().innerText(),/No real showing is confirmed/);
        const ok=await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth &&
          [...document.querySelectorAll('button,input,select,summary')].every(el=>{
            const r=el.getBoundingClientRect();return !r.width||(r.left>=-1&&r.right<=innerWidth+1);
          }));
        assert(ok,'horizontal clipping at '+width);
      };
      await page.goto(base); await wait();
      assert(!/public-example-|Bearer |X-Ava-Signature|HARBOUR_OWNER|HARBOUR_HOOK/.test(await page.content()));
      await click('#intake button');
      await state('pending_approval',1);
      const id=await card().getAttribute('data-id');
      assert.equal(await page.locator('#queue .item[aria-pressed=true]').getAttribute('data-id'),id);
      await click('#retry');assert.match(await page.locator('#note').innerText(),/Duplicate/);
      await op('approve');await state('approved',1);
      await op('confirm');await state('approved',1);
      assert.match(await card().innerText(),/Calendar and travel: unconfigured.*Listing: unconfigured/);
      assert.match(await page.locator('#note').innerText(),/409/);
      await op('refresh');await state('pending_approval',2);
      assert.doesNotMatch(await card().innerText(),/unconfigured/);
      await op('approve');await page.selectOption('#customer','b2');
      page.once('dialog',dialog=>dialog.accept());
      await op('amendment');await state('pending_approval',3);
      assert.match(await card().innerText(),/Rowan Sample/);
      await page.reload();await wait();
      assert.equal(await card().getAttribute('data-id'),id);
      assert.equal(await page.evaluate(()=>localStorage.length+sessionStorage.length),0);
      await op('cancel');await state('cancelled',3);assert.equal(await page.locator('#queue .item').count(),0);
      await page.reload();await wait();
      await click('summary:has-text("Find by appointment ID")');
      await page.fill('#lookupId',id);
      await click('#lookupForm button');await state('cancelled',3);
      assert.equal(await card().getAttribute('data-id'),id);
      await click('#soloTab');
      const frame=page.frameLocator('#solo');
      await frame.locator('#newRequest button[type=submit]').click();
      await frame.locator('[data-act=cancel]').click();
      await frame.locator('.status.cancelled').waitFor();
      await click('#coreTab');await state('cancelled',3);
      assert.deepEqual(violations,[]);
      console.log('PASS browser',width+'x'+height,id,'queue/detail, replay, denial, refresh, amendment, reload, cancel, standalone isolation');
      await page.close();
    }
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
