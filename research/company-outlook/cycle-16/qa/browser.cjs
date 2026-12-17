// Run against the compiled offline report. Requires playwright-core and a Chromium browser.
const assert = require("node:assert/strict")
const {chromium} = require("playwright-core")
const fs = require("node:fs")
const path = require("node:path")
const {pathToFileURL} = require("node:url")
const crypto = require("node:crypto")
const report = path.resolve(__dirname,"../report/index.html")
const url = pathToFileURL(report).href
const evidence = require("../results.json")
const digest = () => crypto.createHash("sha256").update(fs.readFileSync(report)).digest("hex")
const known = digest()
const problems=[]
let audits=0, counts=0
async function audit(p,tag){
  const errs=await p.evaluate(async()=>{
    await document.fonts.ready
    const errors=[]
    const q = selector=>Array.from(document.querySelectorAll(selector))
    if(document.documentElement.scrollWidth>innerWidth+1)errors.push("document width")
    if(q("main h1").length!==1||q('nav [aria-current=page]').length!==1)errors.push("headings")
    if(q("select,input").some(e=>!e.labels?.length))errors.push("field names")
    if(q('main div.scroll').some(e=>e.tabIndex!==0||!e.ariaLabel))errors.push("table scroll names")
    if(q("a[target]").some(e=>!(e.protocol==="https:" && e.rel.includes("noopener") && e.rel.includes("noreferrer"))))errors.push("source")
    if(/NaN|undefined|Infinity|\bnull\b|\d{4}-\d{2}-\d{2}/.test(document.body.innerText))errors.push("format")
    const clipped=q("bdi,.labelled strong,.readout,.company,td,th,.badge").filter(
      e=>e.clientWidth && e.clientWidth+2<e.scrollWidth)
    if(clipped.length)errors.push(["clipped",clipped.map(e=>e.textContent.slice(0,48)).slice(0,3)])
    for(const summary of q(".tests summary, #records summary")) {
      const boxes=q("#"+summary.parentElement.id+" summary strong").map(el=>{
        const range=document.createRange(); range.selectNodeContents(el)
        return range.getBoundingClientRect()
      })
      for(let i=0; i<boxes.length;i++){
        const a=boxes[i]
        if(boxes.slice(i+1).some(b=>a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1))
          errors.push(["figures overlap",summary.parentElement.id])
      }
    }
    const names=q("main button,select,option,nav a,footer,label,main h1,main h2,main h3,.badge,.note,.factor-name")
      .map(e=>e.textContent)
    const bad=document.documentElement.lang==="he" ? /\b(Results|Graded|quarter|unavailable|Sales|growth|attempts|Filter|Year|declines|alone|Next|Correct|Missed|Predictions|Method|revenue|confidence|loss|risk|guide|dollars|measure)\b/i : /[א-ת]/
    if(names.some(k=>bad.test(k)))errors.push(["locale",names.find(k=>bad.test(k))])
    return errors
  })
  if(errs.length) problems.push([tag,errs])
  audits++
}
async function inspect(browser,width,he){
  const ctx=await browser.newContext({viewport:{width,height:width<600?850:980},offline:true,locale:he?'he-IL':'en-US'})
  const p=await ctx.newPage()
  p.setDefaultTimeout(4000)
  const tag=width+" "+(he?'he':'en')
  p.on("pageerror",e=>problems.push([tag,e.message]))
  p.on("request",r=>{if(!r.url().startsWith("file:"))problems.push(["network request",r.url()])})
  const loc=sel=>p.locator(sel)
  const focus=sel=>p.evaluate(s=>document.activeElement===document.querySelector(s),sel)
  const view=async name=>{
    await loc('nav a[href="#'+name+'"]').click()
    await loc('main[data-view="'+name+'"]').waitFor()
  }
  const set=async h=>{
    await loc('button[data-horizon="'+h+'"]').click()
    assert.equal(await loc('button[aria-pressed="true"]').getAttribute('data-horizon'),h)
  }
  const screen=async id=>{
    if(process.env.QA_SHOTS && (width===390||width===1440))
      await p.screenshot({path:path.join(process.env.QA_SHOTS,[width,he?"he":"en",id].join("-")+".png")})
  }
  const initial=url+(he?"?lang=he":"")
  await p.goto(initial)
  assert.equal(await p.evaluate(()=>innerWidth),width)
  assert.equal(await loc("html").getAttribute("dir"),he?"rtl":"ltr")
  await p.keyboard.press('Tab');assert(await focus('#skip'))
  await p.keyboard.press('Enter');assert(await focus('#main'))
  await screen("overview")
  for(const k of ['accuracy','misses','false','severe']){
    await loc('#metric').selectOption(k)
    assert.equal(await loc('.chart-row .target').count(),k==='accuracy'?12:0)
    const values=await loc('.chart-row .readout .small').allTextContents()
    const expected=evidence.horizons.flatMap(h=>['v6','q3','v7'].map(method=>{
      const m=h.methods.find(y=>y.id===method)
      return (k==='accuracy'?m.hits:m[k])+" / "+(k==='misses'?m.declines:k==='false'?m.n-m.declines:m.n)
    }))
    assert.deepEqual(values,expected)
    counts+=values.length
    await audit(p,tag+" overview "+k)
  }
  await loc('a[data-filter=misses]').click()
  await loc('main[data-view=cases]').waitFor()
  assert.equal(await loc('#result').inputValue(),'misses')
  assert((await loc('#record-head').innerText()).includes('71'))
  await loc('#next').click();assert((await loc('#record-head').innerText()).includes('9–16'))
  await loc('#prev').click();assert(await focus('#record-head'))
  await loc('#reset').click();assert(await focus('#query'))
  await loc('#query').fill('ETSY')
  assert((await loc('#records details').count())>0)
  await loc('#records details summary').first().focus()
  await p.keyboard.press("Enter")
  assert.equal(await loc('#records details[open]').count(),1)
  const id=await loc('#records details[open]').getAttribute('id')
  await loc('#language').click()
  assert(await focus('#language'))
  assert.equal(await loc('#records details[open]').getAttribute('id'),id)
  assert.equal(await loc('#query').inputValue(),"ETSY")
  await loc('#language').click()
  assert.equal(await loc('html').getAttribute('lang'),he?'he':'en')
  await loc('#query').fill("0000000000")
  assert.equal(await loc('#records details').count(),0)
  assert((await loc('[role=status]').innerText()).length>15)
  await loc('#reset').click()
  await set("current");await loc('#year').selectOption('2025')
  await set("long");assert.equal(await loc('#year').inputValue(),'all')
  for(const h of evidence.horizons){
    await set(h.id)
    const m=h.methods.find(m=>m.id==='v7')
    for(const [f,n] of Object.entries({all:h.attempted,unavailable:h.attempted-h.graded,right:m.hits,wrong:m.n-m.hits,
          misses:m.misses,false:m.false,severe:m.severe,fixed:h.vs[0].won,lost:h.vs[0].lost})){
      await loc('#result').selectOption(f)
      const visible=await loc('#record-head').innerText()
      if(n)assert(visible.match(new RegExp('\\b'+n+'\\b')),[visible,n,h.id,f].join(" "))
      else assert.equal(await loc('#records details').count(),0)
      counts++
    }
    await loc('#result').selectOption('unavailable')
    await loc('#records details summary').first().click()
    assert(await loc('#records .callout').first().isVisible())
    await audit(p,tag+" ungraded "+h.id)
    await loc('#reset').click()
    for(const method of h.methods){
      await loc('#method').selectOption(method.id)
      await loc('#result').selectOption('right')
      assert((await loc('#record-head').innerText()).includes(String(method.hits)))
      counts++
    }
    await loc('#reset').click()
  }
  await set('future')
  for(const [cik,adverse,missing,axis] of [
    ['0000007332',7,5,''], ['0000315213',6,2,'neutral'],
    ['0000718877',0,5,''], ['0000866829',5,2,'severe']
  ]){
    await loc('#year').selectOption('2020')
    await loc('#query').fill(cik)
    const row=loc('#case-future-2020-'+cik)
    await row.locator('summary').click()
    const txt=await row.locator('.evidence').innerText()
    const labels=await row.locator('.evidence strong').allTextContents()
    assert(labels[0].endsWith('('+adverse+')'))
    assert(labels[1].endsWith('('+missing+')'))
    assert.equal(labels.length,axis?3:2)
    assert.equal(txt.includes(he?'התחזית הניטרלית הכללית הייתה נכונה':'The overall neutral call matched'),axis==='neutral')
    assert.equal(txt.includes(he?'צמיחת המכירות ושיעור הרווח הנקי':'Both sales growth and net margin'),axis==='severe')
    counts+=2
    await audit(p,tag+' case '+cik)
  }
  await loc('#reset').click()
  await view('compare')
  for(const h of evidence.horizons){
    await set(h.id)
    const table=await loc('.compare-table tbody tr').evaluateAll(rs=>rs.map(r=>Array.from(r.cells,e=>e.textContent)))
    assert.equal(table.length,7)
    for(const [i,m] of h.methods.entries()){
      assert.equal(table[i][2],m.hits+" / "+m.n)
      assert.equal(table[i][4],m.misses+" / "+m.declines)
      assert.equal(table[i][5],m.false+" / "+(m.n-m.declines))
      assert.equal(table[i][6],String(m.severe))
      counts+=4
    }
    await audit(p,tag+' compare '+h.id)
  }
  await view('factors')
  for(const h of evidence.horizons){
    await set(h.id)
    assert.equal(await loc('.tests details').count(),15)
    if(h.id==='q1') {
      await loc('#test-sustainable summary').click()
      await loc('#test-sustainable').scrollIntoViewIfNeeded()
      await screen('factor')
    }
    for(const f of evidence.factors.filter(f=>f.h===h.id)){
      const text=await loc('#test-'+f.id).textContent()
      for(const n of [f.ownMisses+' / '+f.ownDeclines,f.ownFalse+' / '+(f.ownN-f.ownDeclines),f.hits+' / '+f.n]){
        assert(text.includes(n),[f.id,h.id,n])
        counts++
      }
    }
    await audit(p,tag+' factors '+h.id)
  }
  await view("israel")
  await loc('#guideCases summary').click()
  assert.equal(await loc('#guideCases tbody tr').count(),16)
  assert((await loc("main").innerText()).includes("9 / 11"))
  await audit(p,tag+" israel")
  await view("methods")
  const body=await loc('main').innerText()
  assert(body.includes("2,111")&&body.includes("75%")&&body.includes("01/01/2027"))
  await audit(p,tag+" methods")
  await p.goBack()
  await loc('main[data-view="israel"]').waitFor()
  await p.goForward()
  await loc('main[data-view="methods"]').waitFor()
  await ctx.close()
  console.log("Completed",tag)
}

;(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||"/usr/bin/google-chrome",headless:true})
  try{
    console.log(browser.version(),known)
    for (const width of [390,1440,320,540,1024]){
      await Promise.all([inspect(browser,width,false),inspect(browser,width,true)])
    }
    console.log(audits,'screen states',counts,'numeric comparisons')
    assert.equal(digest(),known,'Build changed. Run again.')
    assert.deepEqual(problems,[])
  } finally{await browser.close()}
})().catch(e=>{console.error(e,problems.slice(0,5));process.exitCode=1})
