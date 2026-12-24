// Read the actual connected Desk. No injected application state or mocked HTTP.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const input = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const base = 'http://127.0.0.1:8784';
(async () => {
  const browser = await chromium.launch({
    executablePath:process.env.CHROMIUM_PATH || undefined,
    args:['--disable-gpu','--disable-background-networking']
  });
  try {
    const page = await browser.newPage({serviceWorkers:'block'});
    const faults = [];
    page.setDefaultTimeout(8000);
    page.on('pageerror', () => faults.push('page'));
    await page.route('**/*', route => {
      const req = route.request(), h = req.headers();
      if (new URL(req.url()).origin !== base || h.authorization || h['x-ava-signature']) {
        faults.push('origin or credential');
        return route.abort();
      }
      return route.continue();
    });
    await page.goto(base);
    const ready = () => page.waitForSelector('#mock:not([inert])',{state:'attached'});
    await ready();
    const item = page.locator('#queue button[data-id="'+input.id+'"]');
    if (input.status === 'pending_approval') {
      await item.click();
      await ready();
      assert.equal(await item.getAttribute('aria-pressed'),'true');
    } else {
      assert.equal(await item.count(),0);
      await page.locator('details:has(#lookupForm) summary').click();
      await page.fill('#lookupId',input.id);
      await page.click('#lookupForm button');
      await ready();
    }
    const card = page.locator('#selected article');
    assert.equal(await card.getAttribute('data-id'),input.id);
    assert.equal(await card.getAttribute('data-revision'),String(input.revision));
    assert.equal(await card.getAttribute('data-status'),input.status);
    const text = await card.innerText();
    for (let expected of [input.listing_ref, input.id, 'Input '+input.input_revision, 'No real showing is confirmed.'])
      assert.ok(text.includes(expected));
    const history = JSON.parse(await card.locator('pre').textContent());
    assert.equal(history.approval_id,input.approval_id);
    assert.equal(history.confirmed,false);
    if (input.status==='confirmed') assert.match(text,/Simulation only/);
    if (input.status==='cancelled') assert.equal(await card.locator('[data-op]:not([data-op="read"])').count(),0);
    assert.deepEqual(faults,[]);
    process.stdout.write(browser.version());
  } finally {await browser.close();}
})().catch(() => {process.exitCode=1;});
