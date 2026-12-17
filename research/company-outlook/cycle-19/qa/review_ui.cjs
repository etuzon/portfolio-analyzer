// Independent offline checks. Invoke with playwright-core and axe-core on NODE_PATH.
const assert = require('node:assert/strict');
const {chromium}=require('playwright-core');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const fs=require('node:fs');
const url=pathToFileURL(path.resolve(__dirname,'../report/index.html')).href;
const faults=[],notes=[],fail=(key,v)=>faults.push([key,v]);

const screens=['summary','compare','factors','explorer','cases','australia','returns','growth','limits'];
const widths=[1440,390,320];
const shot=process.env.SHOT_DIR;
async function test(p,lang,width) {
 const stamp=lang+' '+width;
 p.on('pageerror',e=>fail(stamp,e.message));
 p.on('request',r=>{if(!r.url().startsWith('file:'))fail('network',r.url())});
 p.setDefaultTimeout(3500);
 await p.goto(url+'?lang='+lang);
 const named=async (q)=>await p.locator(q).innerText();
 const clicked=async id=>p.locator('[data-do="'+id+'"]').first().click();
 const option=async (id,v)=>p.selectOption('#'+id,v);
 const data=async id=>p.locator('#'+id+' option').evaluateAll(all=>all.map(x=>x.value));
 const go=async id=> {
    await p.locator('nav a[href="#'+id+'"]').click();
    await p.locator('nav a[href="#'+id+'"][aria-current="page"]').waitFor({state:'attached'});
 };
 const check=async name=>{
   const snap=await p.evaluate(()=>{
     const global=document.documentElement.scrollWidth-innerWidth;
     const title=document.querySelector('h1')?.innerText;
     const ids=[...document.querySelectorAll('[id]')].map(x=>x.id);
     const text=document.querySelector('main').innerText;
     const off=[...document.querySelectorAll('h1,h2,h3,p,li,select,label,.row,.stats,.decision,button,details,summary,.box')].filter(x=>x.offsetWidth&&x.scrollWidth>x.clientWidth+2).map(x=>[x.tagName,x.id,x.className,x.scrollWidth-x.clientWidth,x.innerText.slice(0,48)]);
     const broken=[...document.querySelectorAll('main a')].map(x=>x.getAttribute('href')).filter(h=>!h||!/^https:\/\/|^\.\.\/|^#/.test(h));
     const local=[...document.querySelectorAll('main a')].map(x=>x.getAttribute('href')).filter(h=>h.startsWith('../'));
     const raw=[...document.querySelectorAll('main select option')].filter(x=>x.value===x.innerText&&/[a-z]{3}/.test(x.value)).map(x=>x.value);
     return {lang:document.documentElement.lang,dir:document.documentElement.dir,global,title,ids:ids.length-new Set(ids).size,broken,local,raw,off:off.slice(0,3),unknown:text.match(/\b(?:undefined|NaN|null|Infinity)\b|\[object Object\]/g),hebrew:/[א-ת]/.test(text)};
   });
   for (let k of ['global','unknown','ids'])if(snap[k])fail(stamp+' '+name+' '+k,snap[k]);
   for (let k of ['raw','broken'])if(snap[k].length)fail(stamp+' '+name+' '+k,snap[k]);
   if(!snap.title||snap.lang!==lang||snap.dir!==(lang==='he'?'rtl':'ltr')||snap.hebrew!==(lang==='he'))fail(stamp+' '+name+' language/heading',snap);
   if(snap.off.length)notes.push([stamp,name,snap.off]);
   for(let f of snap.local)if(!fs.existsSync(path.resolve(path.dirname(__dirname),'report',decodeURI(f.split('#')[0]))))fail(stamp+' '+name+' unavailable link',f);
 };
 if(width===1440)await p.addScriptTag({content:fs.readFileSync(require.resolve('axe-core/axe.min.js'),'utf8')});
 for(let tab of screens) {
   await go(tab);
   await check(tab);
   if(shot&&['summary','compare','explorer','australia'].includes(tab)){
      await p.screenshot({path:path.join(shot,tab+'-'+lang+'-'+width+'.png')})
   }
   if(width===1440) {
      const issues=await p.evaluate(async()=> (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(e=>[e.id,e.impact,e.nodes.length,e.nodes[0]?.target]));
      if(issues.length)fail(stamp+' '+tab+' axe',issues)
   }
 }
 const display=async()=>named('#results [role=status]');
 const count=async n=>{const z=await display();if(!z.includes('/ '+n+' ' )&&!z.includes('/ '+n+'\n'))fail(stamp+' expected '+n,z)};
 await go('summary');
 assert((await named('.hero')).includes(lang==='he'?'ביזלי':'Beasley'));
 for(let v of ['israel','investors','stations']) {
   await go('cases');
   await option('story',v);
   await go('summary');
   await p.locator('main a[href="#cases"]').first().click();
   assert.equal(await p.inputValue('#story'),'severe');
   assert.equal(await p.locator('[data-do^="case-"]').count(),13);
   await go('summary');
 }
 await clicked('quiet');
 await count(237);
 await option('ec','1');await count(10);
 await option('eg','tp');await count(6);
 await clicked('reset');await count(781);
 await clicked('next');assert((await display()).includes('13–24'));
 await clicked('prev');await count(781);
 await option('ey','2023');await p.fill('#query','0001043337');await count(1);
 await p.locator('details.decision summary').first().click();
 await check('expanded');
 await p.locator('#lang').click();
 assert.equal(await p.locator('details.decision[open]').count(),1);
 assert.equal(await p.inputValue('#ey'),'2023');
 await p.locator('#lang').click();
 await p.fill('#query','nothing-like-this-issuer');
 assert.equal(await p.locator('details.decision').count(),0);
 await clicked('reset');
 await option('eh','q4');await count(850);
 await option('eh','long');await count(619);
 await option('eh','q1');await count(850);
 await clicked('reset');
 await option('eo','severe');await option('escope','quiet');await count(13);
 await go('compare');
 await clicked('prior');await count(69);
 await option('ef','lost');await count(10);
 await option('ef','gained');await count(3);
 await go('compare');
 for(let a of ['pair','all','without18']){
   await option('panel',a);
   await option('m',a==='pair'?'wrate':'controls');
   if(await p.locator('[data-do="matched"]').count()){
      await clicked('matched');
      await check('match '+a);
      await go('compare');
   }
 }
 await go('cases');
 for(let v of ['israel','investors','stations','severe']){
   await option('story',v);
   await p.locator('main details').evaluateAll(a=>a.forEach(d=>d.open=true));
   await check('expanded '+v);
   if(v==='stations') {
      assert.equal(await p.locator('main details table tbody tr').count(),26);
      const page=await named('main');
      assert(page.includes('29.05%') && page.includes('31.51%') && page.includes('29.08%'));
   }
   if(v==='severe'){
      for(let url of ['https://www.prnewswire.com/news-releases/avalon-holdings-corporation-announces-second-quarter-results-301898723.html','https://intisoid.com/wp-content/uploads/2025/11/INIS-2025-Q3-PR_20251113_FinalR1.pdf#page=3'])assert(await p.locator('main a[href="'+url+'"]').count()>0);
   }
 }
 await clicked((await p.locator('[data-do^="case-"]').first().getAttribute('data-do')));await count(1);
 await go('australia');
 for(let v of await data('au')){
   await option('au',v);
   for(let m of await data('am')){await option('am',m);await check(v+' '+m)}
 }
 await go('returns');
 for(let v of await data('scope')){
   await option('scope',v);
   for(let d of await data('decline')){await option('decline',d);await check(v+' '+d)}
 }
 await go('growth');
 for(let g of await data('gt')){await option('gt',g);await check(g)}
 await go('factors');
 for(let m of await data('fm')){await option('fm',m);await check(m)}
}
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BIN||'/usr/bin/google-chrome'});
 try{
 for(let w of widths)for(let l of ['en','he']){
    let p=await browser.newPage({viewport:{width:w,height:w===1440?900:810},offline:true,locale:l==='he'?'he-IL':'en-US'});
    try{await test(p,l,w);console.log('tested',w,l)}
    catch(e){fail('exception '+w+l,e.message+' '+e.stack.slice(-270)); console.log('script error',faults.at(-1));break}
    finally{await p.close()}
 }
 }finally{await browser.close()}
 console.log('potential internal overflow',notes.length,JSON.stringify(notes.slice(0,6)));
 console.log('faults',faults.length,JSON.stringify(faults.slice(0,16)));
 if(faults.length)process.exitCode=1
})();
