// Narrow offline browser checks. Never write the OS clipboard.
'use strict';
const assert = require('node:assert/strict');
const {pathToFileURL} = require('node:url');
const {join} = require('node:path');
const {chromium} = require('playwright');

(async()=>{
  const browser = await chromium.launch({
    executablePath:process.env.CHROMIUM_PATH || undefined,
    args:['--disable-background-networking','--disable-gpu']
  });
  try {
    const allowed = ['index.html','workspace.css','workspace.js'].map(f=>pathToFileURL(join(__dirname,f)).href);
    const issues = [];
    const page = await browser.newPage({viewport:{width:1360,height:885},serviceWorkers:'block'});
    page.setDefaultTimeout(3200);
    page.on('pageerror',e=>issues.push(e.message));
    page.on('console',msg=>{ if(msg.type()==='error') issues.push(msg.text()); });
    page.on('request',r=>{ if(!allowed.includes(r.url())) issues.push('Unexpected resource'); });
    await page.route('**/*',route=>allowed.includes(route.request().url()) ?
      route.continue() : route.abort());
    await page.addInitScript(()=>{
      window.writes = [];
      Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>{
        if (window.deny) throw Error('Denied for test');
        window.writes.push(text);
      }}});
    });
    const q = css => page.locator(css);
    const btn = name => page.getByRole('button',{name,exact:true});
    const click = name => btn(name).click();
    const select = name => q('.row').filter({hasText:name}).click();
    const writes = () => page.evaluate(()=>window.writes);
    const fit = async()=>assert.ok(await page.evaluate(()=>
      document.documentElement.scrollWidth<=innerWidth &&
      [...document.querySelectorAll('button')].filter(b=>b.offsetWidth).every(b=>b.offsetHeight>=44)));
    const state = async expected=>{
      assert.equal(await q('#body .badge').innerText(),expected);
      assert.match(await q('#body').innerText(),/Customer confirmed=false/);
      assert.ok(await q('#draft').isHidden());
      assert.equal(await q('#text').textContent(),'');
      assert.equal(await q('#copy').isDisabled(),true);
      await fit();
    };
    const preview = async()=>{
      await click('Preview note');
      const t = await q('#text').textContent();
      assert.ok(t.startsWith('SIMULATION ONLY | Fictional data | Customer confirmed=false'));
      assert.ok(t.includes(await q('#who').innerText()));
      assert.ok(t.includes('Status: '+await q('#body .badge').innerText()));
      assert.doesNotMatch(t,/approved|confirmed=true|approval_id|@|[0-9a-f]{8}-/i);
      await fit();
      return t;
    };
    await page.goto(allowed[0]);
    assert.equal(await q('.row').count(),5);
    assert.ok(await btn('Mine 3').isVisible());
    assert.ok(await btn('Done 0').isDisabled());
    assert.doesNotMatch(await q('body').innerText(),/approved|pending approval|confirmed=true/i);
    await state('Needs your review');
    assert.equal(await q('.change del').count(),2);
    const t = await preview();
    assert.ok(t.includes('Unit 4 · Wed, Feb 4, 2032 · 10:30 am ET | Revision 2'));
    assert.doesNotMatch(t,/Unit 3|2:00 pm/);
    await page.evaluate(()=>document.querySelector('#copy').click());
    assert.deepEqual(await writes(),[]);
    await page.keyboard.press('Tab');
    assert.ok(await q('#copy').evaluate(b=>b===document.activeElement));
    await page.keyboard.press('Enter');
    assert.deepEqual(await writes(),[t]);
    await click('Mark reviewed');
    await state('Reviewed · booking pending');
    await preview();
    await select('Jordan');
    await state('Reviewed · booking pending');
    await click('Check fictional evidence');
    await state('Verification required');
    assert.match(await preview(),/Listing permission is also missing/);
    await click('Assign verification to lead');
    await state('Verification required');
    assert.equal(await q('.actions button').count(),0);
    assert.ok(await btn('Mine 2').isVisible());
    console.log('PASS correction, exact explicit copy, selection invalidation and verification hold');

    await page.setViewportSize({width:390,height:844});
    await select('Casey');
    await state('Callback requested');
    assert.match(await preview(),/Owner: Unassigned/);
    await click('Take ownership');
    await state('Callback requested');
    const callbackNote = await preview();
    assert.match(callbackNote,/Owner: Jules/);
    await click('Copy note');
    assert.deepEqual(await writes(),[t,callbackNote]);
    await click('Mark callback resolved');
    await state('Callback resolved');
    assert.ok(await btn('Done 1').isVisible());
    assert.doesNotMatch(await preview(),/Revision|Unit [0-9]|am ET|pm ET/);
    await click('Open 4');
    await select('Riley');
    await click('Take ownership');
    await click('Route to team lead');
    await state('Needs clarification');
    assert.match(await preview(),/Owner: Team lead/);
    assert.equal(await q('.actions button').count(),0);
    await click('← Team queue');
    assert.ok(await q('.row[aria-current=true]').evaluate(b=>b===document.activeElement));
    console.log('PASS callback resolution, team handoff and mobile queue focus');

    await page.setViewportSize({width:320,height:640});
    await select('Avery');
    await state('Needs your review');
    await click('Mark reviewed');
    await state('Reviewed · booking pending');
    await click('Run fictional checks');
    await state('Simulation only');
    await preview();
    await click('Cancel simulated visit');
    await state('Cancelled');
    assert.equal(await q('.actions button').count(),0);
    assert.ok(await btn('Done 2').isVisible());
    assert.equal((await writes()).length,2);
    await preview();
    await page.evaluate(()=>document.querySelector('#text').textContent='outdated');
    await click('Copy note');
    await state('Cancelled');
    assert.match(await q('#notice').innerText(),/Preview again/);
    assert.equal((await writes()).length,2);
    await preview();
    await page.evaluate(()=>{window.deny=true;});
    await click('Copy note');
    assert.match(await q('#notice').innerText(),/unavailable/);
    assert.equal((await writes()).length,2);
    console.log('PASS fixture-only result, terminal cancel, stale text and denied clipboard');

    await page.reload();
    assert.equal(await q('.row').count(),5);
    await click('Mine 3');
    assert.equal(await q('.row').count(),3);
    await click('Open 5');
    await select('Riley');
    await click('Take ownership');
    await click('Close without a showing');
    await state('Review closed');
    assert.equal(await q('.actions button').count(),0);
    assert.equal(await page.evaluate(()=>localStorage.length+sessionStorage.length),0);
    assert.deepEqual(issues,[]);
    console.log('PASS review closure, local reset, no external requests or page errors · Chromium '+browser.version());
  } finally {
    await browser.close();
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
