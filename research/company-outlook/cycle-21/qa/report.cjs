/* End-to-end interaction tests against the delivered local HTML only. */
'use strict'
const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
const fs=require('node:fs')
const path=require('node:path')
const {pathToFileURL}=require('node:url')
const root=path.resolve(__dirname,'../report/index.html')
const base=pathToFileURL(root).href
const output=path.resolve(__dirname,'.work/ui')
fs.mkdirSync(output,{recursive:true})
const axeFile=require.resolve('axe-core/axe.min.js')
const screen=async (p,name)=>p.screenshot({path:path.join(output,name+'.png')})
const text=async (p,sel='main')=>p.locator(sel).innerText()
const compact=x=>x.replace(/\s/g,'')
const errlog=[], axeProblems=[], runs=[]
const skipAxe=process.env.QA_FAST==='1'
function expectNumbers(body,nums) {
 const s=compact(body)
 for(const n of nums) assert.ok(s.includes(n),n+' absent from '+s.slice(0,210))
}
async function select(p,name,value){
 const ret=await p.locator('#'+name).selectOption(value)
 assert.deepEqual(ret,[value])
 assert.equal(await p.locator('#'+name).inputValue(),value)
}
async function openSection(p,key){
 const a=p.locator('nav a[href="#'+key+'"]')
 await a.click()
 await p.waitForFunction(k=>document.querySelector('nav a[aria-current]')?.getAttribute('href')==='#'+k,key)
 assert.equal(await p.locator('main h1').count(),1)
}
async function qaScan(p,scope,scan=false,dialog=false){
 const failures=await p.evaluate(({dialog})=>{
  const list=[]
  const doc=document.documentElement
  const body=document.querySelector(dialog?'dialog':'main')
  const err=(why)=>list.push(why)
  if(doc.scrollWidth>doc.clientWidth+1)err(['page overflow',doc.scrollWidth,doc.clientWidth])
  if(dialog&&body.scrollWidth>body.clientWidth+1)err(['modal overflow',body.scrollWidth,body.clientWidth])
  const ids=Array.from(document.querySelectorAll('[id]')).filter(x=>x.id).map(x=>x.id)
  if(ids.length!==new Set(ids).size)err(['duplicate ID',ids.filter((id,i)=>ids.indexOf(id)!==i)])
  for(const a of body.querySelectorAll('a[href]')){
   if(a.href.startsWith('https:') && (a.target!=='_blank'||!a.rel.includes('noopener')||!a.rel.includes('noreferrer')))err(['external link',a.outerHTML.slice(0,180)])
   if(!a.href.startsWith('https:')&&!a.href.startsWith('file:'))err(['non-HTTPS',a.href])
   if(!a.textContent.trim())err(['empty anchor',a.href])
  }
  for(const el of body.querySelectorAll('button,input,select')){
   if(el instanceof HTMLButtonElement&&!el.textContent.trim()&&!el.getAttribute('aria-label'))err(['empty control',el.outerHTML.slice(0,80)])
   if(!(el instanceof HTMLButtonElement)&&!el.labels?.length&&!el.getAttribute('aria-label'))err(['missing label',el.id])
  }
  for(const t of body.querySelectorAll('table')){
   if(!t.closest('[aria-label]')&&!t.querySelector('caption'))err(['unnamed table',t.outerHTML.slice(0,80)])
   for(const r of t.rows)if(r.cells.length!==t.rows[0].cells.length)err(['cell count',r.cells.length,t.rows[0].cells.length])
  }
  const plain=body.textContent
  if(/(?:undefined|\bnull\b|NaN|Infinity|\[object Object\]|\b\d{4}-\d\d-\d\d\b)/.test(plain))err(['raw label',plain.match(/.{0,42}(?:undefined|\bnull\b|NaN|Infinity|\[object Object\]|\b\d{4}-\d\d-\d\d\b).{0,50}/)?.[0]])
  return list
 },{dialog})
 assert.deepEqual(failures,[],scope+' '+JSON.stringify(failures.slice(0,4)))
 if(scan&&!skipAxe){
  const violations=await p.evaluate(async ()=>(await window.axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(x=>[x.id,x.nodes.length,x.nodes.slice(0,2).map(y=>y.target.join(' ')),x.nodes[0]?.failureSummary]))
  if(violations.length){
   console.log('Accessibility findings',scope,JSON.stringify(violations).slice(0,1080))
   axeProblems.push([scope,violations])
  }
 }
 runs.push(scope)
}
async function allCases(p,lang){
 const count=await p.locator('[data-card]').count()
 assert.equal(count,28)
 for(let i=0;i<count;i++){
  await p.locator('[data-card="'+i+'"]').click()
  const facts=await p.evaluate(i=>{
   const article=document.querySelector('.reader article')
   const c=data.cases[i]
   const active=document.querySelector('button[data-card][aria-pressed=true]')
   const language=document.documentElement.lang
   return {active:active?.dataset.card,paragraphs:c[language].split('\n').filter(Boolean).every(n=>article.textContent.includes(n)),
           links:c.sources.every(s=>Array.from(article.querySelectorAll('a')).some(a=>a.getAttribute('href')===s.url&&a.textContent.trim()===s[language].trim()))}
  },i)
  assert.deepEqual(facts,{active:String(i),paragraphs:true,links:true},lang+' case '+i+' '+JSON.stringify(facts))
  if(i===1)await screen(p,'cash-'+lang)
 }
 for(const [set,n] of [['us',11],['owners',9],['global',8],['all',28]]){
  await select(p,'kind',set)
  assert.equal(await p.locator('[data-card]').count(),n)
  assert.equal(await p.locator('[data-card][aria-pressed=true]').count(),1)
 }
}
async function fullPanel(p,lang){
 const seen=new Set()
 const pages=async()=>{
  const keys=await p.locator('#results [data-file]').evaluateAll(nodes=>nodes.map(n=>n.dataset.file))
  for(const k of keys){assert(!seen.has(k),'Duplicate file '+k);seen.add(k)}
  return keys.length
 }
 for(let j=0;j<16;j++){
  assert.equal(await pages(),j===15?17:20)
  if(j<15)await p.locator('[data-turn="1"]').first().click()
 }
 assert.equal(seen.size,317)
 const expected=await p.evaluate(()=>db.map((r,i)=>(r.sample==='US'&&['fp','miss_severe'].includes(r.status))?String(i):null).filter(Boolean))
 assert.deepEqual([...seen],expected)
 await p.locator('[data-turn="-1"]').first().click()
 expectNumbers(await text(p,'#results'),['15/16'])
 const totals={all:1073,fp:357,miss_severe:6,serious:61,down:224,up:103,harm:6,drop:40,new:52,absent:173,opp:217,errors:317}
 for(const [k,n] of Object.entries(totals)){
  if(!n)continue
  await select(p,'filter',k)
  const displayed=await text(p,'#results [role="status"] bdi:first-child')
  assert.equal(Number(displayed.replace(',','')),n,lang+' '+k+' '+displayed)
 }
 await select(p,'filter','fp')
 await select(p,'place','US')
 expectNumbers(await text(p,'#results [role="status"]'),['312'])
 await select(p,'filter','miss_severe')
 assert.equal(await p.locator('#results [data-file]').count(),5)
 await select(p,'year','2023')
 assert.equal(await p.locator('#results [data-file]').count(),2)
 await p.locator('#reset').click()
 expectNumbers(await text(p,'#results [role="status"]'),['1073'])
 const q=p.locator('#q')
 await q.fill('<b>unknown</b>')
 assert.equal(await p.locator('#results [data-file]').count(),0)
 assert.equal(await p.locator('#results b').count(),0)
 await q.fill('67.010.660/0001-24')
 assert.equal(await p.locator('#results [data-file]').count(),1)
 const open=p.locator('#results [data-file]').first()
 await open.focus()
 await p.keyboard.press('Enter')
 await p.locator('dialog[open]').waitFor()
 const account=p.locator('dialog details').filter({hasText:'170,352'}).first()
 await account.locator('summary').first().click()
 const dialog=await text(p,'dialog')
 expectNumbers(dialog,['12/12/2022','67.010.660/0001-24','170,352','400,798','-113,363','-35.703'])
 assert.equal(await p.locator('dialog [data-story]').count(),3)
 await qaScan(p,'RNI '+lang,true,true)
 await screen(p,'RNI-'+lang)
 await p.keyboard.press('Escape')
 assert.equal(await p.locator('dialog[open]').count(),0)
 assert(await open.evaluate(el=>document.activeElement===el))
 await q.fill('RIVA INCORPORADORA')
 assert.equal(await p.locator('#results [data-file]').count(),1)
 await open.click()
 const missing=await text(p,'dialog')
 assert(missing.includes('—'))
 assert(!missing.includes('NaN'))
 await p.locator('#close').click()
 await q.fill('0001865187')
 await select(p,'year','2024')
 await open.click()
 const removed=await p.locator('dialog').textContent()
 assert(removed.includes(lang==='en'?'Merger':'מיזוג'))
 assert(!removed.includes('320.7'))
 await p.locator('#close').click()
}
async function eachOption(p,key,fn){
 const opts=await p.locator('#'+key+' option').evaluateAll(o=>o.map(v=>v.value))
 assert(opts.length>1)
 for(const opt of opts){
  await select(p,key,opt)
  await fn(opt)
 }
}
async function interactions(p,lang,section,wide){
 if(section==='home'){
  expectNumbers(await text(p),['44.4%','295/665','48/53','312','75%'])
  await select(p,'market','BR')
  expectNumbers(await text(p),['46.3%','44/95','5/6','45'])
  await p.locator('#language').click()
  assert.equal(await p.locator('html').getAttribute('lang'),lang==='en'?'he':'en')
  assert.equal(await p.locator('#market').inputValue(),'BR')
  expectNumbers(await text(p),['46.3%','44/95'])
  await p.locator('#language').click()
  await screen(p,'BR-'+lang)
  await select(p,'market','US')
 }else if(section==='compare'){
  const evidence=p.locator('main details').filter({hasText:lang==='en'?'What industry growth concealed':'מה הסתירה הצמיחה בענף'})
  await evidence.locator('summary').click()
  expectNumbers(await evidence.innerText(),['25/11/2008','24/11/2021','5.64%','10/12/2024','13/01/2026','17.69'])
  assert.equal(await evidence.locator('a').count(),4)
  for(const [ix,id] of ['0000908255','0001290900','0000060714'].entries()){
   await evidence.locator('button[data-file]').nth(ix).click()
   assert((await text(p,'dialog')).includes(id))
   await p.locator('#close').click()
  }
  await qaScan(p,lang+' industry evidence',true)
  await evidence.locator('summary').click()
  for(const market of ['BR','US']){
   await select(p,'market',market)
   await eachOption(p,'ref',async ref=>{
    const results=await p.evaluate(({market,ref})=>{
     const labels=Object.fromEntries(Array.from(document.querySelectorAll('#ref option')).map(n=>[n.textContent,n.value]))
     const rows=Array.from(document.querySelectorAll('main table:first-of-type')[0].tBodies[0].rows)
     const expected=data.pairs.filter(r=>r.sample===market&&r.ref===ref)
     const errors=[]
     for(const row of rows){
      const values=Array.from(row.cells).map(c=>c.innerText.trim())
      const item=expected.find(x=>x.method===labels[values[0]])
      if(!item||item.n!==values[1]||values[2].replace(/\s/g,'')!==item.correct+'/'+item.ref_correct||values[4].replace(/\s/g,'')!==item.fp+'/'+item.ref_fp){
       errors.push(values.slice(0,5))
      }
     }
     return [expected.length,rows.length,errors.slice(0,2)]
    },{market,ref})
    assert.deepEqual(results,[market==='BR'?29:41,market==='BR'?29:41,[]],market+' '+ref+' '+JSON.stringify(results))
   })
   await eachOption(p,'axis',async v=>{
    assert(await p.locator('table').last().locator('tbody tr').count()>0,v+' missing')
   })
   await eachOption(p,'subset',()=>Promise.resolve())
  }
 }else if(section==='timing'){
  expectNumbers(await text(p),['76','147','180','143','37'])
  await select(p,'shift','next_december')
  await select(p,'market','BR')
  assert.equal(await p.locator('#shift option').count(),1)
  await select(p,'market','US')
 }else if(section==='quality'){
  expectNumbers(await text(p),['392/506','319/435','73.6%','287','332'])
  await eachOption(p,'qref',async()=>{
   assert(await p.locator('table tbody tr').count()>0)
  })
 }else if(section==='growth'){
  for(const market of ['BR','US']){
   await select(p,'market',market)
   await eachOption(p,'metric',async metric=>{
    assert.equal(await p.locator('main table tbody tr').count(),6)
    if(['sales','margin'].includes(metric)){
     await select(p,'panel','peer')
     assert.equal(await p.locator('main table tbody tr').count(),7)
     await select(p,'panel','financial')
    }else assert.equal(await p.locator('#panel option').count(),1)
   })
  }
 }else if(section==='files')await fullPanel(p,lang)
 else if(section==='cases')await allCases(p,lang)
 else if(section==='money'){
  expectNumbers(await text(p),['576/749','147/263','42/53','70.54','24.33'])
  await eachOption(p,'mode',async mode=>{
   await eachOption(p,'omit',async omit=>{
    const total=await p.evaluate(({mode,omit})=>{
     const a=data.payoffs.filter(r=>r.mode===mode&&r.omit===omit)
     const t=Array.from(document.querySelectorAll('main table tbody tr'))
     return [a.length,t.length]
    },{mode,omit})
    assert.deepEqual(total,[17,17])
   })
  })
 }else if(section==='validation'){
  expectNumbers(await text(p),['30','75%'])
 }
}
async function test(browser,lang,width){
 const wide=width===1440
 const p=await browser.newPage({viewport:{width,height:wide?1000:812},deviceScaleFactor:1,locale:lang==='he'?'he-IL':'en-US',reducedMotion:'reduce'})
 p.setDefaultTimeout(3500)
 p.on('pageerror',e=>errlog.push(e.message))
 p.on('console',m=>{if(m.type()==='error')errlog.push(m.text())})
 p.on('request',r=>{if(!r.url().startsWith('file:'))errlog.push('remote '+r.url().slice(0,130))})
 await p.route(/^https?:/,route=>route.abort())
 await p.goto(base+'?lang='+lang)
 if(wide&&!skipAxe)await p.addScriptTag({path:axeFile})
 assert.equal(await p.locator('html').getAttribute('lang'),lang)
 assert.equal(await p.locator('html').getAttribute('dir'),lang==='en'?'ltr':'rtl')
 await p.keyboard.press('Tab')
 assert.equal(await p.evaluate(()=>document.activeElement.id),'skip')
 await p.keyboard.press('Enter')
 assert.equal(await p.evaluate(()=>document.activeElement.id),'main')
 for(const section of ['home','compare','timing','quality','growth','files','cases','money','validation']){
  const name=lang+'-'+width+'-'+section
  try{
   await openSection(p,section)
   await qaScan(p,name,wide)
   if(['home','files','compare','cases'].includes(section))await screen(p,name)
   if(wide)await interactions(p,lang,section,wide)
   else if(section==='files'){
    await p.locator('#results [data-file]').first().click()
    await qaScan(p,name+'-modal',false,true)
    await screen(p,name+'-modal')
    await p.locator('#close').click()
   }else if(section==='cases'){
    await p.locator('button[data-card="1"]').click()
    await qaScan(p,name+'-second')
   }
  }catch(e){
   console.error('FAIL',name,String(e).slice(0,465),e.stack.split('\n').find(x=>x.includes('report.cjs')))
   await screen(p,name+'-failed')
   errlog.push(name+' '+String(e).slice(0,350))
   if(await p.locator('dialog[open]').count())await p.keyboard.press('Escape')
  }
 }
 console.log('Checked',lang,width)
 await p.close()
}
;(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME||'/usr/bin/google-chrome',args:['--disable-background-networking','--disable-extensions','--no-first-run']})
 try{
  console.log('Browser',browser.version(),'file',require('node:crypto').createHash('sha256').update(fs.readFileSync(root)).digest('hex'))
  for(const lang of ['en','he']){
   for(const width of (skipAxe?[1440]:[1440,390,320]))await test(browser,lang,width)
  }
  console.log('Scanned views',runs.length,'accessibility violations',axeProblems.length,'functional or browser errors',errlog.length)
  if(errlog.length)console.log(JSON.stringify(errlog.slice(0,12)).slice(0,2190))
  assert.equal(errlog.length+axeProblems.length,0)
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
