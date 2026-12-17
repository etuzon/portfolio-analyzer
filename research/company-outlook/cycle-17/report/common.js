const $ = selector => document.querySelector(selector);
const main = $('#main');
const state = {
  he: new URLSearchParams(location.search).get('lang') === 'he',
  horizon:'future', method:'early', measure:'accuracy', balance:'all', sort:'delta',
  query:'', result:'all', year:'all', sector:'all', sample:'all', page:0
};
const t = (en, he) => state.he ? he : en;
const local = obj => Array.isArray(obj) ? t(...obj) : obj;
const esc = x => String(x).replace(/[&<>"']/g, c =>
  ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
const s = obj => esc(local(obj));
const valid = x => typeof x === 'number' && Number.isFinite(x);
const num = x => `<bdi dir="ltr">${esc(x)}</bdi>`;
const narrative = obj => state.he ? s(obj).replace(/[-−+]?\d[\d,]*(?:\.\d+)?%?\s*[–−]\s*[-−+]?\d[\d,]*(?:\.\d+)?%?/g, x=>num(x)) : s(obj);
const count = n => valid(n) ? n.toLocaleString('en-US') : '—';
const pct = x => valid(x) ? num(x<75 && x.toFixed(1)==='75.0' ? '<75%' : x.toFixed(1)+'%') : '—';
const rate = (n,d) => d && valid(n) ? 100*n/d : null;
const frac = (n,d) => num(count(n)+' / '+count(d));
const sign = (x,p=2) => valid(x) ? (x>0?'+':x<0?'−':'')+Math.abs(x).toFixed(p) : '—';
const pp = x => num(sign(x));
const rng = (lo,hi,signed=true) => {
  const fmt = x=>signed?sign(x):x.toFixed(2)+'%';
  return valid(lo)&&valid(hi) ? num(`[${fmt(lo)}, ${fmt(hi)}]`) : '—';
};
const link = (url,label) => url ? `<a target="_blank" rel="noopener noreferrer" href="${esc(url)}">${s(label)}<span aria-hidden="true"> ↗</span></a>` : '';
const refs = links => links.some(Boolean)?`<div class="refs">${links.filter(Boolean).join('')}</div>`:'';
const go = (page,label,params='') => `<a class="go" href="#${page}" ${params}>${label}<span aria-hidden="true">${t('→','←')}</span></a>`;
const detail = (id,title,body,cls='') => `<details class="${cls}" id="${esc(id)}"><summary>${title}</summary><div class="detail">${body}</div></details>`;
const labelValue = (label,value) => `<span class="stat">${label}<strong>${value}</strong></span>`;
const table = (title,headers,rows,cls='') =>
  `<div role="region" tabindex="0" aria-label="${esc(title)}" class="scroll ${cls}"><table>
    <caption class="sr">${esc(title)}</caption>
    <thead><tr>${headers.map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead>
    <tbody>${rows.map(([k,...row])=>`<tr><th scope="row">${k}</th>${row.map(x=>`<td>${x}</td>`).join('')}</tr>`).join('')}</tbody>
  </table></div><div class="hint">${t('Scroll sideways for the full table.','אפשר לגלול לצדדים להמשך הטבלה.')}</div>`;
const select = (id,title,choices) => `<label>${title}<select id="${id}">${
  Object.entries(choices).map(([key,val])=>`<option value="${esc(key)}"${String(state[id])===key?' selected':''}>${s(val)}</option>`).join('')
}</select></label>`;
const keys = group => data.methods.filter(m=>m.group===group).map(m=>m.id);
const modelKeys = [...keys('model'),...keys('control')];
const defs = Object.fromEntries(data.methods.map(m=>[m.id,m]));
const nameOf = k => s(defs[k].name);
const methods = () => Object.fromEntries([...modelKeys,...keys('factor')].map(k=>[k,defs[k].name]));
const metrics = k => data.metrics[state.horizon][k];
const horizons = () => ({
  q1:t('Next quarter','הרבעון הבא'), current:t('Year underway','השנה הנוכחית'),
  future:t('Next full year','השנה המלאה הבאה'), long:t('Second full year','השנה השנייה')
});
const pages = () => ({
  results:t('Findings','ממצאים'), factors:t('Indicators','סימני אזהרה'),
  companies:t('Predictions','תחזיות'), outlooks:t('Quality & growth','איכות וצמיחה'),
  studies:t('Case studies','ניתוח חברות'), validation:t('Reliability','אמינות')
});
const cases = () => data.ledger.filter(c=>c.horizon===state.horizon);
const originYears = () => [...new Set(cases().map(c=>String(c.year)))].sort();
const targetYear = (h,y) => Number(y)+({q1:1,current:0,future:1,long:2}[h]);
const period = (h,y) => (h==='q1'?t('Q1 ','רבעון ראשון '):'') + targetYear(h,y);
const periodDetails = () => ({
  q1:t('January–March is the first wholly future quarter. The fourth quarter is already underway at the cutoff.',
       'ינואר עד מרץ הם הרבעון הראשון שכולו בעתיד. הרבעון הרביעי כבר החל במועד התחזית.'),
  current:t('Nine months of the target year were already public. This is an estimate of a year in progress.',
       'תשעה חודשים משנת היעד כבר פורסמו. זהו אומדן לשנה שכבר החלה.'),
  future:t('All twelve months lie ahead. The comparison year is still in progress at the cutoff.',
       'כל חודשי שנת היעד עוד לפנינו. שנת ההשוואה טרם הסתיימה במועד התחזית.'),
  long:t('Compare the second full year with the first. Both lie entirely in the future.',
       'משווים את השנה המלאה השנייה לשנה הראשונה. שתיהן עדיין בעתיד.')
})[state.horizon];
function periods() {
  const yrs = originYears(), a = num('12/12/'+yrs[0]), b = num('12/12/'+yrs.at(-1));
  return `<div class="periods" role="group" aria-label="${t('Target period','תקופת היעד')}">${
    Object.entries(horizons()).map(([id,v])=>
      `<button data-horizon="${id}" aria-pressed="${id===state.horizon}">${v}</button>`).join('')
  }</div><p class="meta">${t(`Forecasts from ${a} to ${b}.`,`תחזיות מ־${a} עד ${b}.`)} ${periodDetails()}</p>`;
}
const usable = (c,k) => [c.actual,c.q3own,c[k]].every(valid);
const complete = c => valid(c.actual) && modelKeys.every(k=>valid(c[k]));
const subset = (c,key) => ({
  all:true, common:complete(c), fresh:c.fresh===1, strict:c.strict===1, disjoint:c.disjoint===1,
  manufacturing:+c.sector>=2000 && +c.sector<4000,
  other:+c.sector>0 && (+c.sector<2000 || +c.sector>=4000),
  higher:c.macro===1, lower:c.macro===0
})[key];
const labels = () => ({
  all:t('All attempts','כל הניסיונות'), common:t('All models available','כל המודלים זמינים ותוצאה ידועה'),
  fresh:t('Outside training groups','מחוץ לקבוצות האימון'), strict:t('Matching comparison figures','נתוני השוואה זהים'), disjoint:t('No issuer reuse','ללא שימוש חוזר בחברות'),
  manufacturing:t('Manufacturing','תעשייה'),other:t('Outside manufacturing','מחוץ לתעשייה'),
  higher:t('Higher US policy rate','ריבית ארה״ב עלתה'),lower:t('US rate flat or lower','ריבית ארה״ב לא עלתה')
});
const fieldNames = () => ({
  accuracy:t('Accuracy','דיוק'), balanced:t('Balanced accuracy','דיוק מאוזן'),
  precision:t('Precision','שיעור התרעות מוצדקות'), recall:t('Recall','שיעור זיהוי'),
  fn:t('Missed declines','ירידות שהוחמצו'), fp:t('False alarms','התרעות שווא'),
  severe:t('Severe misses','החמצות חמורות'), n:t('Graded','נבדקו'),
  delta:t('Accuracy change (pp)','שינוי בדיוק (נ״א)')
});
const fractionFields = m => ({
  accuracy:[m.tp+m.tn,m.n], precision:[m.tp,m.tp+m.fp], recall:[m.tp,m.tp+m.fn],
  fn:[m.fn,m.tp+m.fn], fp:[m.fp,m.tn+m.fp], severe:[m.severe,m.n]
});
function score(rows,k) {
  const m = {n:0,tp:0,tn:0,fp:0,fn:0,severe:0};
  for(const c of rows) {
    if(!usable(c,k)) continue;
    m.n++;
    m[c.actual ? (c[k]?'tp':'fn') : (c[k]?'fp':'tn')]++;
    if(c.severe===1 && !c[k]) m.severe++;
  }
  for(const [field,[n,d]] of Object.entries(fractionFields(m))) if(!['fn','fp','severe'].includes(field)) m[field]=rate(n,d);
  m.balanced = valid(m.recall) && m.fp+m.tn ? (m.recall+rate(m.tn,m.fp+m.tn))/2 : null;
  return m;
}
function supplement(page) {
  const cell = x => x===null ? '—' : valid(x) ? num(x) : `<bdi>${s(x)}</bdi>`;
  return data.extra.filter(x=>x.page===page).map(item=>`<section class="supplement">
    <h2>${s(item.title)}</h2>
    <p>${narrative(item.text)}</p>
    ${item.columns ? table(local(item.title),item.columns.map(s),item.rows.map(row=>row.map(cell))) : ''}
    ${item.note ? `<p class="meta">${narrative(item.note)}</p>`:''}
    ${refs((item.sources||[]).map(src=>link(src.url,src.label)))}
  </section>`).join('');
}

