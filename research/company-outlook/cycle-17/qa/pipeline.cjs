// Focused supplement replay against the offline report.
const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
const url=require('node:url').pathToFileURL(require('node:path').resolve(__dirname,'../report/index.html')).href
const expected=[[778,425,466,377],[685,600,520,318],[508,241,257,274],[496,233,251,268],[431,212,230,205]]
;(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome',headless:true})
 try{
  const ctx=await browser.newContext({offline:true})
  const page=await ctx.newPage()
  page.setDefaultTimeout(3000)
  for(const width of [320,1440]){
   await page.setViewportSize({width,height:800})
   for(const he of [false,true]){
    await page.goto(url+(he?'?lang=he':''))
    const warning=page.locator('main .source-caution')
    assert.match(await warning.innerText(),he?/שתי חברות/:/two pipeline companies/)
    const report=page.locator('section.supplement').filter({hasText:'814.9%'})
    const data=await report.locator('tbody tr').evaluateAll(rows=>rows.map(r=>Array.from(r.cells).slice(1).map(x=>Number(x.textContent))))
    assert.deepEqual(data,expected)
    await page.locator('nav a[href="#companies"]').click()
    await page.locator('main[data-view="companies"]').waitFor()
    for(const [c,y] of [['0000099250',2020],['0000110019',2022]]){
      await page.locator('#query').fill(c)
      const row=page.locator('#company-future-'+y+'-'+c)
      await row.locator('summary').click()
      const notice=row.locator('.source-caution')
      assert.equal(await notice.isVisible(),true)
      assert.match(await notice.innerText(),he?/יש לבדוק את סך ההכנסות/:/Check total revenue/)
      assert.equal(await row.evaluate(el=>el.querySelector('.source-caution').getBoundingClientRect().top<el.querySelector('h2').getBoundingClientRect().top),true)
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true)
    }
    console.log(width,he?'Hebrew':'English','pipeline warnings and 20 corrected table values pass')
   }
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
