// Run against the local report only. Requires playwright-core and Google Chrome.
const {chromium}=require('playwright-core')
const fs=require('node:fs')
const path=require('node:path')
const {pathToFileURL}=require('node:url')
const {execFileSync}=require('node:child_process')
const digest=require('node:crypto')
const assert=require('node:assert/strict')
const file=process.argv[2] || path.resolve(__dirname,'../report/index.html')
const url=pathToFileURL(file).href
const fingerprint=()=>digest.createHash('sha256').update(fs.readFileSync(file)).digest('hex')
const first=fingerprint()
const input=JSON.parse(execFileSync('python3',['-B','-c',`
from audit import read,here
import json
print(json.dumps({k:read(k) for k in ('metrics','common','other_common','growth')}|{'defs':json.loads((here/'factors.json').read_text())}))
`],{cwd:__dirname,maxBuffer:5*1024*1024}))
const issues=[]
let checks=0, states=0
function check(x,y,label){
  checks++
  if(x!==y && issues.length<20)issues.push([label,x,y])
}
const clean=x=>x.replace(/[\u200e\u200f]/g,'').replace(/\s+/g,' ').trim()
const fraction=(n,d)=>n+' / '+d
function percent(x){
  if(x==='')return '—'
  x=+x
  return (x<75 && x.toFixed(1)==='75.0' ? '<75%' : x.toFixed(1)+'%')
}
function nums(r){
  return [fraction(+r.tp+(+r.tn),r.n),...['accuracy','balanced','precision','recall'].map(k=>percent(r[k])),fraction(r.fn,+r.fn+(+r.tp)),fraction(r.fp,+r.fp+(+r.tn)),r.severe]
}
function tableCheck(row,expected,label){
  const vals=nums(expected)
  if(!row){issues.push([label,'row missing']);return}
  for(let j=1;j<Math.min(row.length,vals.length+1);j++) check(clean(row[j]),vals[j-1],label+' #'+j)
}
const navigate=async (p,key)=>{
  await p.locator('nav a[href="#'+key+'"]').click()
  await p.locator('main[data-view="'+key+'"]').waitFor()
  await p.locator('nav a[aria-current="page"][href="#'+key+'"]').waitFor()
}
const horizon=async (p,h)=>{
  await p.locator('[data-horizon="'+h+'"]').click()
  check(await p.locator('[data-horizon][aria-pressed="true"]').getAttribute('data-horizon'),h,'horizon')
}
async function audit(p,he,key){
  states++
  const result=await p.evaluate(he=>{
    const bad=[]
    const doc=document.documentElement
    if(doc.lang!==(he?'he':'en')||doc.dir!==(he?'rtl':'ltr'))bad.push('language')
    if(doc.scrollWidth>innerWidth+1)bad.push('body width '+doc.scrollWidth+'>'+innerWidth)
    if(document.fonts.status!=='loaded')bad.push('fonts')
    if(!document.querySelector('main h1')||document.querySelectorAll('main h1').length!==1)bad.push('heading')
    const ids=[...document.querySelectorAll('[id]')].map(el=>el.id)
    if(new Set(ids).size!==ids.length)bad.push('duplicate ids')
    const words=document.querySelector('main').innerText
    const invalid=words.match(/\b(?:undefined|null|NaN|Infinity)\b|\b20\d\d-\d\d-\d\d\b/i)
    if(invalid)bad.push(invalid[0])
    if(!he&&/[א-ת]/.test(words))bad.push('Hebrew in English')
    if(he&&/\b(?:No warning|Unavailable|False alarm|Ungraded|Next quarter|Missed decline|All outcomes|No qualifying decline|unknown|correct warnings)\b/i.test(words))bad.push('English in Hebrew')
    for(const a of document.querySelectorAll('a[href]:not([href^="#"])'))
      if(!a.href.startsWith('https://')||a.target!=='_blank')bad.push(a.href)
    for(const e of document.querySelectorAll('button,select,input,summary,h1,h2,h3,td,th,figcaption,nav a,.badge')){
      const rect=e.getBoundingClientRect()
      if(rect.width<2)continue
      if(e.tagName!=='INPUT'&&e.scrollWidth>e.clientWidth+3&&e.clientWidth>0&&getComputedStyle(e).overflowX==='hidden')bad.push('clipped '+e.innerText.slice(0,50))
      if((rect.left< -1||rect.right>innerWidth+1)&&!e.closest('.scroll'))bad.push('off screen '+e.tagName+' '+e.innerText.slice(0,24))
      if(['INPUT','SELECT'].includes(e.tagName)&&!e.labels?.length&&!e.getAttribute('aria-label'))bad.push('label')
    }
    return [...new Set(bad)].slice(0,5)
  },he)
  if(result.length)issues.push([key,...result])
}
async function inspect(p,w,he,full){
  const prefix=w+'/'+(he?'he':'en')+'/'
  const id=key=>p.locator('#'+key)
  const select=async (k,v)=>{await id(k).selectOption(v); check(await id(k).inputValue(),v,prefix+k)}
  const expand=async k=>{await id(k).locator('summary').first().click();check(await id(k).getAttribute('open')!==null,true,k)}
  await p.setViewportSize({width:w,height:w<400?820:940})
  await p.goto(url+(he?'?lang=he':''))
  await p.evaluate(()=>document.fonts.ready)
  await p.keyboard.press('Tab')
  check(await p.evaluate(()=>document.activeElement.id),'skip',prefix+'skip focus')
  await p.keyboard.press('Enter')
  check(await p.evaluate(()=>document.activeElement.id),'main',prefix+'skip action')
  await p.keyboard.press('Shift+Tab')
  await id('language').focus()
  await p.keyboard.press('Enter')
  await audit(p,!he,prefix+'toggle')
  await p.keyboard.press('Enter')
  await audit(p,he,prefix+'return')
  for(const page of ['results','factors','companies','outlooks','studies','validation']){
    await navigate(p,page)
    await audit(p,he,prefix+page)
    if(page==='results'||page==='factors'){
      for(const h of full?['q1','current','long','future']:['future']){
        await horizon(p,h)
        const kind=page==='results'?'control':'factor'
        const rows=await p.locator('details[id^="method-"]').evaluateAll(ds=>Object.fromEntries(ds.map(d=>[d.id.slice(7),[...d.querySelectorAll('table tbody tr:first-child td, table tbody tr:first-child th')].map(x=>x.textContent)])))
        const expected=input.metrics.filter(r=>r.horizon===h&&((input.defs.find(d=>d.id===r.method).group==='factor')===(kind==='factor')))
        check(Object.keys(rows).length,expected.length,'method count')
        for(const m of expected){
          if(!+m.n)continue
          tableCheck(rows[m.method],m,prefix+h+'/'+m.method)
        }
        if(page==='results'){
          const common=await p.locator('main table').first().evaluate(t=>[...t.rows].slice(1).map(r=>[...r.cells].map(c=>c.textContent)))
          for(const m of input.common.filter(r=>r.horizon===h)){
            const label=input.defs.find(d=>d.id===m.method).name[+he]
            tableCheck(common.find(r=>r[0]===label),m,prefix+h+'/common/'+m.method)
          }
        }
        await audit(p,he,prefix+page+h)
      }
      const method=page==='results'?'early':'inventory'
      await expand('method-'+method)
      await audit(p,he,prefix+'expanded '+method)
      const control=page==='results'?'measure':'sort'
      const values=await id(control).locator('option').evaluateAll(o=>o.map(q=>q.value))
      for(const v of values)await select(control,v)
      await audit(p,he,prefix+control)
      if(page==='factors'){
        await select('method','inventory')
        const link=id('method-inventory').locator('a[data-result="fp"]')
        await link.click()
        await p.locator('main[data-view="companies"]').waitFor()
        check(await id('method').inputValue(),'inventory','drilldown')
        check(await id('result').inputValue(),'fp','drilldown state')
        await id('reset').click()
      }
    } else if(page==='companies'){
      await id('next').click()
      check((await id('count').innerText()).includes('11–20'),true,'pagination')
      await id('prev').click()
      const options=full?input.metrics.filter(m=>m.horizon==='future'):input.metrics.filter(m=>m.horizon==='future'&&m.method==='early')
      for(const m of options){
        await select('method',m.method)
        const n=(await id('count').innerText()).match(/\d+/g).at(-1)
        check(n,m.n,'filtered count '+m.method)
      }
      await select('method','early')
      const row=input.metrics.find(m=>m.horizon==='future'&&m.method==='early')
      for(const v of ['fn','tp','fp','tn','severe','won','lost','ungraded','graded']){
        await select('result',v)
        const tally=(await id('count').innerText()).match(/\d+/g)
        check(tally[2],v==='ungraded'?String(+row.attempts-row.n):v==='graded'?row.n:row[v],'result '+v)
      }
      await select('result','severe')
      await id('query').fill('Intellinetics')
      await select('year','2023')
      await expand('company-future-2023-0001081745')
      const record=id('company-future-2023-0001081745')
      check((await record.innerText()).includes('7.5213'),true,'US case result')
      check(await record.locator('a[href^="https://www.sec.gov/"]').count(),5,'US originals')
      await audit(p,he,prefix+'case')
      await id('language').click()
      check(await id('query').inputValue(),'Intellinetics','query survives translation')
      check(await record.getAttribute('open')!==null,true,'case open')
      await id('language').click()
      await id('query').fill('"<script> & an impossible CIK')
      check(await p.locator('#records details').count(),0,'no match')
      check(await p.locator('#records [role=status]').count(),1,'status empty')
      await id('reset').click()
      for(const [sample,expected,cik,y,example] of [
        ['backlog',25,'0001136294','2022','352.723'],
        ['guided_cases',9,'0001463101','2023','300–350'],
        ['transfer_cases',12,'0001124796','2020','59–65']
      ]){
        await select('sample',sample)
        check((await id('count').innerText()).match(/\d+/g)[2],String(expected),sample+' count')
        await id('query').fill(cik)
        await select('year',y)
        const key='company-future-'+y+'-'+cik
        await expand(key)
        check((await id(key).innerText()).includes(example),true,sample+' financial detail')
        await audit(p,he,prefix+sample)
        await id('reset').click()
      }
      await select('sample','transfer_cases')
      await horizon(p,'q1')
      check(await id('sample').inputValue(),'all','sample reset on horizon change')
      await horizon(p,'future')
      await select('sample','common')
      check((await id('count').innerText()).match(/\d+/g)[2],input.common.find(m=>m.horizon==='future').n,'common companies')
      await id('reset').click()
      await select('result','ungraded')
      await p.locator('#records summary').first().click()
      await audit(p,he,prefix+'unknown')
      await id('reset').click()
    } else if(page==='outlooks'){
      for(const mode of ['quality','secondary','growth']){
        for(const h of mode==='growth'&&full?['q1','current','long','future']:['future']){
          await horizon(p,h)
          for(const v of await id(mode).locator('option').evaluateAll(os=>os.map(o=>o.value))){
            await select(mode,v)
            const rows=await id(mode).locator('xpath=ancestor::section[1]').locator('table').first().evaluate(t=>[...t.rows].slice(1).map(r=>[...r.cells].map(c=>c.textContent)))
            const matches=input[mode==='growth'?'growth':'other_common'].filter(m=>m.target===v&&(mode!=='growth'||m.horizon===h))
            check(rows.length,matches.length,mode+' rows')
            matches.forEach((m,i)=>tableCheck(rows[i],m,prefix+mode+'/'+v+'/'+m.method))
          }
        }
      }
      await audit(p,he,prefix+'growth')
    } else if(page==='studies'){
      for(const k of ['israelCompany','israelMethod']){
        for(const v of await id(k).locator('option').evaluateAll(os=>os.map(o=>o.value)))await select(k,v)
      }
      await p.locator('main summary').first().click()
      await audit(p,he,prefix+'cases')
    } else {
      await expand('helsinki-10')
      const record=id('helsinki-10')
      check(await record.locator('a').count(),5,'Finnish PDFs')
      check((await record.innerText()).includes('7.22'),true,'Neste replay')
      await audit(p,he,prefix+'Helsinki')
    }
  }
}
;(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome',headless:true})
 try{
  const ctx=await browser.newContext({offline:true})
  const p=await ctx.newPage()
  p.setDefaultTimeout(3500)
  p.on('pageerror',e=>issues.push(e.message))
  p.on('request',r=>{if(!r.url().startsWith('file:'))issues.push(r.url())})
  for(const w of [1440,320,390,1024]){
    for(const he of [false,true]){
      await inspect(p,w,he,w===1440)
      console.log(w,he?'Hebrew':'English',states,checks,JSON.stringify(issues.slice(0,4)))
      if(issues.length)break
    }
    if(issues.length)break
  }
  console.log(browser.version(),first,states,'states',checks,'checks',issues.length,'issues')
  assert.equal(fingerprint(),first,'report changed during test')
  assert.deepEqual(issues,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
