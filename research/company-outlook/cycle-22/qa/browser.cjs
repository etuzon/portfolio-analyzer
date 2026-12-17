/* Independent reader acceptance in isolated Chrome, offline and with the real generated files. */
const assert = require('node:assert/strict');
const { chromium }=require('playwright-core');
const { pathToFileURL }=require('node:url');
const { resolve }=require('node:path');
const axe=require('axe-core');

async function inspect(page,id,lang,width) {
  let p=await page.evaluate(()=>{
    const main=document.querySelector('main');
    const visible=main.innerText;
    const bad=[...main.querySelectorAll('table')].filter(e=>{
      const r=e.closest('.scroller');
      return !(r && r.tabIndex===0 && r.getAttribute('role')==='region' && r.getAttribute('aria-label'));
    }).length;
    const nav=document.querySelector('#contents [aria-current="page"]');
    const clipped=[...main.querySelectorAll('article, strong, button, h1, h2, h3, dd, dt, p, .case, .item, .pane')].filter(e=>e.clientWidth>0 && e.scrollWidth>e.clientWidth+1 && !e.closest('.scroller')).map(e=>[e.className,e.tagName,e.clientWidth,e.scrollWidth,e.innerText.slice(0,50)]);
    return {width:document.documentElement.scrollWidth,bad,clipped,uri:nav?.getAttribute('href'), lang:document.documentElement.lang, dir:document.documentElement.dir,
        h:main.querySelectorAll('h1').length, mixed:[...visible.matchAll(/\b(?:undefined|NaN|Infinity|null)\b|\d{4}-\d\d-\d\d/g)].map(x=>x[0]),
        localized:document.documentElement.lang==='en'?!/[א-ת]/.test(visible):!/(?:^|\s)(?:Reset|Accuracy|Previous|Next|Cycle|Unknown|Missing|Sort|Clear|False alarm|Alert|Industry|Order|Search|Matched|Published|No data)(?:\s|$)/.test(visible),
        tables:main.querySelectorAll('table').length,figures:main.querySelectorAll('figure').length};
  });
  let ctx=[lang,width,id,p];
  assert.equal(p.lang,lang,JSON.stringify(ctx));
  assert.equal(p.dir,lang==='he'?'rtl':'ltr');
  assert.equal(p.uri,'#'+id);
  assert(p.width<=width,JSON.stringify(ctx));
  assert.equal(p.bad,0,JSON.stringify(ctx));
  assert.equal(p.h,1);
  assert(p.localized && !p.mixed.length,JSON.stringify(ctx));
  if(p.clipped.length)console.log('Inspect wrapping',lang,width,id,p.clipped.slice(0,4));
  return [p.tables,p.figures];
}
async function move(page,id,width){
  if(width<=950)await page.locator('#contents summary').click();
  await page.locator('#contents a[href="#'+id+'"]').click();
  await page.waitForFunction(id=>document.querySelector('#contents [aria-current="page"]')?.getAttribute('href')==='#'+id,id);
}
async function interactions(page,lang,width) {
  const q=s=>page.locator(s);
  const select=(s,v)=>q('#'+s).selectOption(v);
  const status=async txt=>assert((await q('#case-status').innerText()).includes(String(txt)),[lang,width,txt,await q('#case-status').innerText()].join(' '));
  const go=id=>move(page,id,width);
  await go('cases');
  await status(781);
  assert.equal(await q('#results details.case').count(),18);
  await q('#pager button').last().click();
  await status('19–36');
  await select('filter','false');await status(332);
  await select('case-market','CN');await status(74);
  await select('filter','miss');assert.equal(await q('#results details.case').count(),0);
  await select('filter','switch');await status(9);
  await select('case-market','');await status(25);
  await select('filter','disagree');await status(337);
  await q('#reset').click();await status(781);
  await select('filter','miss');await status(2);
  await q('#search').fill('beaSLEy');
  assert.equal(await q('#results details.case').count(),1);
  const summary=q('details.case summary').first();
  await summary.focus();await page.keyboard.press('Enter');
  await q('details.case[open]').waitFor();
  assert((await q('.case-body').innerText()).includes('12/12/2021')|| (await summary.innerText()).includes('12/12/2021'));
  assert((await q('.case-body a[href^="https://www.sec.gov"]').count())>=5);
  await q('#language').click();
  assert.equal(await q('#search').inputValue(),'beaSLEy');
  assert.equal(await q('#filter').inputValue(),'miss');
  await q('details.case[open]').waitFor();
  await inspect(page,'cases',lang==='en'?'he':'en',width);
  await q('#language').click();
  await q('#search').fill('qqqqqqqq-no-issuer');
  assert.equal(await q('details.case').count(),0);
  await q('#reset').click();
  await select('case-market','CN');
  await q('#search').fill('600482');
  assert((await q('details.case').count())>0);
  await q('details.case summary').last().click();
  assert((await q('details.case[open] .case-body').innerText()).includes('480.441'));
  if(lang==='he'){
    let spans=await q('details.case[open] .case-body p bdi[dir="ltr"]').allTextContents();
    for(let s of ['1,041.163 → 480.441','29,691.242 → 27,014.189','17,614.325 → 18,773.674','-0.96 / -3.51 / -2.09 / -2.48','-331.777'])assert(spans.includes(s),JSON.stringify(spans));
    if(process.env.SNAP)await q('details.case[open]').screenshot({path:'qa/corrected-'+width+'.png'});
  }
  await q('#reset').click();
  await go('models');
  const options=await q('#panel option').count();
  for(let i=0;i<options;i++){
    await select('panel',String(i));
    assert((await q('#plots tbody tr').count())>0);
    await inspect(page,'models',lang,width);
  }
  await select('panel','0');await select('measure','lower');await select('order','desc');
  assert((await q('#plots').innerText()).includes('39.30%'));
  await select('order','asc');await select('measure','precision');await select('measure','severe');
  assert((await q('#plots').innerText()).includes('96.2%'));
  await go('pairs');
  await select('support','all');
  await select('market','CN');await select('reference','pressure');
  assert.equal(await q('#matched tbody tr').count(),51);
  await select('support','new');
  assert.equal(await q('#matched tbody tr').count(),10);
  await select('support','changed');
  assert((await q('#matched tbody tr').count())>0);
  await select('market','US');await select('reference','collected');
  assert.equal(await q('#matched tbody tr').count(),0);
  await select('reference','pressure');await select('support','all');
  const table=q('#matched .scroller');
  await table.focus();await page.keyboard.press(lang==='he'?'ArrowLeft':'ArrowRight');
  await page.waitForFunction(()=>Math.abs(document.querySelector('#matched .scroller').scrollLeft)>0);
  await go('risk');
  const values=()=>q('.shocks + [role="status"] dd').allTextContents();
  const input=(i,v)=>q('.shocks input').nth(i).fill(v);
  assert.deepEqual(await values(),['94.48','-0.42','-0.44','4.20']);
  await input(2,'61');assert.deepEqual(await values(),[]);
  await input(2,'0');await input(0,'0');assert.deepEqual(await values(),[]);
  await input(0,'100');await input(3,'100');await input(4,'0');
  assert.deepEqual(await values(),['0.00','-96.00','—','—']);
  await q('.shocks button').click();
  assert.deepEqual(await values(),['94.48','-0.42','-0.44','4.20']);
}
async function run(browser,file,width,lang,exercise){
  const context=await browser.newContext({viewport:{width,height:842},offline:true,serviceWorkers:'block',reducedMotion:'reduce'});
  const page=await context.newPage();
  page.setDefaultTimeout(5000);
  const errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  page.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
  await page.goto(pathToFileURL(resolve('report',file)).href+'?lang='+lang);
  let ids=await page.locator('#contents a').evaluateAll(nodes=>nodes.map(e=>e.hash.slice(1)));
  assert(ids.length===18);
  const counts=[0,0];
  if(process.env.AXE)await page.addScriptTag({content:axe.source});
  for(let id of ids){
    if(id!==ids[0])await move(page,id,width);
    let info=await inspect(page,id,lang,width);
    counts[0]+=info[0]; counts[1]+=info[1];
    if(id===ids[0]){
      const hero=await page.locator('.hero').innerText();
      for(let n of ['51 / 53','286 / 665','332 / 547','96.2%','43.0%','60.7%'])assert(hero.includes(n),n+' '+hero);
    }
    if(process.env.SNAP && ['summary','models','risk','cases','pairs'].includes(id))await page.screenshot({path:'qa/'+id+'-'+lang+'-'+width+'.png'});
    if(process.env.AXE && ['summary','models','cases','pairs','risk','capitalcn','sectors','china'].includes(id)){
      const issues=await page.evaluate(async()=> (await window.axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(v=>({id:v.id,n:v.nodes.length,target:v.nodes[0].target})));
      if(issues.length)console.log('Axe',file,lang,width,id,issues);
    }
  }
  if(exercise)await interactions(page,lang,width);
  assert.deepEqual(errors,[]);
  console.log('Passed',file,lang,width,'sections',ids.length,'tables',counts[0],'figures',counts[1],'control sequence',exercise);
  await context.close();
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||'/usr/bin/google-chrome',headless:true,args:['--disable-background-networking','--disable-sync']});
  try{
    console.log('Chrome',browser.version(),'axe',process.env.AXE?axe.version:'off');
    let plans=[['standalone.html',1366,'en',true],['index.html',375,'he',true],['standalone.html',320,'he',true],['index.html',1366,'he',true],['index.html',320,'en',true],['standalone.html',375,'en',true]];
    for(let i=0;i<plans.length;i+=2){
      let result=await Promise.allSettled(plans.slice(i,i+2).map(args=>run(browser,...args)));
      for(let r of result)if(r.status==='rejected')console.error(r.reason);
      if(result.some(r=>r.status==='rejected'))throw Error('inspect failed plan');
    }
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
