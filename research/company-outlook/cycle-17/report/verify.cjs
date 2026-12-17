// Local rendering and interaction tests. This does not replace the independent financial audit.
// Run with node report/verify.cjs using playwright-core, axe-core and CHROME_BIN.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright-core');
const axe = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const url = pathToFileURL(process.argv[2] || path.join(__dirname, 'index.html')).href;
const failures = [];
let screens = 0, checks = 0, scans = 0;
const periods = ['future','q1','current','long'];

async function audit(p, tag, scan=false) {
  const errors = await p.evaluate(async()=>{
    await document.fonts.ready;
    const errors=[], all=selector=>Array.from(document.querySelectorAll(selector));
    if(document.documentElement.scrollWidth>innerWidth+1) errors.push('page overflow');
    if(/\b(?:NaN|undefined|null|Infinity|[0-9]{4}-[0-9]{2}-[0-9]{2})\b/.test(document.body.innerText)) errors.push('text or dates');
    const overflow=all('bdi,strong,.stat,.badge,th,td,summary,input,select,.company,button').filter(
      e=>e.clientWidth && e.scrollWidth>e.clientWidth+2);
    if(overflow.length) errors.push(['clipped',overflow.slice(0,3).map(e=>[e.tagName,e.textContent.slice(0,50)])]);
    if(all('main h1').length!==1 || all('nav [aria-current="page"]').length!==1) errors.push('heading or navigation');
    if(all('a[target]').some(x=>x.protocol!=='https:' || !x.rel.includes('noreferrer'))) errors.push('source links');
    if(all('select,input').some(x=>!x.labels.length)) errors.push('unnamed filter');
    if(all('.scroll').some(x=>x.tabIndex!==0 || !x.ariaLabel)) errors.push('unnamed table');
    const wrong=document.documentElement.lang==='he'?/\b(graded|accuracy|quarter|filter|detected|missed|declines|company|growth|indicator|precision|forecast|change|warning)\b/i:/[א-ת]/;
    const mixed=all('nav,footer,main label,main button,h1,h2,.badge,.stat').find(x=>wrong.test(x.textContent));
    if(mixed) errors.push(['locale',mixed.textContent.slice(0,80)]);
    return errors;
  });
  screens++;
  if(errors.length) failures.push([tag,errors]);
  if(scan) {
    const findings=await p.evaluate(async()=>{
      const result=await axe.run(document);
      return result.violations.map(v=>({id:v.id,count:v.nodes.length,
        example:v.nodes.slice(0,1).map(n=>[n.html.slice(0,120),n.failureSummary])}));
    });
    scans++;
    if(findings.length) failures.push([tag,'axe',findings]);
  }
}

async function test(browser,width,lang) {
  const p=await browser.newPage({viewport:{width,height:980},offline:true,locale:lang==='he'?'he-IL':'en-US'});
  p.setDefaultTimeout(5000);
  const tag=width+' '+lang, loc=x=>p.locator(x), focus=sel=>p.evaluate(s=>document.activeElement===document.querySelector(s),sel);
  p.on('pageerror',e=>failures.push([tag,e.message]));
  p.on('request',r=>{if(!r.url().startsWith('file:'))failures.push([tag,'network request']);});
  await p.goto(url+(lang==='he'?'?lang=he':''));
  assert.equal(await loc('html').getAttribute('dir'),lang==='he'?'rtl':'ltr');
  const time=await p.evaluate(()=>performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd);
  await p.keyboard.press('Tab');assert(await focus('#skip'));
  await p.keyboard.press('Enter');assert(await focus('#main'));
  const visit=async id=>{
    await loc('nav a[href="#'+id+'"]').click();
    await loc('main[data-view="'+id+'"]').waitFor();
  };
  const horizon=async id=>{
    await loc('button[data-horizon="'+id+'"]').click();
    assert.equal(await loc('[aria-pressed="true"]').getAttribute('data-horizon'),id);
  };
  if (width===390 || width===1440) {
    for(const h of periods) {
      await horizon(h);
      assert.match(await loc('.source-caution').innerText(),lang==='he'?/להולכת גז/:/pipeline companies/);
      assert(await loc('main .supplement').first().isVisible());
      for(const metric of ['accuracy','balanced','precision','recall','fp','fn','severe']) {
        await loc('#measure').selectOption(metric);
        const bars=await p.evaluate(()=>Array.from(document.querySelectorAll('.plot-row:not(.axis)')).map((row,i)=>{
          const m=data.common[state.horizon][modelKeys[i]];
          const ns={fp:m.fp+m.tn,fn:m.fn+m.tp,severe:m.n};
          const raw=ns[state.measure]?m[state.measure]*100/ns[state.measure]:m[state.measure];
          const bar=row.querySelector('i.bar');
          return [raw,bar?Number.parseFloat(bar.style.width):null,row.querySelector('strong').textContent];
        }));
        for(const [raw,shown,label] of bars) {
          if(raw===null) {assert.equal(shown,null);assert.equal(label,'—');}
          else {assert(Math.abs(raw-shown)<.001);assert.equal(label,raw.toFixed(1)+'%');}
          checks++;
        }
      }
    }
    await horizon('future');
    await loc('aside .go').click();
    await loc('main[data-view="companies"]').waitFor();
    assert.equal(await loc('#result').inputValue(),'fn');
    assert((await loc('#count').innerText()).includes('106'));
    await loc('#next').click(); assert((await loc('#count').innerText()).includes('11–20'));
    await loc('#prev').click(); assert(await focus('#count'));
    await loc('#reset').click(); assert(await focus('#query'));
    await loc('#query').fill('Stoneridge');
    assert.equal(await loc('#records .source-caution').count(),0);
    const first=loc('#records summary').first();
    await first.focus(); await p.keyboard.press('Enter');
    const expanded=await loc('#records details[open]').getAttribute('id');
    await loc('#language').click(); assert(await focus('#language'));
    assert.equal(await loc('#records details[open]').getAttribute('id'),expanded);
    assert.equal(await loc('#query').inputValue(),'Stoneridge'); await loc('#language').click();
    await loc('#query').fill('0000000000');assert.equal(await loc('#records details').count(),0);
    assert(await loc('#records [role="status"]').isVisible()); await loc('#reset').click();
    for(const h of periods) {
      await horizon(h);
      for(const [id,dates] of [['0000099250',5],['0000110019',3]]) {
        await loc('#query').fill(id);
        const n=dates-Number(h==='long');
        assert.equal(await loc('#records details').count(),n);
        if(h==='future') {
          const record = loc('#records details').first();
          await record.locator('summary').click();
          assert(await record.locator('.source-caution').isVisible());
          assert((await record.locator('.detail .meta').first().innerText()).includes('CIK '+id));
          assert((await record.locator('.refs a').first().getAttribute('href')).includes('/data/'+Number(id)+'/'));
        }
        await p.evaluate(()=>{for(const d of document.querySelectorAll('#records details'))d.open=true;});
        const warnings=await loc('#records details .source-caution:visible').allInnerTexts();
        assert.equal(warnings.length,n);
        for(const text of warnings) {
          assert(text.includes('2018–2021'));
          assert.match(text,lang==='he'?/תחום פעילות אחד בלבד/:/a single activity/);
        }
      }
      await loc('#query').fill('');
      const mismatch=await p.evaluate(()=>{
        const errors=[];
        for(const [k,m] of Object.entries(data.metrics[state.horizon])){
          state.method=k;
          for(const [result,n] of Object.entries({all:m.attempts, graded:m.n, fn:m.fn, fp:m.fp, tn:m.tn, tp:m.tp,
                severe:m.severe,won:m.won,lost:m.lost,ungraded:m.attempts-m.n})){
            state.result=result;
            const found=matches().length;
            if(found!==n)errors.push([k,result,found,n]);
          }
        }
        resetFilters();list();return errors;
      });
      assert.deepEqual(mismatch,[]);checks+=530;
    }
    await horizon('future');
    await visit('factors');
    assert.equal(await loc('.method').count(),43);
    for(const order of ['precision','recall','balanced','n','delta']) {
      await loc('#sort').selectOption(order);
      assert.equal(await loc('.method').last().locator('.rank').count(),0);
      checks++;
    }
    await loc('#balance').selectOption('fewer');
    assert.deepEqual((await loc('.method').evaluateAll(nodes=>nodes.map(x=>x.id))).sort(),['method-finished','method-wip']);
    await horizon('q1');
    assert.equal(await loc('.method').count(),0);
    await horizon('future');
    await loc('#balance').selectOption('all');
    checks+=2;
    await loc('#method-inventory summary').click();
    await loc('#method-inventory a[data-result="fn"]').click();
    await loc('main[data-view="companies"]').waitFor();
    assert.equal(await loc('#method').inputValue(),'inventory');
    assert((await loc('#count').innerText()).includes('50'));
    await loc('#sample').selectOption('disjoint');
    await audit(p,tag+' subset');
    await loc('#reset').click();
    for(const [group,n] of [['backlog',25],['guided_cases',9],['transfer_cases',12]]) {
      await loc('#sample').selectOption(group);
      assert((await loc('#count').innerText()).includes(String(n)));
      await p.evaluate(()=>Array.from(document.querySelectorAll('#records details')).forEach(d=>d.open=true));
      await audit(p,tag+' '+group);
    }
    await horizon('q1');assert.equal(await loc('#sample').inputValue(),'all');
    await visit('outlooks');
    for(const h of periods) {
      await horizon(h);
      for(const k of ['sales','opmargin','netmargin','op','net','eps']){
        await loc('#growth').selectOption(k);
        assert.equal(await loc('#outlier').count(),['sales','opmargin','netmargin'].includes(k)?1:0);
        checks++;
      }
    }
    await loc('#quality').selectOption('fcf_failure');
    await loc('#secondary').selectOption('distress');
    assert(await loc('.panel .notice').isVisible());
    await audit(p,tag+' secondary');
    await visit('studies');
    assert.equal(await loc('.record').count(),15);
    await loc('#israelCompany').selectOption('Kamada');
    assert.equal(await loc('.record').count(),5);
    await loc('#israelMethod').selectOption('inventory_amount');
    assert.equal(await loc('.record .tp').count(),1);
    await loc('#israelCompany').selectOption('all');
  }
  if(width===1440)await p.evaluate(axe);
  for(const id of ['results','factors','companies','outlooks','studies','validation']){
    await visit(id);
    await p.evaluate(()=>{for(const d of document.querySelectorAll('details'))d.open=true;});
    await audit(p,tag+' '+id,width===1440);
  }
  await p.goBack(); await loc('main[data-view=studies]').waitFor();
  await p.goForward(); await loc('main[data-view=validation]').waitFor();
  await p.close();
  console.log(tag,Math.round(time),'ms to DOM ready');
}

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||'/usr/bin/google-chrome',headless:true});
  try {
    console.log(browser.version());
    for(const w of [390,1440,320,768,900,1100]) await Promise.all(['en','he'].map(lang=>test(browser,w,lang)));
    console.log(screens,'screen states,',checks,'display and filter checks,',scans,'axe scans');
    assert.deepEqual(failures,[]);
  } finally {await browser.close();}
})().catch(e=>{console.error(e,failures.slice(0,4));process.exitCode=1;});
