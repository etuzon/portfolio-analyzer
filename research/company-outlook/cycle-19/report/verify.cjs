// NODE_PATH=/tmp/outlook16-ui/node_modules node verify.cjs
const { chromium }=require("playwright-core");
const {pathToFileURL}=require('node:url');
const {join}=require("node:path");
const assert=require('node:assert/strict');
const fs=require('node:fs');
const axe=fs.readFileSync(require.resolve("axe-core/axe.min.js"),"utf8");
(async()=>{
const browser=await chromium.launch({executablePath:process.env.CHROME||'/usr/bin/google-chrome',args:['--no-sandbox']});
try{
 const errors=[];
 for(const [lang,width,height] of [['en',1360,900],['he',375,840],['en',320,770],['he',1210,840]]){
  const page=await browser.newPage({viewport:{width,height},offline:true});
  page.on('pageerror',e=>{errors.push(e.message);console.error(e.stack)});
  const started=Date.now();
  await page.goto(pathToFileURL(join(__dirname,'index.html')).href+'?lang='+lang);
  await page.setDefaultTimeout(3200);
  console.log(lang,width,'load ms',Date.now()-started);
  const test=async key=>{
    const check=await page.evaluate(()=>[document.documentElement.scrollWidth-innerWidth,document.querySelector('main').innerText.match(/\b(?:undefined|NaN|null)\b/g),document.querySelector('h1')?.innerText]);
    console.log(key,...check);
    if(check[0]||check[1]||!check[2])errors.push([key,check]);
    if(process.env.OUT)await page.screenshot({path:join(process.env.OUT,lang+'-'+width+'-'+key+'.png')});
    if(process.env.AXE&&['en1360','he375'].includes(lang+width)){
      await page.evaluate(axe);
      const result=await page.evaluate(async()=>(await axe.run()).violations.map(v=>[v.id,v.nodes.slice(0,3).map(x=>x.target)]));
      if(result.length){console.log('axe',JSON.stringify(result));errors.push([key,result])}
    }
  };
  const go=async key=>{await page.locator('nav [href="#'+key+'"]').click();await page.locator('nav [href="#'+key+'"][aria-current]').waitFor();await test(key)};
  const choose=async (k,v)=>page.locator('#'+k).selectOption(v);
  await test('summary');
  await go('compare');
  await choose('panel','all');await choose('m','controls');
  await page.locator('[data-do=matched]').click();
  await page.locator('#query').waitFor();
  assert((await page.locator('[role=status]').innerText()).includes('/ 63'));
  await go('factors');
  await choose('fm','arload');
  await page.locator('main [data-do=quiet]').click();
  await page.locator('#query').waitFor();
  assert((await page.locator('[role=status]').innerText()).includes('/ 237'));
  await test('explorer');
  await choose('eo','severe');
  assert((await page.locator('[role=status]').innerText()).includes('/ 13'));
  await page.locator('.decision summary').first().focus();await page.keyboard.press('Enter');
  assert.equal(await page.locator('.decision[open]').count(),1);
  await page.locator('#query').fill('No results expected');
  assert.equal(await page.locator('.decision').count(),0);
  await page.locator('[data-do=reset]').click();
  await choose('eh','q4');await choose('eh','future');
  await go('cases');
  assert.equal(await page.locator('.story').count(),13);
  await page.locator('button[data-do^=case-]').first().click();
  await page.locator('#query').waitFor();
  assert.equal(await page.locator('.decision').count(),1);
  await go('cases');
  await choose('story','stations');
  assert((await page.locator('main').innerText()).includes('29.05%'));
  assert.equal(await page.locator('main details tbody tr').count(),26);
  await test('stations');
  await choose('story','israel');assert.equal(await page.locator('.story').count(),3);
  await choose('story','investors');assert.equal(await page.locator('.story').count(),8);
  await go('summary');
  await page.locator('.hero [href="#cases"]').click();
  await page.locator('#story').waitFor();
  assert.equal(await page.locator('#story').inputValue(),'severe');
  assert.equal(await page.locator('.story').count(),13);
  await go('australia');await choose('au','wider');await choose('am','overdue');
  await go('returns');await choose('scope','silent');
  await go('growth');await choose('gp','fixed+q3+flat');await choose('gt','sales');
  await go('limits');
  await page.locator('#lang').click();
  assert.equal(await page.locator('html').getAttribute('dir'),lang==='he'?'ltr':'rtl');
  await page.close();
 }
 assert.deepEqual(errors,[]);
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
