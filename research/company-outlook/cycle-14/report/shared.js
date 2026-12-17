'use strict';
for (const [k,v] of Object.entries(data)) if (Array.isArray(v)) {
 const [keys,...rows]=v; data[k]=rows.map(row=>Object.fromEntries(keys.map((x,i)=>[x,row[i]])))
}
let he=new URLSearchParams(location.search).get('lang')==='he';
const $=id=>document.getElementById(id), t=(en,il)=>he?il:en,
 esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;'),
 b=x=>`<bdi dir="ltr">${x}</bdi>`, num=(x,d=1)=>x===null||x===''?'—':b(Number(x).toFixed(d).replace('-','−')),
 pct=x=>x===''?'—':b((100*x).toFixed(1)+'%'),
 diff=(x,d=1)=> x===''?'—':b((+x>0?'+':'')+(+x).toFixed(d).replace('-','−')),
 range=(x,y,scale=100)=>x===''||y===''?'—':b(`[${(scale*x).toFixed(1)}, ${(scale*y).toFixed(1)}]`.replaceAll('-','−')),
 tally=(x,n)=>b(`${x}/${n}`),date=x=>x?b(x.split('-').reverse().join('/')):'—',
 tag=(n,s,cl='')=>`<${n} class="${cl}">${s}</${n}>`, h=x=>tag('h2',x),p=(a,c='')=>tag('p',a,c),
 start=(a,c)=>tag('h1',a)+p(c,'intro'), tip=(a,w=false)=>tag('aside',p(a),w?'notice warning':'notice'),
 paper=(a,c)=>tag('article',tag('h3',a)+c,'paper'),deck=(...cards)=>tag('div',cards.join(''),'deck'),
 small=a=>p(a,'fine'),fold=(a,c)=>tag('details',tag('summary',a)+c),tools=(...a)=>tag('div',a.join(''),'tools'),
 link=(url,s)=>`<a target="_blank" rel="noopener noreferrer" href="${esc(url)}">${s}</a>`,
 ref=(key,s)=>link(data.sources[key],s),
 go=(k,s)=>`<a href="#${k}">${s} ↗</a>`, label=(s)=>t(...s);
const state={period:'future',measure:'accuracy',test:'oq',experiment:'finished',comparator:'q3',segment:'year',search:'',page:0,sample:'q1',subset:'common',scenario:'finished',industry:'all',cost:3,reg:'q1',eps:'PEP',growth:'PG'};
function select(key,title,choices,value=state[key]) {
 return `<label>${title}<select id="${key}">${Object.entries(choices).map(([id,text])=>`<option value="${id}" ${id===value?'selected':''}>${text}</option>`).join('')}</select></label>`
}
function table(title,cols,rows,cl='wide',hi=-1){
 return `<div class="table ${cl}" tabindex="0" role="region" aria-label="${esc(title)}"><table aria-label="${esc(title)}"><thead><tr>${cols.map(v=>`<th scope="col">${v}</th>`).join('')}</tr></thead><tbody>${rows.map((row,j)=>`<tr class="${j===hi?'hi':''}">${row.map(v=>tag('td',v)).join('')}</tr>`).join('')}</tbody></table></div>`
}
function graph(title,rows,caption,max=1) {
 return `<figure><h3>${title}</h3><div class="graph">${rows.map(([name,v,text,em])=>`<div class="bar ${em?'hero':''}"><span>${name}</span><div class="track" aria-hidden="true"><i style="width:${100*v/max}%"></i></div><span>${text}</span></div>`).join('')}</div><figcaption>${caption}</figcaption></figure>`
}
function intervals(title,rows) {
 const span=Math.max(.1, ...rows.flatMap(r=>[Math.abs(r.cross_low),Math.abs(r.cross_high)]))*1.15;
 const x=n=>50+50*n/span;
 return `<figure><h3>${title}</h3><div class="graph">${rows.map(r=>`<div class="bar"><span>${r.name}</span><div class="range" aria-hidden="true"><span style="left:${x(r.cross_low)}%;width:${x(r.cross_high)-x(r.cross_low)}%"></span><strong class="${r.gain<0?'negative':''}" style="left:${x(r.gain)}%"></strong></div><span>${diff(100*r.gain)} ${range(r.cross_low,r.cross_high)}</span></div>`).join('')}</div><figcaption>${t('Extra correct calls per 100, with 95% ranges from resampling linked companies and years together. Zero is at the centre. Gains are to the right.','תוספת תחזיות נכונות לכל 100 מקרים וטווחי 95% מדגימה חוזרת של קבוצות חברות קשורות ושל שנים יחד. האפס במרכז, שיפור מימין.')}</figcaption></figure>`
}
const titles=()=>({home:t('Findings','ממצאים'),investors:t('Investors','משקיעים'),inventory:t('Inventory','מלאי'),earnings:t('Earnings','רווחים'),drivers:t('Business drivers','גורמים עסקיים'),methods:t('Experiments','ניסויים'),records:t('Companies','חברות'),stress:t('Simulations','הדמיות'),audit:t('Validation','אימות'),history:t('13 cycles','13 סבבים')});
const name=k=>({
 third:t('Q3 alone','רבעון שלישי בלבד'),q3:t('Q3 change','שינוי ברבעון השלישי'),season:t('Repeat season','חזרה על השינוי בעונה המקבילה'),reverse:t('Reverse season','היפוך השינוי בעונה המקבילה'),flat:t('Always stable','ללא שינוי'),mode:t('Earlier majority class','הכיוון השכיח בעבר'),
 v6:t('Annual v6','מודל שנתי v6'),persistence:t('Prior year','השנה הקודמת'),neutral:t('Always neutral','תמיד ניטרלי'),nine:t('First nine months','תשעת החודשים הראשונים'),
 latest:t('Latest net margin','שיעור הרווח הנקי האחרון'),smooth:t('Three-year median','חציון שלוש שנים'),
 down:t('Down','ירידה'),up:t('Up','עלייה'),mixed:t('Mixed','מעורב'),equal:t('Stable','ללא שינוי'),
 positive:t('Positive','חיובי'),negative:t('Negative','שלילי'),
 issued:t('Issued','תחזיות שניתנו'),graded:t('Graded','מקרים שנבדקו'),accuracy:t('Accuracy','דיוק'),balanced:t('Balanced accuracy','דיוק מאוזן'),severe:t('Opposite errors','טעויות בכיוון הפוך'),macro_f1:t('Macro F1','ממוצע F1'),
 future:t('Following full year','השנה המלאה הבאה'),year:t('Year in progress','השנה השוטפת'),q1:t('Following Q1','הרבעון הראשון הבא'),
 actual:t('Observed','בפועל'),model:t('Method','שיטה'),gain:t('Gain in points','שיפור בנקודות אחוז'),comparison:t('Control','שיטת ייחוס'),
 other:t('Other industries','ענפים אחרים'),production:t('Manufacturing','תעשייה'),unknown:t('Unavailable','חסר')
}[k]|| (dictionary[k]?label(dictionary[k]):k));
const routeNames=()=>Object.fromEntries(Object.keys(titles()).map(k=>[k,titles()[k]]));
const opts=keys=>Object.fromEntries(keys.map(k=>[k,name(k)]));
const stat=(panel,horizon,method,control,sample='common')=>data.metrics.find(r=>r.panel===panel&&r.horizon===horizon&&r.method===method&&r.control===control&&r.sample===sample);
const showClass=(s,peer=false)=>name(s?(peer?{up:'positive',down:'negative',flat:'mixed'}[s]:s==='flat'?'equal':s):'unknown');
const explain=()=>small(t('An opposite error swaps positive and negative, or up and down. Balanced accuracy averages recall across the three outcomes. A dash means insufficient data.','טעות בכיוון הפוך מחליפה חיובי בשלילי או עלייה בירידה, ולהפך. הדיוק המאוזן הוא ממוצע שיעורי הזיהוי של שלוש התוצאות. מקף מציין שאין די נתונים.'));

