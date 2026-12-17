/* Static local report rendering checks. No live market-data or financial validation. */
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const {pathToFileURL,fileURLToPath} = require('node:url');
const {chromium} = require('playwright-core');
const axe = require('axe-core');
const url = pathToFileURL(process.argv[2] || path.join(__dirname,'index.html')).href;
const pages = ['results','companies','factors','studies','quality','growth','validation'];
const widths = [320,390,768,900,1100,1440];
const failures = [], timings = [], missingFiles = new Set();
let views=0, scans=0, measures=0, counts=0, changes=0, filters=0;
const outputs=process.env.REPORT_SCREENSHOTS;
if (outputs) fs.mkdirSync(outputs,{recursive:true});
async function audit(p,id,scan) {
  const report=await p.evaluate(async()=>{
    await document.fonts.ready;
    await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
    const all=selector=>Array.from(document.querySelectorAll(selector)), problems=[];
    if (document.documentElement.scrollWidth>innerWidth+1) problems.push('Page overflow');
    if (all('main h1').length!==1 || all('nav [aria-current="page"]').length!==1) problems.push('Page title or navigation');
    const clipped=all('button,input,.selected,.tag,.subject,th,td,summary,select,nav a,footer a,.plot-row,.numbers').filter(
      x=>x.clientWidth && x.scrollWidth>x.clientWidth+2);
    if (clipped.length) problems.push(['Clipped',clipped.slice(0,3).map(x=>[x.tagName,x.textContent.slice(0,38),x.clientWidth,x.scrollWidth])]);
    if (all('select,input').some(e=>!e.labels?.length)) problems.push('No filter label');
    if (all('select').some(e=>e.nextElementSibling.textContent!==e.selectedOptions[0]?.textContent)) problems.push('Filter mismatch');
    if (all('a[target]').some(e=>!['file:','https:'].includes(e.protocol)||!e.rel.includes('noreferrer')||!e.rel.includes('noopener'))) problems.push('Source target');
    if (all('.scroll').some(e=>e.clientWidth && e.scrollWidth>e.clientWidth+1 && (e.tabIndex!==0||!e.getAttribute('aria-label')))) problems.push('Keyboard table scroll');
    if (/\b(?:NaN|undefined|null|Infinity|[0-9]{4}-[0-9]{2}-[0-9]{2})\b/.test(document.body.innerText)) problems.push('Invalid number or ISO date');
    const mixed=document.documentElement.lang==='he'?/\b(?:accuracy|company|precision|forecast|warning|missed|detected|quarter|balanced|result|method|year|earnings)\b/i:/[א-ת]/;
    const offending=all('h1,nav a,footer a,main button,main label,.tag').find(e=>mixed.test(e.textContent));
    if (offending) problems.push(['Interface language',offending.textContent.slice(0,110)]);
    const ids=all('[id]').map(x=>x.id);
    if (new Set(ids).size!==ids.length) problems.push('Duplicate IDs');
    return {problems,local:all('a[target]').filter(e=>e.protocol==='file:').map(e=>e.href)};
  });
  if (report.problems.length) failures.push([id,report.problems]);
  views++;
  if (!process.argv[2]) for(const f of report.local) if(!fs.existsSync(fileURLToPath(f))) missingFiles.add(fileURLToPath(f));
  if (scan) {
    const issues=await p.evaluate(async()=>{
      const {violations}=await axe.run(document);
      return violations.map(v=>[v.id,v.nodes.length,v.nodes[0].html.slice(0,160),v.nodes[0].failureSummary]);
    });
    scans++;
    if (issues.length) failures.push([id,'axe',issues]);
  }
}
async function numeric(p) {
  const tested=await p.evaluate(()=>{
    let measures=0,counts=0,changes=0;
    const failures=[];
    const check=(ok,msg)=>{if(!ok && failures.length<6)failures.push(msg);};
    const all=(s,node=document)=>Array.from(node.querySelectorAll(s));
    const set=(id,v)=>{
      const el=document.getElementById(id);
      el.value=v;
      el.dispatchEvent(new Event('change',{bubbles:true}));
    };
    const rate=(x,y)=>y>0&&typeof x==='number'?x/y*100:null;
    const value=(text,exact)=>exact==null ? text==='—' : text==='<75%' ? exact<75 && exact>74.994 : Math.abs(parseFloat(text)-exact)<.00501;
    const rows=window.STUDY.groups;
    for (const [index,g] of rows.entries()) {
      set('group',index);
      const available=all('#measure option').map(x=>x.value);
      for (const metric of available) {
        set('measure',metric);
        const shown=all('.plot-row');
        check(shown.length===g.rows.length,index+' row count');
        g.rows.forEach((r,j)=>{
          const {tp,fn,tn,fp,issued}=r, n=tp+fn+tn+fp;
          const expected={
            accuracy:rate(tp+tn,n),balanced:(tp+fn)&&(tn+fp)?50*(tp/(tp+fn)+tn/(tn+fp)):null,
            precision:rate(tp,tp+fp),recall:rate(tp,tp+fn),fpRate:rate(fp,fp+tn),
            missRate:rate(fn,fn+tp),coverage:rate(n,g.total),issued:rate(issued,g.total)
          }[metric];
          const row=shown[j], bar=row.querySelector('.track i');
          check(value(row.querySelector('strong').textContent,expected),[index,r.id,metric,'label',expected]);
          check(expected===null?!bar:bar && Math.abs(parseFloat(bar.style.width)-expected)<.001,[index,r.id,metric,'bar',expected]);
          const range=row.querySelector('.whisker');
          if(metric==='accuracy' && Number.isFinite(r.lo)&&Number.isFinite(r.hi)) {
            check(range&&Math.abs(parseFloat(range.style.left)-r.lo)<.001 && Math.abs(parseFloat(range.style.width)+r.lo-r.hi)<.001,
              [index,r.id,'interval',r.lo,r.hi]);
          } else check(!range,[index,r.id,'unexpected interval']);
          measures++;
        });
      }
      const a=document.getElementById('candidate')?.value,b=document.getElementById('reference')?.value;
      const cases=window.STUDY.cases.filter(x=>(x.group??0)===index);
      if (a&&b) {
        const expected=[0,0,0,0];
        for (const c of cases) {
          const truth=Object.hasOwn(c,'actual')?c.actual:c.delta==null?null:c.delta<-.5;
          const x=c.calls[a],y=c.calls[b];
          if ([x,y,truth].some(q=>typeof q!=='boolean')||x===y) continue;
          expected[(truth?0:2)+(x?0:1)]++;
        }
        const shown=all('.transitions bdi').map(el=>Number(el.textContent.replaceAll(',','')));
        check(JSON.stringify(expected)===JSON.stringify(shown),[index,a,b,'changes',expected,shown]);
        changes+=4;
      }
      if (!cases.length) continue;
      for (const method of g.rows) {
        const values={tp:0,fn:0,fp:0,tn:0};
        for (const c of cases) {
          const truth=Object.hasOwn(c,'actual')?c.actual:c.delta==null?null:c.delta<-.5;
          const q=c.calls[method.id];
          if ([truth,q].some(x=>typeof x!=='boolean')) continue;
          values[(q===truth?'t':'f')+(q?'p':'n')]++;
        }
        for (const [k,v] of Object.entries(values)) {check(method[k]===v,[index,method.id,k,method[k],v]);counts++;}
      }
    }
    set('group',0);set('measure','accuracy');
    return {measures,counts,changes,failures};
  });
  measures+=tested.measures;
  counts+=tested.counts;
  changes+=tested.changes;
  if (tested.failures.length) failures.push(['Numerical display',tested.failures]);
}
async function decisions(p) {
  const result=await p.evaluate(()=>{
    let filters=0;
    const errors=[];
    const set=(id,v)=>{
      const el=document.getElementById(id);
      el.value=v;
      el.dispatchEvent(new Event('change',{bubbles:true}));
    };
    const choices=id=>Array.from(document.getElementById(id).options,o=>o.value);
    const caseGroups=choices('caseGroup');
    const data=window.STUDY;
    const membership=Array.from(new Set(data.cases.map(c=>String(c.group??0))));
    if(caseGroups.length!==membership.length||membership.some(x=>!caseGroups.includes(x)))errors.push('case group membership');
    for(const g of caseGroups){
      set('caseGroup',g);
      const cases=data.cases.filter(c=>String(c.group??0)===g);
      const rows=data.groups[g].rows;
      const horizon=data.groups[g].horizon;
      if(horizon) {
        const year=Number(cases[0].date.slice(0,4))+({q1:1,future:1,current:0,long:2})[horizon];
        const years=document.querySelector('#records .period')?.textContent.match(/\d{4}/g);
        if (years?.join('/')!==year+'/'+(year-1)) errors.push([g,'target',horizon,year,years]);
      }
      const selected=g===caseGroups[0]?rows:rows.slice(0,1);
      for(const m of selected){
        set('method',m.id);
        const expected={'':cases.length,tp:m.tp,fp:m.fp,fn:m.fn,tn:m.tn,severe:m.severe??0,
          missing:cases.filter(c=>c.calls[m.id]==null).length,
          unknown:cases.filter(c=>c.actual==null&&c.calls[m.id]!=null).length};
        for(const key of choices('result')){
          set('result',key);
          const shown=parseInt(document.querySelector('#count bdi').textContent.replaceAll(',',''),10);
          const summaries=document.querySelectorAll('#records .item');
          if (shown!==expected[key] || summaries.length!==Math.min(shown,10)) errors.push([g,m.id,key,shown,expected[key]]);
          filters++;
        }
      }
    }
    set('caseGroup',caseGroups[0]);
    return {filters,errors:errors.slice(0,5)};
  });
  if(result.errors.length)failures.push(['Decision filters',result.errors]);
  filters+=result.filters;
}
async function each(browser,width,lang) {
  const p=await browser.newPage({viewport:{width,height:980},offline:true,locale:lang==='he'?'he-IL':'en-US'});
  p.setDefaultTimeout(5000);
  const tag=lang+'-'+width, loc=x=>p.locator(x);
  const focus=sel=>p.evaluate(s=>document.activeElement===document.querySelector(s),sel);
  const go=async key=>{
    await loc('nav a[href="#'+key+'"]').click();
    await loc('main[data-page="'+key+'"]').waitFor();
  };
  const shot=async label=>{
    if (!outputs) return;
    await p.screenshot({path:path.join(outputs,tag+'-'+label+'.png')});
  };
  p.on('pageerror',e=>failures.push([tag,e.message]));
  p.on('request',r=>{
    if (!r.url().startsWith('file:')) failures.push([tag,'Unexpected network request']);
    if (url.endsWith('/complete.html')&&new URL(r.url()).pathname!==new URL(url).pathname)
      failures.push([tag,'Portable file used a second resource']);
  });
  await p.addInitScript(axe.source);
  await p.goto(url+'?lang='+lang);
  assert.equal(await loc('html').getAttribute('dir'),lang==='he'?'rtl':'ltr');
  assert.equal(await loc('main').getAttribute('data-page'),'results');
  timings.push(await p.evaluate(()=>performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd));
  await p.keyboard.press('Tab');assert(await focus('#skip'));
  await p.keyboard.press('Enter');assert(await focus('#main'));
  await p.evaluate(()=>window.scrollTo(0,0));
  if (width===1440 || width===390) await shot('results');
  if (width===1440) {
    await numeric(p);
    if (outputs && lang==='en') {
      const cdp=await p.context().newCDPSession(p);
      for (const type of ['deuteranopia','achromatopsia','none']) {
        await cdp.send('Emulation.setEmulatedVisionDeficiency',{type});
        if (type!=='none') await shot(type);
      }
    }
  }
  if (width===390 || width===1440) {
    const jump=loc('.pair a[href*="r=fn"]');
    if (await jump.count()) {
      await jump.click();
      await loc('main[data-page="companies"]').waitFor();
      assert.equal(await loc('#result').inputValue(),'fn');
      assert.equal(await loc('#records .item').count(),Math.min(10,await p.evaluate(()=>window.STUDY.groups[0].rows[0].fn)));
      await p.goBack();
      await loc('main[data-page="results"]').waitFor();
    }
    const shifts=loc('.transitions a');
    if (await shifts.count()) {
      const href=await shifts.first().getAttribute('href');
      await shifts.first().click();
      await loc('main[data-page="companies"]').waitFor();
      const params=new URLSearchParams(href.split('?')[1]);
      for (const [id,key] of [['method','m'],['compare','b'],['result','r']]) assert.equal(await loc('#'+id).inputValue(),params.get(key));
      assert(await loc('#records .item').count());
      await loc('#reset').click();
      await go('results');
    }
  }
  for (const page of pages) {
    await go(page);
    if (page==='results') {
      await loc('#ledger summary').click();
      await loc('#ledger[open]').waitFor();
    }
    if (page==='companies') {
      if (width===1440) await decisions(p);
      if (await loc('#next').count()) {
        await loc('#next').click();
        assert(await focus('#records summary'));
        await loc('#prev').click();
      }
      const first=loc('#records .item summary').first();
      await first.focus();await p.keyboard.press('Enter');
      const id=await loc('#records details[open]').getAttribute('id');
      if (width===1440 || width===390) {
        await loc('#language').click();assert(await focus('#language'));
        assert.equal(await loc('#records details[open]').getAttribute('id'),id);
        await loc('#language').click();
        await first.scrollIntoViewIfNeeded();
        await shot('decision');
      }
      await loc('#query').fill('zzzzzznoissuer1234');
      assert.equal(await loc('#records .item').count(),0);
      assert(await loc('#records .empty').isVisible());
      await loc('#reset').click();assert(await focus('#query'));
      const name=await loc('#records .subject').first().innerText();
      await loc('#query').fill(name);
      assert(await loc('#records .item').count()>0);
      await loc('#reset').click();
      await p.evaluate(()=>Array.from(document.querySelectorAll('#records .item')).slice(0,2).forEach(d=>d.open=true));
    }
    if (page==='factors'||page==='studies') {
      await loc('#query').fill('zzzzzznomatch1234');assert(await loc('.empty').isVisible());
      await loc('#reset').click();assert(await focus('#query'));
      await loc('#sort').selectOption('name');
      if(await loc('#category option').count()>1)await loc('#category').selectOption({index:1});
      assert(await loc('#records .item').count()>0);
      await loc('#reset').click();
      if (page==='factors') {
        for (const sort of ['netTP','netFP','balanced']) {
          await loc('#sort').selectOption(sort);
          assert((await loc('#sort option:checked').textContent()).trim());
          assert(!/undefined|NaN/.test(await loc('#records').innerText()));
        }
      }
      await loc('#expand').click();
      assert.equal(await loc('#records details:not([open])').count(),0);
      await loc('#expand').click();
      assert.equal(await loc('#records details[open]').count(),0);
      await p.evaluate(()=>Array.from(document.querySelectorAll('#records .item')).slice(0,2).forEach(d=>d.open=true));
    }
    if(['quality','growth','validation'].includes(page) && await loc('#showTopics').isVisible()) {
      assert(await loc('#topicList').isHidden());
      await loc('#showTopics').click();
      const jump=loc('#topicList a').first();
      const destination=(await jump.getAttribute('href')).split('at=')[1];
      await jump.click();
      await loc('#'+destination+':focus').waitFor();
      await loc('#showTopics').click();
      assert(await loc('#topicList').isHidden());
    }
    if(page==='studies' && width===1440) {
      const ids=await loc('main a[href*="entry="]').evaluateAll(nodes=>nodes.map(e=>e.closest('details').id));
      for(const id of ids) {
        await loc('#reset').click();
        if(!await loc('#'+id).evaluate(el=>el.open)) await loc('#'+id+' summary').click();
        const company=await loc('#'+id+' .subject').textContent();
        await loc('#'+id+' a[href*="entry="]').click();
        await loc('main[data-page="companies"]').waitFor();
        assert.equal(await loc('#query').inputValue(),company);
        assert.equal(await loc('#records .subject').first().textContent(),company);
        await loc('#records summary').first().click();
        await loc('#records details[open] a[href^="#studies"]').first().click();
        await loc('main[data-page="studies"]').waitFor();
        assert(await loc('#'+id).evaluate(el=>el.open));
      }
      await loc('#reset').click();
    }
    await audit(p,tag+'-'+page,width===1440);
    if (outputs && (width===1440||width===390) && page!=='results') {
      await p.evaluate(()=>window.scrollTo(0,0));await shot(page);
    }
  }
  await loc('main a[href="#validation?at=files"]').click();
  await loc('#files:focus').waitFor();
  await p.close();
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||'/usr/bin/google-chrome',headless:true});
  try {
    console.log('Browser',browser.version(),'Playwright',require('playwright-core/package.json').version,'axe',axe.version);
    for(const width of widths) for(const lang of ['en','he']) await each(browser,width,lang);
    if(missingFiles.size) failures.push(['Missing local links',[...missingFiles]]);
    console.log({views,scans,measures,counts,changes,filters,loadedMs:[Math.min(...timings),Math.max(...timings)]});
    if(failures.length) {console.error(JSON.stringify(failures.slice(0,12)));process.exitCode=1;}
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
