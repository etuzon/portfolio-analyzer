// Offline behavior, accessibility and rendering checks. Run from any folder.
const { chromium }=require('playwright-core');
const { pathToFileURL }=require('node:url');
const { join }=require('node:path');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const axe=fs.readFileSync(require.resolve('axe-core/axe.min.js'),'utf8');
const name='index.html';
const file=pathToFileURL(join(__dirname,name)).href;
const errors=[];
const screens=[['en',1440,950],['he',390,840],['he',1280,900],['en',390,840],['he',320,780],['en',320,780]];
const tested=[];
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/google-chrome',args:['--no-sandbox']});
  try{
    console.log('Chromium',browser.version(),'file bytes',fs.statSync(join(__dirname,name)).size);
    for(const [lang,width,height] of screens) {
      const p=await browser.newPage({viewport:{width,height},offline:true});
      const started=Date.now();
      p.setDefaultTimeout(4200);
      const tag=lang+'-'+width;
      const scan=process.env.AXE==='1'&&['en-1440','he-390'].includes(tag);
      let scans=0,views=0;
      p.on('pageerror',e=>{errors.push([tag,e.message]);console.error(e.stack)});
      p.on('request',r=>{if(!r.url().startsWith('file:'))errors.push([tag,r.url()])});
      await p.addInitScript(()=>{
        window.layoutShift=0;
        new PerformanceObserver(s=>{for(const e of s.getEntries())if(!e.hadRecentInput)window.layoutShift+=e.value;}).observe({type:'layout-shift',buffered:true});
      });
      await p.goto(file+'?lang='+lang);
      await p.locator('h1').waitFor();
      const load=Date.now()-started;
      if(scan)await p.evaluate(axe);
      const test=async(key,runAxe=true)=>{
        const flags=await p.evaluate(()=>({
          overflow:document.documentElement.scrollWidth-innerWidth,
          undefined:document.querySelector('main').innerText.match(/\b(?:undefined|NaN|null|Infinity)\b/g),
          title:document.querySelector('h1')?.innerText,
          clipped:[...document.querySelectorAll('button,summary,.badge')].filter(e=>e.clientWidth>0&&e.scrollWidth>e.clientWidth+2).map(e=>e.outerHTML.slice(0,130))
        }));
        views++;
        if(flags.overflow||flags.undefined||!flags.title||flags.clipped.length)errors.push([tag,key,flags]);
        if(process.env.OUT)await p.screenshot({path:join(process.env.OUT,tag+'-'+key+'.png')});
        if(scan&&runAxe){
          scans++;
          const violations=await p.evaluate(async()=>(await axe.run()).violations.map(r=>[r.id,r.nodes.slice(0,3).map(n=>[n.target,n.failureSummary])]));
          if(violations.length)errors.push([tag,key,violations]);
        }
      };
      const pick=(id,v)=>p.locator('#'+id).selectOption(v);
      const press=(selector)=>p.locator(selector).first().click();
      const go=async path=>{
        if(width>930)await press('nav a[href="#'+path+'"]');else await pick('where',path);
        await p.locator('nav [aria-current=page][href="#'+path+'"]').waitFor({state:'attached'});
        await test(path);
      };
      assert.equal(await p.locator('html').getAttribute('lang'),lang);
      assert.equal(await p.locator('.series').count(),12);
      const bars=await p.locator('.series .track i').evaluateAll(ns=>ns.map(el=>parseFloat(el.style.width)));
      for(const [i,ratio] of [312/403,294/403,48/53,47/53,295/665,295/665].entries()){
        assert(Math.abs(bars[i]-100*ratio)<.0001,JSON.stringify([i,bars[i],ratio]));
      }
      await test('overview');
      await press('[data-filter=severe_lost][data-sample=US]');
      await p.locator('#query').waitFor();
      assert.equal(await p.locator('.record').count(),1);
      assert.match(await p.locator('.record summary').first().innerText(),/KRONOS/);
      const open=async()=>{
        await p.locator('.record summary').first().focus();
        await p.keyboard.press('Enter');
        await p.locator('.record[open]').first().waitFor();
        assert((await p.locator('.record[open] a[href^=http]').count())>=3);
      };
      await open();
      await p.locator('.record[open] details').evaluateAll(els=>els.forEach(el=>el.open=true));
      await test('filings');
      await press('#lang');
      assert.equal(await p.locator('html').getAttribute('dir'),lang==='he'?'ltr':'rtl');
      assert.equal(await p.locator('.record[open]').count(),1);
      assert.equal(await p.locator('#filter').inputValue(),'severe_lost');
      await press('#lang');
      await go('overview');
      await press('[data-filter=severe_lost][data-sample=BR]');
      await p.locator('#query').waitFor();
      assert.equal(await p.locator('.record').count(),1);
      assert.match(await p.locator('.record summary').first().innerText(),/CINESYSTEM/);
      await open();
      await test('br-case',false);
      await go('warning');
      await pick('sample','US');
      await pick('method','industry');
      await pick('ref','logit');
      await press('[data-filter=paired]');
      await p.locator('#query').waitFor();
      assert.match(await p.locator('[role=status]').innerText(),/665\/781/);
      await press('[data-action=next]');
      assert.match(await p.locator('[role=status]').innerText(),/11–20/);
      await press('[data-action=prev]');
      await pick('filter','severe');
      assert.match(await p.locator('[role=status]').innerText(),/53\/781/);
      const t0=Date.now();
      await p.locator('#query').fill('KRONOS');
      await p.locator('.record').waitFor();
      const latency=Date.now()-t0;
      await p.locator('#query').fill('no matching records 9q3');
      assert.equal(await p.locator('.record').count(),0);
      await press('[data-action=clear]');
      await pick('year','2024');
      await pick('filter','missing');
      assert((await p.locator('.record').count())>0);
      await test('attempts',false);
      await go('warning');
      await pick('ref','base');await pick('method','safe');
      await p.locator('#results details').evaluateAll(els=>els.forEach(e=>e.open=true));
      await pick('panel','every');
      await test('evidence');
      await press('button[data-method=wrate][data-action=select]');
      assert.equal(await p.locator('#method').inputValue(),'wrate');
      await pick('sample','BR');
      assert.equal(await p.locator('#method').inputValue(),'safe');
      await pick('method','industry');
      await pick('ref','logit');
      assert.match(await p.locator('.series').first().locator('xpath=../..').textContent(), /376/);
      assert.equal(await p.locator('#results details .note > b').filter({hasText:'278'}).count(),3);
      await pick('ref','base');
      await pick('method','repeat');
      await go('decisions');
      await go('quality');
      await pick('sample','US');
      await pick('target','fcf_failure');
      await test('cash',false);
      await pick('sample','BR');
      assert.equal(await p.locator('#target').inputValue(),'op_failure');
      await go('growth');
      for(const key of ['profit','net','netmargin','margin','sales']){
        await pick('metric',key);assert.equal(await p.locator('tbody tr').count(),5);
      }
      await go('cases');
      {
        for(const group of ['investors','research','finance']){
          await pick('group',group);
          assert(await p.locator('.story').count()>0);
          await pick('caseFilter','0');
          assert.equal(await p.locator('.story').count(),1);
          assert((await p.locator('.story a[href^=http]').count())>0);
          await test(group,false);
        }
      }
      await go('investment');
      await pick('sample','US');
      await p.locator('#assumption').fill('2');
      assert.match(await p.locator('#cost [role=status]').innerText(),/\+18\.00/);
      await pick('sample','BR');
      assert.match(await p.locator('#cost [role=status]').innerText(),/−1\.00/);
      await p.locator('#assumption').fill('-1');
      assert.doesNotMatch(await p.locator('#cost [role=status]').innerText(),/\d+\.\d+/);
      await press('[data-action=reset-cost]');
      assert.equal(await p.locator('#assumption').inputValue(),'');
      assert.equal(await p.locator('tbody tr').count(),41);
      await go('methods');
      await p.locator('main details').evaluateAll(els=>els.forEach(e=>e.open=true));
      await test('definitions',false);
      const cls=await p.evaluate(()=>window.layoutShift);
      tested.push({tag,load,latency,cls,views,scans});
      console.log(tested.at(-1));
      await p.close();
    }
    if(errors.length)console.error(JSON.stringify(errors,null,2));
    assert.equal(errors.length,0);
  }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1});

