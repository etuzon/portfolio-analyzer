// Direct browser actions against the local files. Expected values traced independently in audit.py, aggregate.py and exceptions.py.
const assert = require('node:assert/strict');
const {chromium} = require('playwright-core');
const {pathToFileURL} = require('node:url');
const path = require('node:path');
const root=pathToFileURL(path.resolve(__dirname,'../report',process.argv.includes('--portable')?'complete.html':'index.html')).href;
const draft=process.argv.includes('--draft');
const errors=[];
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME || '/usr/bin/google-chrome', headless:true});
 try {
  const p=await browser.newPage();
  p.setDefaultTimeout(3000);
  p.on('pageerror',e=>errors.push(String(e)));
  p.on('request',r=>{if (!r.url().startsWith('file:')) errors.push(r.url());});
  const text=async selector=>(await p.locator(selector).first().innerText()).replace(/\s+/g,' ').trim();
  const pick=async (selector,v)=>{await p.selectOption('#'+selector,String(v));assert.equal(await p.inputValue('#'+selector),String(v));};
  const count=async (n,total)=>assert.ok((await text('#count')).includes(n+' / '+total),[await text('#count'),n,total].join(' '));
  const navigate=async id=>{
    const link=p.locator('nav a[href="#'+id+'"]');
    await link.click();
    await p.waitForFunction(x=>document.querySelector('nav a[aria-current=page]').hash==='#'+x,id);
    assert.equal(await p.locator('main h1').count(),1);
  };
  const checked=async()=>{
    const bad=await p.evaluate(()=>{
      const failures=[];
      if(document.documentElement.scrollWidth>innerWidth+1) failures.push('body overflow');
      const labels=[...document.querySelectorAll('summary,.selected,.plot-row,td,th,input,button,.copy,.subject')];
      for(const e of labels) if(e.clientWidth&&e.scrollWidth>e.clientWidth+3) failures.push(e.outerHTML.slice(0,92));
      const dates=[...document.querySelectorAll('time[datetime]')];
      for(const el of dates)if(el.textContent!==el.dateTime.split('-').reverse().join('/')) failures.push(el.textContent);
      if(/\d{4}-\d{2}-\d{2}|undefined|NaN|\[object Object\]/.test(document.body.innerText)) failures.push('date or raw placeholder');
      if(document.documentElement.lang==='en'&&/[א-ת]/.test(document.querySelector('main').innerText)) failures.push('English');
      if(document.documentElement.lang==='he'&&!/[א-ת]/.test(document.querySelector('h1').innerText)) failures.push('Hebrew');
      return failures;
    });
    assert.deepEqual(bad.slice(0,3),[],p.url());
  };
  let views=0;
  for(const width of [320,390,1024,1440]) for (const lang of ['en','he']) {
   await p.setViewportSize({width,height:800});
   await p.goto(root+'?lang='+lang+'#results');
   await p.waitForSelector('.plot-row');
   assert.equal(await p.getAttribute('html','dir'),lang==='he'?'rtl':'ltr');
   const main=await text('main');
   for (const v of ['59.42%','41 / 69','69 / 781']) assert.ok(main.includes(v),v);
   assert.deepEqual((await text('.transitions')).match(/\d+/g),['3','10','7','17']);
   await checked(); views++;
   for(const id of ['companies','factors','studies','quality','growth','validation']) {
    await navigate(id); await checked(); views++;
    if(!draft) assert.ok((await text('main')).length>250,id);
   }
   if(width!==390&&width!==1440)continue;
   await navigate('results');
   for(const [measure,expected] of Object.entries({precision:'29.41%',recall:'23.81%',coverage:'8.83%',issued:'9.22%',balanced:'49.40%'})){
     await pick('measure',measure);
     assert.equal(await text('.plot-row strong'),expected);
   }
   await pick('group','20'); assert.equal(await text('.plot-row strong'),'—');
   await pick('group','26'); await pick('measure','accuracy');
   assert.equal(await text('.plot-row strong'),'100.00%');
   await pick('group','0');
   await p.locator('.transitions a').first().click();
   await p.waitForSelector('#caseGroup');
   await count(3,69);
   assert.equal(await p.inputValue('#compare'),'q3own');
   await pick('result','lost'); await count(10,69);
   await p.click('#reset');
   for(const [result,n] of Object.entries({severe:5,unknown:3,missing:0,fn:16,tp:5,tn:36,fp:12})) {
    await pick('result',result);
    await count(n,72);
   }
   await p.click('#reset');
   await p.fill('#query','kodak');await pick('year','2023');await count(1,1);
   const summary=p.locator('#records details summary').first();
   await summary.focus();await p.keyboard.press('Enter');
   if(!await p.locator('#records details[open]').count())await p.keyboard.press('Enter');
   const record=await text('#records details[open]');
   assert.ok(record.includes('12/12/2023')&&record.includes('1.03')&&record.includes('2024'),record);
   assert.ok((await p.locator('#records details[open] a[href*="www.sec.gov/Archives/edgar/"]').count())>=3);
   await checked();
   await p.fill('#query','zz_no_result_zzz'); await count(0,0);
   await p.click('#reset'); await count(72,72);
   await pick('caseGroup','1'); await count(62,62);
   await pick('caseGroup','26'); await count(5,5);
   await pick('result','missing'); await count(1,5);
   assert.ok((await text('#records')).includes('NCC'));
   await p.click('#language');
   assert.equal(await p.getAttribute('html','lang'),lang==='he'?'en':'he');
   await count(1,5);
   if(!draft) {
     await navigate('growth');
     assert.match(await text('main'),/20\.85/);
     assert.match(await text('main'),/16\.08/);
     await navigate('studies');
     await p.fill('#query','zz_no_result_zzz');
     assert.ok((await text('#count')).includes('0 / '));
     await p.click('#reset');
     assert.ok((await p.locator('#records details').count())>0);
   }
  }
  assert.deepEqual(errors,[]);
  console.log('Browser views',views,'languages en/he, widths 320 390 1024 1440. No network requests or script errors.');
 } finally {await browser.close();}
})().catch(err=>{console.error(err.message.slice(0,650));console.error(err.stack.split('\n').filter(x=>x.includes('browser.cjs')).join('\n'));process.exitCode=1});
