/* Validate each generated company dialog and chapter deep links using the embedded file. */
const {chromium}=require('playwright-core')
const fs=require('node:fs')
const path=require('node:path')
const assert=require('node:assert/strict')
const {pathToFileURL}=require('node:url')
const root=path.resolve(__dirname,'../report/index.html')
const url=pathToFileURL(root).href
;(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME||'/usr/bin/google-chrome'})
 const errors=[]
 console.log('Rendered dialogs',require('node:crypto').createHash('sha256').update(fs.readFileSync(root)).digest('hex'))
 try {
  for(const lang of ['en','he']){
   const p=await browser.newPage({viewport:{width:1440,height:960}})
   p.setDefaultTimeout(4000)
   p.on('pageerror',e=>errors.push(e.message))
   await p.route(/^https?:/,route=>route.abort())
   await p.goto(url+'?lang='+lang+'#files')
   const result=await p.evaluate(()=>{
    const modal=document.querySelector('dialog')
    const locale=document.documentElement.lang
    const translated=locale==='he'
    const map=translated?{'1':'אזהרה','0':'ללא אזהרה','':'—'}:{'1':'Alert','0':'No alert','':'—'}
    const failures=[]
    const groupName=translated?'השוואת ראיות':'Matched evidence'
    const tableSel='.scroll[aria-label="'+groupName+'"] tbody tr'
    const summarize=n=>n===''?'—':Number(n).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})
    const rows=[...document.querySelectorAll('main '+tableSel)]
    if(rows.length!==26)failures.push(['summary count',rows.length])
    for(const [i,row] of rows.entries()){
      const r=data.economic_counts.filter(x=>x.status===(i<13?'fp':'miss_severe'))[i%13],cells=[...row.cells].slice(1).map(c=>c.textContent)
      const expected=[r.matched+' / '+r.total,r.higher,r.lower,r.tied,summarize(r.median_gap)]
      if(JSON.stringify(cells)!==JSON.stringify(expected))failures.push(['summary discrepancy',cells,expected])
    }
    let notes=0,links=0,pairs=0
    for(let i=0;i<db.length;i++){
     const r=db[i],err=m=>failures.push([i,r.id,m])
     openFile(i,true)
     const all=modal.textContent
     if(!modal.open||!all.includes(r.name)||!all.includes(r.id)||!all.includes(r.year))err('header')
     if(/undefined|Infinity|\bnull\b|NaN|\[object Object\]/.test(all))err('missing')
     const first=modal.querySelector('.amount strong')
     if(first.textContent!==map[r.sample==='US'?r.v6:r.annual])err('annual '+first.textContent)
     if(r[locale]){
      notes++
      if(!all.includes(r[locale]))err('context')
     }
     const matched=[...modal.querySelectorAll(tableSel)]
     if(matched.length!==(r.opposites?13:0))err('comparison count')
     const lineItems=data.economic_pairs.filter(v=>v.id===r.id&&v.year===r.year)
     for(const [j,row] of matched.entries()){
      const entry=lineItems[j],cells=[...row.cells].slice(1).map(c=>c.textContent)
      const expected=[summarize(entry.original),summarize(entry.other_median),summarize(entry.gap),entry.other_count]
      if(JSON.stringify(cells)!==JSON.stringify(expected))err('matched values')
      pairs++
     }
     const srcs=Array.from(modal.querySelectorAll('a')).map(a=>a.getAttribute('href'))
     for(const k of ['q1','q2','q3','nine','annual','next1','next2','next3']){
      const src=r[k+'_url']
      if(src&&r[k+'_date']&&!srcs.includes(src))err('filing '+k)
     }
     if(r.outcome&&r.published&&!srcs.includes(r.outcome))err('outcome')
     if(r.p_net&&!srcs.includes(r.p_source))err('price')
     if(!srcs.every(s=>s.startsWith('https://')))err('source scheme')
     for(const button of modal.querySelectorAll('[data-file]')){
      const idx=button.dataset.file
      if(!db[idx]||!button.textContent.includes(db[idx].name))err('peer')
     }
     links+=srcs.length
    }
    modal.close()
    return {rows:db.length,notes,links,pairs,failures}
   })
   console.log(lang,'dialogs',result.rows,'investigation contexts',result.notes,'source references',result.links,'matched comparison rows',result.pairs,'exceptions',result.failures.length,JSON.stringify(result.failures.slice(0,6)))
   errors.push(...result.failures)
   assert.equal(result.rows,1073)
   assert.equal(result.notes,317)
   for(const [section,id] of [['money','entry'],['quality','pcbt']]){
    await p.locator('nav a[href="#'+section+'"]').click()
    await p.locator('main a[href="#cases"]').first().click()
    await p.waitForFunction(()=>location.hash==='#cases')
    await p.locator('button[data-card][aria-pressed=true]').waitFor()
    const active=await p.evaluate(()=>data.cases[Number(document.querySelector('button[data-card][aria-pressed=true]').dataset.card)].id)
    assert.equal(active,id)
   }
   await p.locator('#kind').selectOption('global')
   await p.locator('button[data-card="6"]').click()
   const ids=await p.locator('#story [data-file]').evaluateAll(a=>a.map(e=>db[e.dataset.file]).map(r=>[r.sample,r.recover,r.severe]))
   assert.deepEqual(ids,Array.from({length:5},()=>['US','1','1']))
   await p.locator('button[data-card="1"]').click()
   await p.locator('#story [data-file]').first().click()
   const details=p.locator('dialog details').filter({has:p.locator('[data-file]')}).first()
   await details.locator('summary').first().click()
   await details.locator('[data-file]').first().click()
   await p.locator('#prevFile').click()
   assert((await p.locator('#issuer').textContent()).includes('RNI'))
   await p.locator('dialog [data-story="0"]').click()
   assert.equal(await p.locator('button[data-card][aria-pressed=true]').getAttribute('data-card'),'0')
   await p.close()
  }
  console.log('Deep links and return to issuing company checked. Unexpected errors',errors.length)
  assert.equal(errors.length,0)
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
