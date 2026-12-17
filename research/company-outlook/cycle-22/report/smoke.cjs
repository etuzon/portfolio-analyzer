// Browser checks for the local, static report. Requires Playwright Core and Chrome.
// Run after generating data.js and rebuilding standalone.html.
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const {chromium}=require('playwright-core');

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_BIN || '/usr/bin/google-chrome'});
  try {
    const p=await browser.newPage({viewport:{width:1350,height:800}});
    p.setDefaultTimeout(5000);
    const errors=[];
    p.on('pageerror',e=>errors.push(e.message));
    p.on('request',r=>{ if (r.url().startsWith('http')) errors.push('Unexpected network request') });
    const url=pathToFileURL(path.resolve(__dirname, process.argv[2] || 'standalone.html')).href;
    await p.goto(url);
    const side=await p.evaluate(()=>({pages:[...document.querySelectorAll('nav a')].map(a=>a.hash),cases:window.STUDY.cases.length,models:window.STUDY.models.length,load:performance.getEntriesByType('navigation')[0].loadEventEnd}));
    console.log('Initial load in ms',side.load,'sections',side.pages.length,'cases',side.cases,'models',side.models);
    assert(side.pages.includes('#models') && side.pages.includes('#cases'));
    assert.equal(new Set(side.pages).size,side.pages.length);
    async function navigate(hash) {
      const menu=p.locator('nav summary');
      if(await menu.isVisible()) await menu.click();
      await p.locator('nav a[href="'+hash+'"]').click();
      await p.waitForFunction(h=>location.hash===h && document.querySelector('nav a[aria-current]').hash===h,hash);
    }
    async function check() {
      const s=await p.evaluate(()=>({width:window.innerWidth,body:document.documentElement.scrollWidth,missing:/\b(?:undefined|NaN)\b|\[object Object\]/.test(document.querySelector('main').innerText),title:document.title}));
      assert(s.body<=s.width && !s.missing,JSON.stringify(s));
      assert.deepEqual(errors,[]);
    }
    for (const [width,lang] of [[1350,'en'],[375,'he'],[320,'en']]) {
      await p.setViewportSize({width,height:800});
      if (await p.locator('html').getAttribute('lang')!==lang) await p.click('#language');
      assert.equal(await p.locator('html').getAttribute('dir'),lang==='he'?'rtl':'ltr');
      for (const hash of side.pages) {
        await navigate(hash);
        if (hash==='#cases') {
          await p.fill('#search','BA49D02CB8B1');
          assert.equal(await p.locator('main details').count(),0);
          await p.click('#reset');
          await p.selectOption('#filter','miss');
          const n=await p.evaluate(()=>window.STUDY.cases.filter(c=>c.market==='US' && c.flags?.includes('miss')).length);
          assert.equal(await p.locator('main details').count(),Math.min(n,18));
          if(n) {
            await p.locator('main summary').first().focus();
            await p.keyboard.press('Enter');
            assert(await p.locator('details[open] .case-body').first().isVisible());
          }
          await p.click('#reset');
        } else if (hash==='#models') {
          const panels=await p.locator('#panel option').count();
          let n=0;
          for (let i=0;i<panels;i++) {
            await p.selectOption('#panel',String(i));
            n+=await p.locator('tbody tr').count();
            assert.equal(await p.locator('tbody tr').count(),await p.locator('.plot .item:not(.axis)').count());
          }
          assert.equal(n,side.models);
          await p.selectOption('#panel','0');
          await p.selectOption('#measure','precision');
          await p.selectOption('#order','desc');
        }
        await check();
      }
      console.log('Passed',lang,width);
    }
  } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
