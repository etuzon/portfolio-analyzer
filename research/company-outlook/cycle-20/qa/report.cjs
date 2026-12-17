// Independent checks of the bundled file, offline rendering and navigation.
const { chromium }=require('playwright-core');
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const root=path.resolve(__dirname,'..');
if(process.env.CAPTURE) fs.mkdirSync(path.join(__dirname,'screens'),{recursive:true});
const target=path.join(root,'report/index.html');
const html=fs.readFileSync(target,'utf8');
const data=JSON.parse(html.match(/<script type="application\/json" id="data">([\s\S]*?)<\/script>/)[1]);
const tbl=name=>data.tables[name].slice(1).map(r=>Object.fromEntries(r.map((v,i)=>[data.tables[name][0][i],v])));
const all=tbl('ledger'), pairs=tbl('pairs'), growth=tbl('growth');
const calls=(s,m,b)=>pairs.find(r=>r.sample===s&&r.method===m&&r.ref===b);
const axs=fs.readFileSync(require.resolve('axe-core/axe.min.js'),'utf8');
const failed=[];
const read=f=>JSON.parse(fs.readFileSync(path.join(root,f),'utf8'));
for(const group of ['finance','investors','research']){
  assert.deepEqual(data.cards[group],read((group==='research'?'':group+'/')+'cards.json'));
}
assert.deepEqual(data.findings,read('findings.json'));
assert.equal(Object.values(data.cards).flat().length,17);
assert.equal(all.length,1966);
assert(html.includes(fs.readFileSync(path.join(root,'report/report.js'),'utf8')));
assert(html.includes(fs.readFileSync(path.join(root,'report/style.css'),'utf8')));
const sections=['overview','warning','decisions','quality','growth','cases','investment','methods'];
async function language(browser,width,lang){
  const isHe=lang==='he',lg=width>930;
  const tag=lang+'-'+width;
  const p=await browser.newPage({offline:true,viewport:{width,height:lg?960:780}});
  p.setDefaultTimeout(4000);
  let visits=0, tests=0, scans=0;
  p.on('request',r=>{if(!r.url().startsWith('file:')) failed.push([tag,'request',r.url()]);});
  p.on('pageerror',e=>failed.push([tag,e.message]));
  const pick=(id,value)=>p.locator('#'+id).selectOption(value);
  const go=async key=>{
    if(lg)await p.locator('nav a[href="#'+key+'"]').click();
    else await pick('where',key);
    await p.waitForFunction(key=>document.querySelector('nav a[aria-current=page]').hash==='#'+key,key);
    assert.equal(await p.locator('h1').count(),1);
    visits++;
  };
  const audit=async (section,scan=false)=>{
    const problems=await p.evaluate(()=>{
      const body=document.body.innerText;
      const flags=body.match(/\b(undefined|null|NaN|Infinity)\b|\d{4}-\d\d-\d\d/g);
      const duplicateIds=[...document.querySelectorAll('[id]')].filter(e=>document.getElementById(e.id)!==e);
      const escaped=document.documentElement.scrollWidth>innerWidth;
      const clipped=[...document.querySelectorAll('summary,button,.badge,[role=status],header a')].filter(e=>e.clientWidth>0&&e.scrollWidth>e.clientWidth+2).map(e=>e.innerText);
      const stale=document.documentElement.lang==='he' ? body.match(/\b(Warning|Quiet|Missing|Accuracy|Changes|Decline|Industry|Both|None|Calls|Third quarter|No call|No result)\b/g) : body.match(/[\u0590-\u05ff]+/g)?.filter(x=>x!=='עברית');
      return {flags,duplicateIds:duplicateIds.length,escaped,clipped,stale};
    });
    if(problems.flags||problems.duplicateIds||problems.escaped||problems.clipped.length||problems.stale?.length)failed.push([tag,section,problems]);
    if(scan&&process.env.AXE==='1'&&(tag==='en-1440'||tag==='he-390')){
      const result=await p.evaluate(async()=> (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(v=>[v.id,v.nodes.slice(0,2).map(x=>x.target)]));
      if(result.length) failed.push([tag,section,result]);
      scans++;
    }
    if(process.env.CAPTURE && ['overview','severe','warning','cases','quality','investment'].includes(section)){
      await p.screenshot({path:path.join(__dirname,'screens',tag+'-'+section+'.png')});
    }
    tests++;
  };
  const heading=key=>data.findings.filter(f=>f.section===key).map(f=>f[lang]);
  const findings=async key=>{
    const text=await p.locator('main').innerText();
    for(const block of heading(key))assert(text.includes(block.title)&&text.includes(block.body),[tag,key,block.title].join(' '));
  };
  await p.goto(pathToFileURL(target).href+'?lang='+lang+'#overview');
  await p.locator('.hero').waitFor();
  await p.evaluate(()=>document.fonts.ready);
  if(process.env.AXE==='1')await p.evaluate(axs);
  assert.equal(await p.locator('html').getAttribute('dir'),isHe?'rtl':'ltr');
  assert.equal(await p.evaluate(()=>innerWidth),width);
  await p.keyboard.press('Tab');
  assert.equal(await p.evaluate(()=>document.activeElement.id),'skip');
  await p.keyboard.press('Enter');
  assert.equal(await p.evaluate(()=>document.activeElement.id),'main');
  await audit('overview',true);
  await findings('overview');
  const bars=await p.locator('.series .track i').evaluateAll(xs=>xs.map(el=>parseFloat(el.style.width)));
  const expect=[312/403,294/403,48/53,47/53,295/665,295/665,143/176,132/176,12/16,11/16,149/316,155/316];
  assert.equal(bars.length,expect.length);
  expect.forEach((v,i)=>assert(Math.abs(v*100-bars[i])<1e-4,[i,v,bars[i]].join(' ')));
  for(const sample of ['US','BR']){
    if(sample==='BR')await go('overview');
    await p.locator('[data-filter=severe_lost][data-sample='+sample+']').click();
    await p.locator('#records').waitFor();
    const record=p.locator('.record');
    assert.equal(await record.count(),1);
    const known=all.find(r=>r.sample===sample&&r.base==='1'&&r.safe==='0'&&r.severe==='1');
    assert((await record.locator('summary').first().innerText()).includes(known.name));
    await record.locator('summary').first().focus();
    await p.keyboard.press('Space');
    await p.locator('.record[open]').waitFor();
    await record.locator('details').evaluateAll(els=>els.forEach(s=>s.open=true));
    const links=await record.locator('a').evaluateAll(ls=>ls.map(l=>l.getAttribute('href')));
    for(const col of ['q1_url','q2_url','q3_url','annual_url','next1_url','next2_url','next3_url','outcome'])if(known[col])assert(links.includes(known[col]),col);
    const txt=await record.innerText();
    assert(txt.includes(known.decision.split('-').reverse().join('/')));
    for(const key of ['lead','first_days'])assert(txt.includes(known[key]));
    await audit('severe');
    await p.locator('#lang').click();
    assert.equal(await p.locator('html').getAttribute('lang'),isHe?'en':'he');
    assert.equal(await p.locator('.record[open]').count(),1);
    assert.equal(await p.locator('#sample').inputValue(),sample);
    await p.locator('#lang').click();
  }
  await go('overview');
  await p.locator('[data-action=compare-industry][data-sample=BR]').click();
  await p.locator('#method').waitFor();
  assert.equal(await p.locator('#ref').inputValue(),'logit');
  assert.equal(await p.locator('#method').inputValue(),'industry');
  assert.equal(await p.locator('#sample').inputValue(),'BR');
  assert((await p.locator('.figtitle').first().locator('..').innerText()).includes('376'));
  await p.locator('#results details').evaluateAll(els=>els.forEach(s=>s.open=true));
  const notes=await p.locator('#results details .note').allTextContents();
  assert.equal(notes.filter(z=>z.includes('278')&&z.includes(isHe?'שילוב ההתרעות הקבוע':'fixed warning combination')).length,3);
  await audit('warning',true);
  await findings('warning');
  for(const panel of ['every','legacy','broad']){
    await pick('panel',panel);
    const nums=await p.locator('#common tbody tr').evaluateAll(xs=>xs.map(x=>x.cells[1].innerText));
    assert(nums.length>=5&&new Set(nums).size===1);
  }
  await p.locator('[data-filter=paired]').click();
  await p.locator('#records').waitFor();
  assert.equal(await p.locator('#filter').inputValue(),'paired');
  assert((await p.locator('#count').innerText()).includes('376/1,185'));
  await p.locator('[data-action=next]').click();
  assert((await p.locator('#count').innerText()).includes('11–20'));
  await go('decisions');
  await audit('decisions',true);
  for(const s of ['BR','US']){
    await pick('sample',s);
    await pick('ref','base');
    await pick('method','safe');
    const r=calls(s,'safe','base');
    const nChanged=+r.gained + +r.lost + +r.removed + +r.added + +r.unknown_switches;
    for(const [f,total] of [['paired',+r.n],['changed',nChanged],['removed',+r.removed],['severe_lost',1],['lost',+r.lost],['gained',0],['missing',all.filter(x=>x.sample===s&&!x.actual).length]]){
      await pick('filter',f);
      const text=await p.locator('#records [role=status]').innerText();
      assert(text.includes(total+'/'),[s,f,text,total].join(' '));
    }
    await p.locator('[data-action=clear]').click();
    assert.equal(await p.locator('#filter').inputValue(),'all');
    await p.locator('#query').fill('<invalid & "filter">');
    assert.equal(await p.locator('.record').count(),0);
    await audit('empty');
    await p.locator('[data-action=clear]').click();
  }
  await p.locator('#query').fill('INTERNATIONAL PAPER');
  await pick('year','2020');
  await pick('filter','missing');
  const ex=p.locator('.record');
  assert.equal(await ex.count(),1);
  await ex.locator('summary').first().click();
  await ex.locator('details').evaluateAll(xs=>xs.forEach(e=>e.open=true));
  assert((await ex.innerText()).includes('19,363,000,000'));
  await go('quality');
  await audit('quality',true);
  await findings('quality');
  for(const key of ['op_failure','fcf_failure']){
    await pick('target',key);
    const row=tbl('quality').find(r=>r.sample==='US'&&r.method==='persistent'&&r.ref==='last'&&r.target===key);
    const actual=await p.locator('tbody tr').first().evaluate(r=>Array.from(r.cells).slice(1,4).map(c=>c.textContent));
    assert.deepEqual(actual,[row.n,row.correct,row.ref_correct]);
  }
  await pick('sample','BR');
  assert.equal(await p.locator('#target').inputValue(),'op_failure');
  assert((await p.locator('tbody tr').first().innerText()).includes('77.37%'));
  await go('growth');
  await findings('growth');
  for(const country of ['US','BR']){
    await pick('sample',country);
    for(const unit of ['sales','margin','profit','net','netmargin']){
      await pick('metric',unit);
      const ref=growth.filter(x=>x.sample===country&&x.metric===unit);
      const info=await p.locator('tbody tr').evaluateAll(rs=>rs.map(r=>Array.from(r.cells).map(c=>c.textContent)));
      assert.equal(info.length,5);
      for(let i=0;i<5;i++){
        assert.equal(+info[i][1],+ref[i].n);
        assert(Math.abs(+info[i][2]- +ref[i].mae)<.0051);
      }
    }
  }
  await audit('growth',true);
  await go('cases');
  await findings('cases');
  for(const [group,cards] of Object.entries(data.cards)){
    await pick('group',group);
    assert.equal(await p.locator('.story').count(),cards.length);
    if(group==='finance')await audit('cases',true);
    for(let i=0;i<cards.length;i++){
      await pick('caseFilter',String(i));
      const card=cards[i];
      const art=p.locator('.story');
      assert.equal(await art.count(),1);
      const text=await art.textContent();
      assert(text.includes(card.name));
      for(const field of ['title','clue','outcome','decision'])assert(text.includes(card[lang][field]));
      const urlData=await art.locator('a').evaluateAll(els=>els.map(e=>[e.getAttribute('href'),e.textContent,e.target]));
      assert.deepEqual(urlData,card.sources.map(s=>[s.url,s[lang],'_blank']));
      await audit('case-'+card.name);
    }
  }
  assert.equal(await p.locator('#caseFilter').inputValue(),'4');
  await go('quality');
  await p.locator('[data-action=investors]').click();
  await p.locator('#group').waitFor();
  assert.equal(await p.locator('#group').inputValue(),'investors');
  assert.equal(await p.locator('.story').count(),7);
  await go('investment');
  await findings('investment');
  const input=p.locator('#assumption');
  for(const [country,cost,text] of [['US','0','−18.00'],['US','1','0.00'],['US','2.5','+27.00'],['BR','2.2','0.00'],['BR','3','+4.00']]){
    await pick('sample',country);await input.fill(cost);
    assert((await p.locator('#cost [role=status]').innerText()).includes(text));
  }
  for(const invalid of ['-1','1e308']){
    await input.fill(invalid);
    assert(!(await p.locator('#cost [role=status]').innerText()).match(/[\d]/));
  }
  await p.locator('[data-action=reset-cost]').click();
  assert.equal(await input.inputValue(),'');
  assert.equal(await p.locator('tbody tr').count(),41);
  const wealth=await p.locator('main .stats dd').allTextContents();
  assert.deepEqual(wealth.slice(-3),['41/41','−7.44%','26/41']);
  const cash=await p.locator('tbody tr').evaluateAll(xs=>xs.map(r=>[...r.cells].map(c=>c.textContent)));
  const percent=x=>(x<0?'−':'')+Math.abs(Number(x)).toFixed(2)+'%';
  for(const [i,r] of tbl('returns').entries()){
    assert(cash[i][0].includes(r.name));
    for(const [j,k] of [[1,'entry'],[2,'exit']]) assert.equal(cash[i][j],r[k].split('-').reverse().join('/'));
    for(const [j,k] of [[3,'gross'],[4,'net']])assert.equal(cash[i][j],percent(r[k]));
    if(r.ticker==='LTHM')assert.equal(cash[i][5],isHe?'שחזור מחיר למניה המקורית':'Original share basis restored');
  }
  await audit('investment',true);
  await go('methods');
  await findings('methods');await findings('next');
  await p.locator('main details').evaluateAll(xs=>xs.forEach(t=>t.open=true));
  await audit('methods',true);
  const content=await p.locator('main').innerText();
  for(const k of ['30','75%','95%','5,000'])assert(content.includes(k));
  const links=await p.locator('main a[href^="../"]').evaluateAll(ns=>ns.map(n=>n.getAttribute('href')));
  for(const f of links)if(!fs.existsSync(path.resolve(root,'report',f))&&process.env.FINAL==='1')failed.push([tag,'missing',f]);
  assert.equal(await p.locator('nav a').count(),sections.length);
  console.log(tag,{visits,tests,scans});
  await p.close();
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/google-chrome',args:['--no-sandbox']});
  try{
    console.log(browser.version(),crypto.createHash('sha256').update(html).digest('hex'));
    const widths=process.env.QUICK ? [1440] : [1440,390,320];
    for(const width of widths)for(const lang of ['en','he'])await language(browser,width,lang);
    assert.deepEqual(failed,[]);
  }finally{await browser.close();}
})().catch(e=>{console.error(e);console.error(JSON.stringify(failed).slice(0,2600));process.exitCode=1;});
