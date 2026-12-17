const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
const path=require('node:path')
const fs=require('node:fs')
const {pathToFileURL}=require('node:url')
const root=path.resolve(__dirname,'../report/index.html')
const base=pathToFileURL(root).href
const digest=require('node:crypto').createHash('sha256').update(fs.readFileSync(root)).digest('hex')
async function inspect(p,selector){
 return p.evaluate(selector=>{
  const partial=[]
  for(const t of document.querySelectorAll(selector+' .scroll')){
   const region=t.getBoundingClientRect()
   const left=region.x+1,right=region.right-1
   if(region.width===0||t.scrollWidth<=t.clientWidth)continue
   for(const node of t.querySelectorAll('td bdi')){
    const r=node.getBoundingClientRect(),v=node.textContent.trim()
    if(!r.width||r.right<=left||r.left>=right)continue
    const style=getComputedStyle(node)
    if(style.visibility==='hidden'||Number(style.opacity)<.15||getComputedStyle(node.closest('td')).visibility==='hidden'||Number(getComputedStyle(node.closest('td')).opacity)<.15)continue
    if(/^[-−][0-9]/.test(v)&&r.left<left-1&&r.right>left+10)partial.push([v,Math.round(r.left-left),Math.round(r.right-left),t.getAttribute('aria-label')])
   }
  }
  return partial
 },selector)
}
;(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME||'/usr/bin/google-chrome',args:['--disable-background-networking']})
 const all=[]
 try{
  console.log('Signed amounts',digest)
  for(const lang of ['en','he']){
   const p=await browser.newPage({viewport:{width:320,height:812}})
   await p.route(/^https?:/,route=>route.abort())
   await p.goto(base+'?lang='+lang)
   for(const tab of ['files','compare','quality','growth','money']){
    await p.locator('nav a[href="#'+tab+'"]').click()
    await p.waitForFunction(k=>document.querySelector('nav a[aria-current]')?.getAttribute('href')==='#'+k,tab)
    if(tab==='files')await p.locator('#results [data-file]').first().click()
    for(const width of [320,360,375,390,412,768,1280,1440]){
     await p.setViewportSize({width,height:812})
     await p.waitForTimeout(95)
     const partial=await inspect(p,tab==='files'?'dialog':'main')
     if(partial.length)all.push({lang,tab,width,count:partial.length,example:partial[0]})
     if(tab==='files'&&width===320){
      await p.screenshot({path:path.resolve(__dirname,'.work/ui/'+lang+'-320-sign.png')})
      const visible=await p.evaluate(()=>{
       const t=document.querySelector('dialog .scroll')
       const edge=t.getBoundingClientRect()
       const bdi=t.querySelector('tbody tr td:nth-child(3) bdi')
       const box=bdi.getBoundingClientRect()
       return [bdi.textContent,box.left-edge.x,edge.right-box.right,getComputedStyle(bdi).visibility]
      })
      console.log(lang,'first sales number and pixels inside region',visible)
      if(visible[1]<0||visible[2]<0||visible[3]!=='visible')all.push({lang,tab,width,visible})
     }
    }
    if(tab==='files')await p.keyboard.press('Escape')
   }
   await p.close()
  }
  console.log('Checks in 2 languages × 5 views × 8 widths. Incomplete signs:',all.length)
  for(const r of all)console.log(JSON.stringify(r))
  assert.equal(all.length,0)
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
