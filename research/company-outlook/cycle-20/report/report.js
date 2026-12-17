// Cycle 20. Offline, read only. Empty fields remain unknown.
(() => {
'use strict';
const $ = id => document.getElementById(id);
const data = JSON.parse($('data').textContent);
const tables = {};
for (const [name, [keys, ...rows]] of Object.entries(data.tables)) {
  tables[name] = rows.map(values => Object.fromEntries(keys.map((k,i) => [k, values[i]])));
}
delete data.tables;
const {ledger, summary, pairs, quality, growth, returns, sectors} = tables;
const sections = {
  overview:['Overview','תמצית'], warning:['Early warning','התרעה מוקדמת'],
  decisions:['Decisions','כל ההחלטות'], quality:['Business quality','איכות העסק'],
  growth:['Growth','צמיחה'], cases:['Investigations','תחקירים'],
  investment:['Investment impact','השפעה על ההשקעה'], methods:['Methods & next steps','שיטות והמשך המחקר']
};
const fields = {
  base:['Cycle 19 combined','שילוב מחזור 19'], safe:['Three strong quarters','שלושה רבעונים חזקים'],
  isolated:['Remove industry-only alerts','ביטול התרעה ענפית לבדה'],
  durable:['Two strong quarters','שני רבעונים חזקים'],
  repeat:['Repeated decline','שחיקה חוזרת'], demand:['Industry demand','ביקוש בענף'],
  memory:['Earlier weakness','חולשה קודמת'], rescue:['Fragile recovery','התאוששות שברירית'],
  logit:['Pooled logistic model','רגרסיה לוגיסטית כללית'], tree:['Decision tree','עץ החלטה'],
  industry:['Industry logistic model','רגרסיה לוגיסטית ענפית'],
  v6:['Production v6 down','ירידה לפי v6 שבשימוש'], v7:['Experimental v7 down','ירידה לפי v7 הניסיוני'],
  early:['Cycle 17 trend','מגמה לפי מחזור 17'], stream:['Cycle 18 contracts','חוזים לפי מחזור 18'],
  wrate:['Cycle 19 write-offs','מחיקות לפי מחזור 19'],
  q3:['Third quarter','רבעון שלישי'], nine:['Nine months','תשעה חודשים'], annual:['Last full year','שנת הדיווח האחרונה'],
  peer:['Industry median','חציון הענף'], always:['Always warn','להתריע תמיד'], never:['Never warn','לעולם לא להתריע'],
  persistent:['Annual and interim signs','סימנים שנתיים ותקופתיים'], last:['Last annual sign','הסימן השנתי האחרון'],
  both:['Two annual signs','שני סימנים שנתיים'], median:['Median of three quarters','חציון שלושה רבעונים'],
  central:['Median margin warning','התרעה לפי חציון השינוי בשולי הרווח'],
  market:['Quarter or industry','רבעון או ענף'], prior:['Before industry','לפני הוספת הענף'],
  arload:['Receivables burden','נטל יתרת לקוחות'], absorption:['Receivables cash use','מזומן שנקשר בחובות לקוחות'],
  overhead:['Overhead burden','נטל הוצאות מכירה והנהלה'], gross:['Gross margin','שיעור הרווח הגולמי'],
  remaining:['Remaining obligations','מחויבויות שנותרו'], debtgap:['Near-term debt','חוב לטווח הקרוב'],
  creditgap:['Reported credit gap','פער אשראי מדווח'],
  flat:['No change','ללא שינוי']
};
const metrics = {
  sales:['Revenue growth','צמיחה בהכנסות'],margin:['Operating margin change','שינוי בשיעור הרווח התפעולי'],
  netmargin:['Net margin change','שינוי בשיעור הרווח הנקי'],
  profit:['Operating profit change','שינוי ברווח התפעולי'],net:['Net income change','שינוי ברווח הנקי']
};
const outcomes = {
  op_failure:['Operating profit','רווח תפעולי'],
  fcf_failure:['Cash after investment','מזומן לאחר השקעה']
};
const groups = {
  finance:['Israel and Brazil','ישראל וברזיל'],
  investors:['Buffett and Davidi','באפט ודוידי'],
  research:['Financial investigations','תחקירים פיננסיים']
};
const locations = {
  US:['US · Prior sample','ארה״ב · מדגם קודם'],
  BR:['Brazil · New sample','ברזיל · מדגם חדש']
};
const states = {
  all:['All outcomes','כל התוצאות'], paired:['Graded pairs','זוגות שנבדקו'], changed:['Different calls','התרעות שונות'],
  gained:['Newly detected','זוהו לראשונה'],lost:['Newly missed','הוחמצו בעקבות השינוי'],
  severe_lost:['New severe misses','החמצות חמורות חדשות'],severe_gained:['New severe detections','זיהויים חמורים חדשים'],
  removed:['False alarms cleared','התרעות שווא שבוטלו'],added:['False alarms added','התרעות שווא שנוספו'],
  flagged:['Warning issued','ניתנה התרעה'],tp:['Correct warnings','התרעות נכונות'],fp:['False alarms','התרעות שווא'],
  fn:['Missed declines','שחיקה שהוחמצה'],severe:['Severe declines','שחיקה חמורה'],missed:['Severe misses','שחיקה חמורה שהוחמצה'],
  missing:['No outcome','ללא תוצאה'],silent:['No call available','ללא תחזית']
};
const route = () => Object.hasOwn(sections, location.hash.slice(1)) ? location.hash.slice(1) : 'overview';
const state = {
  lang:new URL(location.href).searchParams.get('lang') === 'he' ? 'he' : 'en',
  page:route(), sample:'US', method:'safe', ref:'base', filter:'all', year:'', sector:'', query:'',panel:'broad',
  offset:0, open:new Set(), group:'finance', target:'op_failure', qualityMethod:'persistent',
  metric:'sales', assumption:'', caseFilter:''
};
const he = () => state.lang === 'he';
const t = (en,iw) => he()?iw:en;
const tr = pair => pair[he()?1:0];
const esc = text => String(text ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const known = x => x !== null && x !== undefined && x !== '';
const val = x => known(x) && Number.isFinite(Number(x));
const abs = x => Math.abs(Number(x));
const nfmt = (x, digits=0, signed=false) => !val(x) ? '—' :
  (Number(x)<0?'−':signed && Number(x)>0?'+':'') + abs(x).toLocaleString('en-US',{minimumFractionDigits:digits,maximumFractionDigits:digits});
const ltr = value => `<bdi dir="ltr">${value}</bdi>`;
const fmt = (x,d=0,sign=false) => ltr(nfmt(x,d,sign));
const pct = (x,d=1) => val(x) ? ltr(`${nfmt(x,d)}%`) : '—';
const pp = x => val(x) ? `${fmt(x,2,true)} ${t('pp','נק׳ אחוז')}` : '—';
const frac = (a,b) => val(a) && val(b) ? ltr(`${nfmt(a)}/${nfmt(b)}`) : '—';
const rate = (a,b) => val(a) && val(b) && +b>0 ? 100*Number(a)/Number(b) : '';
const rng = (lo,hi,unit='%',digits=1) => val(lo) && val(hi) ?
  ltr(`${nfmt(lo,digits)}${unit} … ${nfmt(hi,digits)}${unit}`) : '—';
const date = text => !text ? '—' : ltr(esc(text.slice(0,10).split('-').reverse().join('/')));
const days = x => !val(x) ? '—' : fmt(x,Number.isInteger(+x)?0:1) + ' ' + t('days','ימים');
const count = (a,b) => val(a) && val(b) ? `${frac(a,b)} · ${pct(rate(a,b))}` : '—';
const money = x => val(x) ? fmt(x,Number.isInteger(+x)?0:2) : '—';
const badge = (s,style='') => `<span class="badge ${style}">${s}</span>`;
const label = (key,sample=state.sample) => {
  if (sample === 'BR' && key === 'base') return t('Brazilian combination','שילוב לברזיל');
  if (sample === 'BR' && key === 'early') return t('Trailing margin','שולי רווח בשנה החולפת');
  return fields[key] ? tr(fields[key]) : esc(key);
};
const sectorName = key => {
  if (!key) return t('Unclassified','ללא סיווג');
  const sector = sectors.find(r=>r.key===key);
  return sector ? esc(sector[state.lang]) : esc(key);
};
const action = (doName,text,classes='',attrs='') =>
  `<button type="button" data-action="${doName}" class="${classes}"${attrs}>${text}</button>`;
const link = (where,text,classes='button') => `<a class="${classes}" href="#${where}">${text}</a>`;
const external = (url,text) => /^https?:\/\//i.test(url||'') ?
  `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${text}</a>` : text;
const note = text => `<p class="note">${text}</p>`;
const ph = (title,body) => `<div><h1 tabindex="-1">${title}</h1><p class="deck">${body}</p></div>`;
const card = (title,body,cls='block') => `<section class="${cls}"><h2>${title}</h2>${body}</section>`;
const details = (title,body) => `<details><summary>${title}</summary>${body}</details>`;
const findings = section => data.findings.filter(r=>r.section===section)
  .map(r=>card(esc(r[state.lang].title),`<p>${esc(r[state.lang].body)}</p>`,'well')).join('');
const stats = parts => `<dl class="stats">${parts.map(([k,v])=>`<div><dt>${k}</dt><dd>${v}</dd></div>`).join('')}</dl>`;
const choose = (id,title,rows,value,cls='') =>
  `<label class="${cls}">${title}<select id="${id}">${rows.map(([key,text])=>
      `<option value="${esc(key)}"${key===value?' selected':''}>${text}</option>`).join('')}</select></label>`;
const opts = map => Object.entries(map).map(([key,v])=>[key,tr(v)]);
const selectSample = () => choose('sample',t('History','מדגם היסטורי'),opts(locations),state.sample);
const unique = values => [...new Set(values)];
const forSample = (row,sample=state.sample) => row.sample === sample;
const distinct = key => !['prior','central'].includes(key);
const models = (sample=state.sample) => unique(summary.filter(r=>forSample(r,sample)&&distinct(r.method)).map(r=>r.method));
const methods = (all=models()) => all.map(k=>[k,label(k)]);
const pair = (method=state.method,ref=state.ref,sample=state.sample) => (method===ref?summary:pairs)
  .find(r=>forSample(r,sample)&&r.method===method&&(method===ref||r.ref===ref));
const titles = (caption,headers,rows,selected=-1,stick=true) =>
  `<div class="scroll" tabindex="0" role="region" aria-label="${esc(caption)}"><table class="${stick?'stick':''}">
   <caption class="sr">${esc(caption)}</caption><thead><tr>${headers.map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead>
   <tbody>${rows.map(([name,...values],i)=>`<tr${selected===i?' class="selected"':''}><th scope="row">${name}</th>${values.map(v=>`<td>${v}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
const globe = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="12" cy="12" r="9.5"/><ellipse cx="12" cy="12" rx="4.5" ry="9.5"/><path d="M2.5,12h19"/></svg>';
const logo = '<svg viewBox="0 0 36 32" width="36" height="32" fill="none" aria-hidden="true"><path d="M3 7v22m10-16v16m10-22v22m10-26v26" stroke="#578995" stroke-width="4"/><path d="M3 7l10 11L23 9l10 5" stroke="#b0ebcf" stroke-width="2.5"/><circle cx="33" cy="14" r="3" fill="#b0ebcf"/></svg>';
function chrome(){
  const root=document.documentElement;
  root.lang=state.lang;
  root.dir=he()?'rtl':'ltr';
  $('skip').textContent=t('Skip to research','דילוג למחקר');
  const brand=t('Company Outlook','תחזית לחברה'), cycle=t('Cycle 20','מחזור 20');
  document.title=`${tr(sections[state.page])} · ${brand} · ${cycle}`;
  const nav=t('Research sections','פרקי המחקר');
  document.querySelector('header').innerHTML=`<div class="frame"><div class="bar">
    <a class="brand" href="#overview">${logo}<span>${brand} <em>· ${cycle}</em></span></a>
    <time datetime="2026-12-15">15/12/2026</time>
    <button id="lang" data-action="lang" lang="${t('he','en')}" dir="${t('rtl','ltr')}">${globe}${t('עברית','English')}</button>
    </div>
    <nav aria-label="${nav}">${opts(sections).map(([id,v])=>`<a href="#${id}"${id===state.page?' aria-current="page"':''}>${v}</a>`).join('')}</nav>
    <div id="jump">${choose('where',`<span class="sr">${nav}</span>`,opts(sections),state.page)}</div></div>`;
  document.querySelector('footer').innerHTML=`<div class="frame row"><p>${t('Historical research only. No change to production v6 or the 2,111 pending forecasts.','מחקר היסטורי בלבד. מודל v6 שבשימוש וכל 2,111 התחזיות הממתינות נותרו ללא שינוי.')}</p>
    <a href="#main">${t('Back to top','לראש העמוד')}</a></div>`;
}

const baseDescription = sample => sample==='US'
  ? t('Both v6 and the quarterly comparison are required. A warning if v6 is negative, the third-quarter margin falls by more than half a percentage point, or the industry median crosses that threshold. The first two signals still count when industry evidence is missing.',
      'נדרשות תחזית v6 והשוואה רבעונית. התרעה אם תחזית v6 שלילית, אם שיעור הרווח התפעולי ברבעון השלישי ירד ביותר מחצי נקודת אחוז או אם חציון הענף עבר סף זה. שני הסימנים הראשונים תקפים גם כאשר חסרים נתוני ענף.')
  : t('Brazil requires both the latest annual and the third-quarter margin comparisons. A drop of more than half a point in either, or in the industry median when available, triggers a warning. No stored v6 forecast exists for this comparison.',
      'בברזיל נדרשות גם השוואה שנתית אחרונה וגם השוואה לרבעון השלישי. ירידה של יותר מחצי נקודת אחוז באחת מהן או בחציון הענף, אם קיים, מפעילה התרעה. אין תחזית v6 שמורה להשוואה זו.');
const clearance = () => t(
  'The test withdrew a warning only when all three quarters were profitable, with sales and operating margin at least as high as in the same quarters a year earlier. Missing evidence kept the warning in place.',
  'בניסוי בוטלה התרעה רק אם בכל אחד משלושת הרבעונים הראשונים נרשם רווח תפעולי, וההכנסות ושיעור הרווח התפעולי לא ירדו לעומת הרבעון המקביל אשתקד. כאשר חסרה ראיה, ההתרעה נשארה בתוקף.');
const description = (key,sample=state.sample) => {
  const topics = {
    base:baseDescription(sample), safe:clearance(),
    isolated:t('Remove warnings triggered by the industry alone.','ביטול התרעות שהתקבלו רק מהענף.'),
    durable:t('Apply the same evidence test to the second and third quarters only.','מבחן החוסן חל על הרבעון השני והשלישי בלבד.'),
    repeat:t('Require declines in at least two of the first three standalone quarters.','דרושה שחיקה בשניים לפחות משלושת הרבעונים הראשונים, כל אחד בנפרד.'),
    demand:t('Require both falling median peer sales and deteriorating peer margins for the industry warning.','התרעה ענפית דורשת גם צמיחה חציונית שלילית בהכנסות החברות הדומות וגם שחיקה בשולי הרווח שלהן.'),
    memory:t('Retain the combined warnings and add any first- or second-quarter deterioration.','שימור ההתרעות המשולבות והוספת כל שחיקה ברבעון הראשון או השני.'),
    rescue:t('After the three-quarter check, add a warning for early weakness in the first or second quarter when third-quarter operating margin is at most 0.5%.','אחרי בדיקת שלושת הרבעונים, מוסיפים התרעה על חולשה ברבעון הראשון או השני כאשר שיעור הרווח התפעולי ברבעון השלישי אינו עולה על 0.5%.'),
    v6:t('Negative annual peer outlook used as an absolute warning. Its original question concerns relative revenue growth and net margin.','תחזית שנתית שלילית ביחס לחברות דומות משמשת כהתרעה מוחלטת. היעד המקורי עוסק בצמיחה יחסית בהכנסות ובשיעור הרווח הנקי.'),
    v7:t('Negative experimental peer direction used as an absolute warning.','כיוון שלילי במודל הניסיוני ביחס לחברות דומות משמש כהתרעה מוחלטת.'),
    early:t('Use the change in trailing operating margin.','התבססות על השינוי בשיעור הרווח התפעולי בשנה החולפת.'),
    stream:t('Less revenue recognized from the opening balance of deferred revenue.','ירידה בהכנסות שהוכרו מתוך יתרת הפתיחה של ההכנסות הנדחות.'),
    wrate:t('Rising write-offs relative to nine-month revenue. The charge can consume an existing allowance.','עלייה במחיקות ביחס להכנסות של תשעה חודשים. ייתכן שהמחיקה נזקפה להפרשה שכבר נרשמה.'),
    q3:t('Compare the third quarter with the same quarter a year earlier.','השוואה בין הרבעון השלישי לרבעון המקביל אשתקד.'),
    nine:t('Use the change over the first nine months compared with the prior year.','שינוי בתשעת החודשים הראשונים לעומת התקופה המקבילה בשנה הקודמת.'),
    annual:t('Repeat the latest published annual operating margin decline signal.','שימוש חוזר בסימן השחיקה בשיעור הרווח התפעולי בדוח השנתי האחרון שפורסם.'),
    peer:t('Use the median year-on-year third-quarter change among peers, excluding the company.','חציון השינוי ברבעון השלישי לעומת אשתקד בקרב חברות דומות, ללא החברה הנבדקת.'),
    logit:t('One logistic regression for all industries.','רגרסיה לוגיסטית אחת לכל הענפים.'),
    tree:t('A decision tree limited to two levels of splits.','עץ החלטה מוגבל לשתי רמות פיצול.'),
    industry:t('Fit logistic regressions by industry group.','התאמה של רגרסיות לוגיסטיות לפי קבוצות ענפים.'),
    always:t('Warn for every company.','התרעה לכל חברה.'),
    never:t('Issue a quiet call for every company.','תחזית ללא התרעה לכל חברה.'),
    central:t('Warn if the median change in quarterly operating margin from model C is below −0.5 percentage points.','מתריעים אם חציון השינוי בשיעור הרווח התפעולי הרבעוני במודל ג נמוך ממינוס חצי נקודת אחוז.'),
    market:t('A third-quarter decline or a decline in the peer median issues a warning. Missing industry evidence keeps the quarterly call.','שחיקה ברבעון השלישי או בחציון הענף גוררת התרעה. כאשר אין נתוני ענף נשמרת תחזית הרבעון.'),
    prior:t('The combined rule without the industry test. This exactly duplicates removing industry-only warnings.','הכלל המשולב ללא בדיקת הענף. התוצאה זהה בדיוק לביטול התרעות ענפיות בלבד.'),
    arload:t('A higher ratio of net current receivables to sales for nine months.','עלייה ביחס שבין חובות לקוחות שוטפים נטו להכנסות של תשעה חודשים.'),
    absorption:t('Higher cash absorption by receivables relative to nine-month sales.','גידול בספיגת מזומן בחובות לקוחות ביחס להכנסות של תשעה חודשים.'),
    overhead:t('Higher selling, general and administrative expenses relative to third-quarter revenue.','עלייה בהוצאות מכירה, הנהלה וכלליות ביחס להכנסות ברבעון השלישי.'),
    gross:t('A lower third-quarter gross margin.','ירידה בשיעור הרווח הגולמי ברבעון השלישי.'),
    remaining:t('A drop in the value of remaining performance obligations.','ירידה בערך מחויבויות הביצוע שנותרו.'),
    debtgap:t('Current portion of long-term debt exceeds cash and equivalents.','החלויות השוטפות של החוב לטווח ארוך עולות על המזומנים ושווי המזומנים.'),
    creditgap:t('Current portion of long-term debt exceeds cash plus reported unused credit. Actual borrowing ability remains uncertain.','החלויות השוטפות של החוב לטווח ארוך עולות על המזומן והאשראי הלא מנוצל שדווח. לא ברור כמה אפשר למשוך בפועל.'),
    last:t('Flag failure when the last annual result was nonpositive.','צופים כשל כאשר התוצאה השנתית האחרונה אינה חיובית.'),
    both:t('Flag failure if either of the last two annual results was nonpositive.','צופים כשל אם לפחות אחת משתי התוצאות השנתיות האחרונות לא הייתה חיובית.')
  };
  return topics[key]||'';
};
function dualPlot(r){
  const tag=tr(locations[r.sample]);
  const series=(a,b,key) => {
    const p=rate(a,b);
    const width=val(p)?p:0;
    return `<div class="series">
      <span class="sr">${label(key==='method'?r.method:r.ref,r.sample)}</span>
      <div class="track" aria-hidden="true"><i class="${key}" style="width:${width}%"></i></div>
      <span>${frac(a,b)} · <b>${pct(p)}</b></span></div>`;
  };
  const line=(title,a,b,total) => `<div class="metric"><h3>${title}</h3>
    ${series(a,total,'ref')}${series(b,total,'method')}</div>`;
  if (!r||!+r.n) return `<div class="block">${t('No graded overlap.','אין תוצאות משותפות לבדיקה.')}</div>`;
  return `<figure class="block inverse">
    <figcaption><h2 class="figtitle">${tag}</h2>
    <div class="note">${fmt(r.n)} ${t('matched decisions · each bar runs from 0 to 100%','החלטות משותפות · כל עמודה נעה בין 0 ל־100%')}</div></figcaption>
    <div class="legend" aria-hidden="true"><span><i class="ref"></i>${label(r.ref,r.sample)}</span>
    <span><i class="method"></i>${label(r.method,r.sample)}</span></div>
    ${line(t('False alarms among non-events','התרעות שווא במקרים ללא שחיקה'),r.ref_fp,r.fp,+r.fp + +r.tn)}
    ${line(t('Severe declines detected','מקרי שחיקה חמורה שזוהו'),r.ref_hit_severe,r.hit_severe,r.severe)}
    ${line(t('Overall accuracy','דיוק מכלל ההחלטות'),r.ref_correct,r.correct,r.n)}
    </figure>`;
}
function inspect(which,what,cls='light',r=pair()){
  return action('inspect',what,cls,` data-filter="${which}" data-method="${r.method}" data-ref="${r.ref}" data-sample="${r.sample}"`);
}
function switchStats(r) {
  const entries = [
    [r.removed,t('False alarms cleared','התרעות שווא שבוטלו'),'gain'],
    [r.added,t('False alarms added','התרעות שווא שנוספו'),'loss'],
    [r.gained,t('New declines caught','מקרי שחיקה נוספים שזוהו'),'gain'],
    [r.lost,t('Declines no longer caught','מקרי שחיקה שכעת הוחמצו'),'loss']
  ];
  return `<div class="switch">${entries.map(([n,k,c])=>`<div><b class="${+n?c:''}">${fmt(n)}</b><span>${k}</span></div>`).join('')}</div>`;
}
function snapshot(r){
  return `<div class="stack">
    <h2>${tr(locations[r.sample])}</h2>
    <p>${baseDescription(r.sample)}</p>
    ${switchStats(r)}
    <p>${t('Severe cases gained','מקרים חמורים נוספים שזוהו')} <b>${fmt(r.severe_gained)}</b> · ${t('Severe cases lost','מקרים חמורים שכעת הוחמצו')} <b>${fmt(r.severe_lost)}</b></p>
    <div class="actions">${inspect('changed',t('Changed calls','התרעות שהשתנו'),'light',r)}${inspect('severe_lost',t('Lost severe case','מקרה חמור שהוחמץ'),'light',r)}</div>
    </div>`;
}
function overview(){
  const us=pair('safe','base','US'),br=pair('safe','base','BR');
  return `<div class="hero"><div>
    <div class="kicker">${t('Financial early warning · 15/12/2026','התרעה פיננסית מוקדמת · 15/12/2026')}</div>
    <h1 tabindex="-1">${t('Which warnings can we safely clear?','אילו התרעות אפשר לבטל בבטחה?')}</h1>
    <p class="deck">${t('Three strong quarters cleared','שלושה רבעונים חזקים ביטלו')} <b>${fmt(us.removed)} ${t('false alarms','התרעות שווא')}</b> ${t('in the US replay. They also erased','בבדיקה החוזרת בארה״ב. הם גם מחקו')} <b>${fmt(us.lost)} ${t('correct warnings','התרעות נכונות')}</b>.</p>
    <p>${t('Kronos went from operating profit to loss after the rule cleared its warning. Keep v6 unchanged. No rule has met the requirements for reliable 75% accuracy.','קרונוס עברה מרווח תפעולי להפסד לאחר שהכלל ביטל את ההתרעה לגביה. מודל v6 נשאר ללא שינוי. אף כלל לא עמד בדרישות לדיוק מהימן של 75%.')}</p>
    <div class="actions">${action('compare-us',t('Compare the warnings','השוואת ההתרעות'))}
      ${link('cases',t('Investigate companies','תחקירי חברות'),'button light')}</div>
    </div>${dualPlot(us)}</div>
    ${findings('overview')}
    ${card(t('What changed in each market?','מה השתנה בכל שוק?'),
      `<p>${clearance()}</p><div class="two">${snapshot(us)}${snapshot(br)}</div>
       ${note(t('A severe event is a decline of more than 0.5 percentage points in annual operating margin that also takes the business from operating profit to loss. Every such event is already included in declines.','מקרה חמור הוא ירידה של יותר מחצי נקודת אחוז בשיעור הרווח התפעולי השנתי, המלווה במעבר מרווח תפעולי להפסד. המקרים החמורים כלולים במניין מקרי השחיקה.'))}`)}
    ${industryPanel()}
    <div class="two">${dualPlot(br)}<div class="block">
      <h2>${t('Three separate decisions','שלוש החלטות נפרדות')}</h2>
      ${[
        ['warning',t('A · Would a warning come in time?','א · האם נקבל התרעה בזמן?'),t('Review the risk of deterioration in the next full financial year.','בדיקת הסיכון לשחיקה בשנת הכספים המלאה הבאה.')],
        ['quality',t('B · Can the business sustain a recovery?','ב · האם ההתאוששות יכולה להימשך?'),t('Test operating profit and cash after capital spending over two years.','בחינת הרווח התפעולי והמזומן אחרי השקעות הון במשך שנתיים.')],
        ['growth',t('C · How much could earnings change?','ג · בכמה עשויים הרווחים להשתנות?'),t('Compare forecast errors for sales, margins and profits.','השוואת שגיאות התחזית בהכנסות, בשולי הרווח וברווחים.')]
      ].map(([k,title,body])=>`<div>${link(k,title,'big')}${note(body)}</div>`).join('')}
    </div></div>`;
}
function compareTable(){
  const cohort = models();
  const rows = cohort.map(k=>pair(k)).filter(Boolean);
  const header=[t('Method','שיטה'), t('Graded','נבדקו'), t('Correct','נכונות'),
    t('Reference hits','נכונות בייחוס'), t('Accuracy','דיוק'), t('Change in pp','שינוי בנק׳ אחוז'),
    t('95% range in pp','טווח 95% בנק׳ אחוז'), t('False alarms','התרעות שווא'),
    t('Severe caught','זיהוי חמור'),t('Missed','החמצות'),t('Precision','דיוק ההתרעות'),
    t('Recall','שיעור זיהוי'),t('Balanced','דיוק מאוזן'),t('Calls issued','תחזיות שניתנו')];
  return card(t('Improvement on matched decisions','שינוי בתוצאות על אותן החלטות'),
    `<p>${t('Select a method in the first column to examine its trade-offs. Each row compares that method with','בחירה בשיטה בעמודה הראשונה מציגה מה הרווחנו ומה הפסדנו. כל שורה משווה את השיטה מול')} <b>${label(state.ref)}</b> ${t('on the decisions both could make and grade. Sample sizes can differ.','בהחלטות שלשתיהן היו תחזית ותוצאה זמינה. גודל המדגם עשוי להשתנות.')}</p>
    ${titles(t('Matched method comparisons','השוואת שיטות באותו מדגם'),header,rows.map(r=>[
      r.method===state.ref?`${label(r.method)}<small>${t('Reference','ייחוס')}</small>`:action('select',label(r.method),'',` data-method="${r.method}"`),
      fmt(r.n),fmt(r.correct),fmt(r.method===state.ref?r.correct:r.ref_correct),pct(r.accuracy),
      r.method===state.ref?'—':fmt(r.delta,2,true),r.method===state.ref?'—':rng(r.delta_lo,r.delta_hi,''),
      fmt(r.fp),frac(r.hit_severe,r.severe),fmt(r.fn),pct(r.precision),pct(r.recall),pct(r.balanced),frac(r.issued,r.attempts)
    ]),rows.findIndex(r=>r.method===state.method))}
    ${note(t('Two exact duplicates appear once each. Removing industry-only alerts reproduces the rule before adding industry. Requiring two quarterly declines reproduces the median margin warning from model C.','שתי כפילויות מדויקות מוצגות פעם אחת כל אחת. ביטול התרעות ענפיות בלבד זהה לכלל מלפני הוספת הענף. הדרישה לשני רבעונים עם שחיקה זהה להתרעת חציון השינוי בשולי הרווח במודל ג.'))}
    ${note(t('Scroll across for all metrics. The change is the difference in accuracy in percentage points. The last column counts calls before matching, including cases with unknown outcomes.','גלילה לרוחב מציגה את כל המדדים. השינוי הוא ההפרש בדיוק בנקודות אחוז. העמודה האחרונה מונה את כל התחזיות לפני ההתאמה, כולל מקרים שבהם התוצאה חסרה.'))}`);
}
function warningResult(){
  const r=pair();
  const available=!!(r&&+r.n);
  const intro=`<div class="two">
    <div><h2 class="subtitle">${label(state.method)}</h2><p>${description(state.method)}</p></div>
    <div><h2 class="subtitle">${t('Reference','ייחוס')} · ${label(state.ref)}</h2><p>${description(state.ref)}</p></div></div>`;
  const report = available ? `<div class="two">
    ${dualPlot(r)}
    <div class="block"><h2>${t('Changes in warnings','שינויים בהתרעות')}</h2>
    ${switchStats(r)}
    <p>${t('Severe detections gained','זיהויים חמורים שנוספו')} <b>${fmt(r.severe_gained)}</b> · ${t('Lost','אבדו')} <b>${fmt(r.severe_lost)}</b></p>
    <div class="actions">${inspect('changed',t('Review changes','בדיקת השינויים'),'')}
      ${inspect('paired',t('All graded pairs','כל הזוגות שנבדקו'))}</div>
    ${note(t('A false alarm means the specified decline did not occur. Other risks may have materialized.','התרעת שווא פירושה שהשחיקה שהוגדרה לא התרחשה. ייתכן שסיכונים אחרים התממשו.'))}</div></div>
    ${card(t('How dependable is this difference?','עד כמה ההפרש מהימן?'),
      `${stats([[t('Accuracy','דיוק'),pct(r.accuracy)],[t('95% range','טווח 95%'),rng(r.lo,r.hi)],
      [t('Wilson lower bound','גבול וילסון תחתון'),pct(r.wilson)],[t('Accuracy change','שינוי בדיוק'),pp(r.delta)],
      [t('95% change range in pp','טווח 95% לשינוי בנק׳ אחוז'),rng(r.delta_lo,r.delta_hi,'')],[t('Unresolved pairs','זוגות ללא תוצאה'),fmt(r.unresolved)]])}
      ${details(t('Ranges for detection and false alarms','טווחים לזיהוי ולהתרעות שווא'),`<div class="stack">
        ${stats([[t('Severe recall','שיעור זיהוי חמור'),pct(r.severe_recall)],[t('95% range','טווח 95%'),rng(r.severe_lo,r.severe_hi)],
         [t('Severe change in pp','שינוי בזיהוי חמור בנק׳ אחוז'),rng(r.severe_delta_lo,r.severe_delta_hi,'')],
         [t('Recall change in pp','שינוי בזיהוי בנק׳ אחוז'),rng(r.recall_delta_lo,r.recall_delta_hi,'')],
         [t('False-alarm rate change in pp','שינוי בשיעור התרעות שווא בנק׳ אחוז'),rng(r.fpr_delta_lo,r.fpr_delta_hi,'')]])}
         ${val(r.family_lo)?note(t('After adjustment for four comparisons, the accuracy change range in percentage points is','לאחר תיקון לארבע השוואות, טווח השינוי בדיוק בנקודות אחוז הוא')+' '+rng(r.family_lo,r.family_hi,'')):''}
      </div>`)}
      <p>${t('Resampling entire groups and years allows for common shocks. With few years, these ranges are descriptive. The Wilson calculation assumes independence and cannot validate a historical trial.','הדגימה החוזרת של קבוצות ושנים שלמות מתחשבת בזעזועים משותפים. בשל מיעוט השנים הטווחים תיאוריים בלבד. חישוב וילסון מניח תצפיות בלתי תלויות ואינו מאמת בדיקה היסטורית.')}</p>
      ${stats([[t('Correct alerts','התרעות נכונות'),fmt(r.tp)],[t('Correct quiet calls','תחזיות שקטות נכונות'),fmt(r.tn)],
        [t('Missed declines','מקרי שחיקה שהוחמצו'),fmt(r.fn)],[t('False alarms','התרעות שווא'),fmt(r.fp)],
        [t('To a quarterly sign','עד לסימן רבעוני'),days(r.first_days)],[t('To annual filing','עד לדוח השנתי'),days(r.lead)]])}
      ${stats([[t('Issuers','חברות'),fmt(r.issuers)],[t('Groups','קבוצות'),fmt(r.groups)],[t('Years','שנים'),fmt(r.years)],
        [t('Quarterly signs located','סימנים רבעוניים שאותרו'),frac(r.first_n,r.tp)],
        [t('Complete quarterly records','תיעוד רבעוני מלא'),frac(r.timed_complete,r.tp)]])}
      ${note(t('Timing shows median calendar days after the December decision among correct alerts with known dates. The quarterly clock stops at the first located decline in quarters 1–3 of the target year. Neither clock measures an advantage over market knowledge.','מוצג חציון הימים הקלנדריים מההחלטה בדצמבר בקרב התרעות נכונות עם תאריכים ידועים. המדידה הרבעונית מסתיימת בשחיקה הראשונה שאותרה בשלושת הרבעונים הראשונים של שנת היעד. שני הנתונים אינם מודדים יתרון ביחס למידע שהיה בשוק.'))}`)}
    ` : `<div class="well">${t('No graded decisions overlap for these methods. Choose another reference or method.','אין תוצאות משותפות לשיטות אלו. אפשר לבחור שיטה אחרת או ייחוס אחר.')}</div>`;
  return `${intro}${report}${available?years(r):''}${diagnostics()}${compareTable()}${findings('warning')}`;
}
function warning(){
  return `${ph(t('A · Financial early warning','א · התרעה פיננסית מוקדמת'),
    t('Will operating margin fall by more than half a percentage point in the next full year? Test each method against the same evidence.','האם שיעור הרווח התפעולי ירד ביותר מחצי נקודת אחוז בשנה המלאה הבאה? כאן אפשר להשוות כל שיטה לנתוני ייחוס זהים.'))}
  <div class="filters">${selectSample()}${choose('method',t('Method under test','שיטה נבדקת'),methods(models().filter(m=>m!==state.ref)),state.method)}
    ${choose('ref',t('Compare with','השוואה אל'),methods(),state.ref)}</div>
  <div class="stack" id="results">${warningResult()}</div>`;
}

const pageSize=10;
const idOf = r=>[r.sample,r.id,r.year].join('|');
const current = () => ledger.filter(r=>forSample(r));
const normalize = x=>String(x).toLowerCase().normalize('NFD').replace(/\p{Diacritic}/gu,'');
function intersect(r,filter=state.filter,method=state.method,ref=state.ref) {
  const a=r[method],b=r[ref],y=r.actual;
  const paired=known(a)&&known(b)&&known(y);
  switch(filter){
    case 'all':return true;
    case 'paired':return paired;
    case 'changed':return known(a)&&known(b)&&a!==b;
    case 'gained':return paired&&a==='1'&&b==='0'&&y==='1';
    case 'lost':return paired&&a==='0'&&b==='1'&&y==='1';
    case 'severe_gained':return r.severe==='1'&&intersect(r,'gained',method,ref);
    case 'severe_lost':return r.severe==='1'&&intersect(r,'lost',method,ref);
    case 'removed':return paired&&a==='0'&&b==='1'&&y==='0';
    case 'added':return paired&&a==='1'&&b==='0'&&y==='0';
    case 'flagged':return a==='1';
    case 'tp':return a==='1'&&y==='1';
    case 'fp':return a==='1'&&y==='0';
    case 'fn':return a==='0'&&y==='1';
    case 'severe':return r.severe==='1';
    case 'missed':return a==='0'&&r.severe==='1';
    case 'missing':return !known(y);
    case 'silent':return !known(a);
    default:return false;
  }
}
function filterRecords(records){
  const search=normalize(state.query.trim());
  return records.filter(r=>
    (!state.year||r.year===state.year)&&(!state.sector||r.sector===state.sector)&&
    (!search||normalize(r.name+' '+r.id).includes(search))&&intersect(r));
}
const alertName = call => !known(call)?t('No call','אין תחזית'):call==='1'?t('Warning','התרעה'):t('Quiet','ללא התרעה');
const verdict = r => !known(r.actual) ? badge(t('Unknown','לא ידוע')) :
  r.severe==='1'?badge(t('Severe decline','שחיקה חמורה'),'alert'):
  r.actual==='1'?badge(t('Decline','שחיקה'),'alert'):badge(t('No decline','ללא שחיקה'),'ok');
const match = (r,key) => !known(r.actual)||!known(r[key])?'—':
  r[key]==='1'?(r.actual==='1'?t('Detected','זוהה'):t('False alarm','התרעת שווא')):
  (r.actual==='1'?t('Missed','הוחמץ'):t('Correct','נכון'));
function decisionDetail(r){
  const name=t('Statement','דוח'), available=t('Filed','מועד הגשה'), m=t('Margin change','שינוי בשיעור הרווח');
  const unit=r.sample==='US'?t('USD','דולר ארה״ב'):t('BRL thousands','אלפי ריאל ברזילאי');
  const quarter=(n)=>t('Quarter ','רבעון ')+n;
  const docs = [1,2,3].map(i=>[external(r['q'+i+'_url'],quarter(i)+' '+r.year),date(r['q'+i+'_date']),pp(r['q'+i+'_pp'])]);
  const testModels=unique([state.method,state.ref,...models(r.sample)]);
  const source=t('Target annual report','דוח שנתי לשנת היעד');
  return `<div class="stack">
    ${stats([[t('Decision','החלטה'),date(r.decision)],[t('Reference','ייחוס'),alertName(r[state.ref])],
      [t('First quarterly sign','סימן רבעוני ראשון'),days(r.first_days)],[t('Annual filing','דוח שנתי'),days(r.lead)]])}
    <div class="two">
      <div class="stack"><h2 class="subtitle">${t('Published comparisons','השוואות שפורסמו')}</h2>
      ${titles(t('Inputs and outcome','נתונים ותוצאה'),[name,available,m],
        [...docs,[external(r.outcome,source),date(r.published),pp(r.delta)]],-1,false)}
      ${note(t('Industry median in the third quarter','חציון הענף ברבעון השלישי')+' '+pp(r.peer_pp)+' · '+t('Peers','חברות דומות')+' '+fmt(r.peer_n))}
      <h2 class="subtitle">${t('Annual results','תוצאות שנתיות')} · ${unit}</h2>
      ${titles(t('Annual amounts','סכומים שנתיים'),[t('Period','תקופה'),t('Revenue','הכנסות'),t('Operating profit','רווח תפעולי')],
        [[r.year,money(r.prev_sales),money(r.prev_op)],[+r.year+1,money(r.sales),money(r.op)]],-1,false)}
      ${note(t('Both columns come from the target report where available. A dash means unknown or unavailable. Dates mark filings, not necessarily the first news.',
        'שתי התקופות נלקחו מדוח היעד כאשר הוא זמין. קו מציין נתון חסר או לא זמין. התאריכים הם מועדי הגשה, וייתכן שהחדשות פורסמו קודם לכן.'))}
      </div>
      <div class="stack"><h2 class="subtitle">${t('Selected methods','שיטות שנבחרו')}</h2>
      ${titles(t('Calls for this decision','תחזיות להחלטה זו'),[t('Method','שיטה'),t('Call','תחזית'),t('Result','תוצאה')],
        testModels.slice(0,2).map(k=>[label(k),alertName(r[k]),match(r,k)]))}
      ${details(t('All methods for this company','כל השיטות לחברה זו'),
        titles(t('Other methods','שיטות נוספות'),[t('Method','שיטה'),t('Call','תחזית'),t('Result','תוצאה')],
        testModels.slice(2).map(k=>[label(k),alertName(r[k]),match(r,k)])))}
      ${note(t('Days run from the December decision until the first located qualifying quarterly decline in the target year, and separately to the annual filing.',
        'הימים נספרים מההחלטה בדצמבר עד לשחיקה הרבעונית הראשונה שאותרה בשנת היעד ועברה את הסף, ובנפרד עד להגשת הדוח השנתי.'))}
      </div>
    </div>
    ${evidence(r)}${followup(r)}
  </div>`;
}
function record(r){
  const tag=esc(idOf(r));
  return `<details class="record" data-id="${tag}"${state.open.has(idOf(r))?' open':''}><summary>
    <span class="xp-head">
      <span><bdi>${esc(r.name)}</bdi><small>${ltr(esc(r.id))} · ${sectorName(r.sector)}</small></span>
      <span>${date(r.decision)}<small>${t('Decision','החלטה')}</small></span>
      <span>${alertName(r[state.method])}<small>${match(r,state.method)}</small></span>
      <span>${verdict(r)}<small>${pp(r.delta)}</small></span>
    </span>
  </summary>${decisionDetail(r)}</details>`;
}
function decisionList(){
  const all=current(),rows=filterRecords(all);
  state.offset=Math.min(state.offset,Math.max(0,Math.floor((rows.length-1)/pageSize)*pageSize));
  const subset=rows.slice(state.offset,state.offset+pageSize);
  const text=`${frac(rows.length,all.length)} ${t('decisions match','החלטות מתאימות')}`;
  if (!subset.length) return `<div class="well"><p role="status">${text}</p><p>${t('No results. Remove a filter or try another name.','אין תוצאות. אפשר להסיר מסנן או לחפש שם אחר.')}</p>
    ${action('clear',t('Clear filters','ניקוי מסננים'),'light')}</div>`;
  return `<div class="row"><p role="status" id="count" tabindex="-1"><b>${text}</b> · ${t('Showing','מוצגות')} ${ltr(nfmt(state.offset+1)+'–'+nfmt(state.offset+subset.length))}</p>
    ${action('clear',t('Clear filters','ניקוי מסננים'),'light')}</div>
    <div class="records">${subset.map(record).join('')}</div>
    <div class="pager"><div class="actions">
      ${action('prev',t('Previous','הקודם'),'light',!state.offset?' disabled':'')}
      ${action('next',t('Next','הבא'),'light',state.offset+pageSize>=rows.length?' disabled':'')}
    </div><p class="note">${t('Page','עמוד')} ${frac(1+Math.floor(state.offset/pageSize),Math.ceil(rows.length/pageSize))}</p></div>`;
}
function decisions(){
  const years=unique(current().map(r=>r.year)).sort();
  const codes=unique(current().map(r=>r.sector)).filter(Boolean).sort();
  return `${ph(t('Follow a decision to the filings','מההחלטה אל הדוחות'),
    t('Open a company to compare the selected warnings, quarterly evidence and annual results. The changes filter includes ungraded calls. A dash never counts as a correct forecast.',
      'פתחו חברה כדי להשוות את ההתרעות שנבחרו, את נתוני הרבעונים ואת התוצאות השנתיות. מסנן השינויים כולל גם תחזיות שטרם נבדקו. נתון חסר אינו נחשב לתחזית נכונה.'))}
    <div class="filters">
      ${selectSample()}
      <label class="wide">${t('Company or identifier','שם חברה או מזהה')}<input id="query" type="search" autocomplete="off" dir="auto" value="${esc(state.query)}"></label>
      ${choose('year',t('Decision year','שנת החלטה'),[['',t('All years','כל השנים')],...years.map(y=>[y,y])],state.year)}
      ${choose('sector',t('Industry','ענף'),[['',t('All industries','כל הענפים')],...codes.map(k=>[k,sectorName(k)])],state.sector)}
      ${choose('method',t('Method under test','שיטה נבדקת'),methods(models().filter(m=>m!==state.ref)),state.method)}
      ${choose('ref',t('Compare with','השוואה אל'),methods(),state.ref)}
      ${choose('filter',t('Outcome or change','תוצאה או שינוי'),opts(states),state.filter)}
    </div>
    <div id="records">${decisionList()}</div>`;
}
function qualityView(){
  const options=quality.filter(r=>forSample(r)&&r.target===state.target&&distinct(r.method)&&distinct(r.ref));
  const rows=options.filter(r=>r.method===state.qualityMethod);
  const op=state.target==='op_failure';
  const rule=op?t('Require positive operating profit in both previous annual periods and in each of the first three separate quarters. A nonpositive result triggers a warning.',
    'נדרש רווח תפעולי חיובי בשתי השנים האחרונות ובכל אחד משלושת הרבעונים הראשונים בנפרד. תוצאה שאינה חיובית גוררת התרעה.'):
    t('Require positive operating cash flow less cash purchases of property, plant and equipment in both previous years and the latest nine months.',
      'נדרש תזרים מזומנים חיובי מפעילות שוטפת לאחר תשלום עבור רכוש קבוע, בכל אחת משתי השנים הקודמות ובתשעת החודשים האחרונים.');
  const heads=[t('Compared with','שיטת ייחוס'),t('Graded','נבדקו'),t('Correct','נכונות'),t('Reference hits','נכונות בייחוס'),
    t('Accuracy','דיוק'),t('Change in pp','שינוי בנק׳ אחוז'),t('Failures found','כשלים שזוהו'),t('False alarms','התרעות שווא'),
    t('Precision','דיוק ההתרעות'),t('Recall','שיעור זיהוי'),t('Balanced','דיוק מאוזן')];
  return `${ph(t('B · Business quality','ב · איכות העסק'),
    t('Can the company stay above zero for both of the next two full years? A zero or negative result in either year counts as failure. Both years must be observed.',
      'האם החברה תישאר מעל לאפס בכל אחת משתי השנים המלאות הבאות? אפס או תוצאה שלילית באחת השנים נחשבים לכשל. נדרשות תוצאות משתי השנים.'))}
    <div class="filters">${selectSample()}
    ${choose('target',t('Measure of durability','מדד לעמידות'),opts(outcomes).filter(([key])=>quality.some(r=>forSample(r)&&r.target===key)),state.target)}
    ${choose('qualityMethod',t('Method under test','שיטה נבדקת'),methods(unique(options.map(r=>r.method))),state.qualityMethod)}</div>
    ${card(label(state.qualityMethod),
      `<p>${state.qualityMethod==='persistent'?rule:description(state.qualityMethod)}</p>
       ${rows.length?stats([[t('Issued','ניתנו'),frac(rows[0].issued,rows[0].attempts)],[t('Graded vs last year','נבדקו מול שנה אחרונה'),fmt(rows[0].n)],
         [t('95% accuracy range','טווח דיוק 95%'),rng(rows[0].lo,rows[0].hi)],[t('Wilson lower bound','גבול וילסון תחתון'),pct(rows[0].wilson)]]):''}
       ${note(t('The estimates above use the last annual sign as reference. The 75% gates concern prospective peer forecasts only.','האומדנים לעיל משתמשים בסימן השנתי האחרון כייחוס. ספי 75% חלים רק על תחזיות עתידיות ביחס לחברות דומות.'))}
       ${rows.length?titles(t('Durability comparisons','השוואת עמידות'),heads,
        rows.map(r=>[label(r.ref),fmt(r.n),fmt(r.correct),fmt(r.ref_correct),pct(r.accuracy,2),fmt(r.delta,2,true),
          frac(r.tp,+r.tp + +r.fn),fmt(r.fp),pct(r.precision),pct(r.recall),pct(r.balanced)])):note(t('No matching observations.','אין תצפיות תואמות.'))}
       ${note(t('The tested method stays fixed. Each row uses only the decisions it shares with the reference. An early warning can be a poor guide to sustained profits.','השיטה הנבדקת קבועה. כל שורה כוללת רק החלטות המשותפות לה ולשיטת הייחוס. התרעה על שחיקה אינה מבטיחה זיהוי של קושי בשמירת הרווחיות.'))}`)}
    ${findings('quality')}
    ${card(t('What the accounts leave open','מה הדוחות משאירים פתוח'),
      `<p>${t('A profitable operation can still need new capital. Cash after purchases of fixed assets includes expansion spending and omits some other necessary investment. Check maintenance, working capital, debt service, dilution and what minority holders can actually receive.',
        'פעילות רווחית עלולה להזדקק להון חדש. מזומן אחרי רכישת רכוש קבוע כולל השקעות להרחבה ומשמיט השקעות נדרשות אחרות. כדאי לבדוק תחזוקה, הון חוזר, שירות חוב, דילול ומה שבעלי מניות המיעוט יכולים לקבל בפועל.')}</p>
       <div class="actions">${action('investors',t('Examine Buffett and Davidi cases','לתחקירי באפט ודוידי'),'light')}</div>`,'well')}`;
}
function growthView(){
  const rows=growth.filter(r=>forSample(r)&&r.metric===state.metric);
  const profit=['profit','net'].includes(state.metric);
  const unit=profit?t('The signed profit change is divided by the prior period’s positive sales. This remains defined on a loss.','השינוי ברווח, כולל הסימן, מחולק בהכנסות חיוביות בתקופת ההשוואה. כך אפשר לבחון גם הפסד.'):
    state.metric==='sales'?t('The target is the percentage change in annual sales.','היעד הוא שיעור השינוי בהכנסות השנתיות.'):
    t('The target is the difference between annual profit margins in percentage points.','היעד הוא השינוי בשיעור הרווח השנתי בנקודות אחוז.');
  return `${ph(t('C · Growth and earnings','ג · צמיחה ורווחים'),
    t('Forecast next year’s change with the median of three separate year-on-year quarterly changes. Test it against a flat forecast and three simpler readings.',
      'תחזית השינוי בשנה הבאה מבוססת על חציון השינויים בשלושת הרבעונים הראשונים לעומת הרבעונים המקבילים אשתקד. ההשוואה כוללת תחזית ללא שינוי ושלושה מדדים פשוטים יותר.'))}
    <div class="filters">${selectSample()}${choose('metric',t('Forecast target','יעד התחזית'),opts(metrics),state.metric)}</div>
    ${card(tr(metrics[state.metric]),
      `<p>${unit} ${t('Errors are in percentage points. Smaller absolute errors are better.','השגיאות מוצגות בנקודות אחוז. ככל שהשגיאה המוחלטת קטנה יותר, התחזית מדויקת יותר.')}</p>
       ${titles(t('Growth forecast errors','שגיאות תחזית הצמיחה'),
         [t('Method','שיטה'),t('Graded','נבדקו'),t('Mean absolute error','שגיאה מוחלטת ממוצעת'),
         t('95% range','טווח 95%'),t('Median absolute error','חציון השגיאה המוחלטת'),
         t('Bias','הטיה'),t('Direction correct','כיוון נכון'),t('Issued','ניתנו'),t('Error vs flat','פער שגיאה מול תחזית ללא שינוי'),t('95% gap range','טווח 95% לפער')],
         rows.map(r=>[label(r.method),fmt(r.n),fmt(r.mae,2),rng(r.lo,r.hi,'',2),fmt(r.medae,2),fmt(r.bias,2,true),pct(r.direction),frac(r.issued,r.attempts),fmt(r.vs_flat,2,true),rng(r.diff_lo,r.diff_hi,'',2)]),
         rows.findIndex(r=>r.method==='median'))}
       ${note(t('Each metric uses the same observations for all five methods. Bias is forecast less actual. A positive error gap favors the flat forecast. Direction distinguishes gains, losses and exact zero.',
       'בכל מדד נבדקות אותן תצפיות בכל חמש השיטות. ההטיה היא התחזית פחות התוצאה בפועל. פער שגיאה חיובי מצביע על יתרון לתחזית ללא שינוי. בדיקת הכיוון מבחינה בין עלייה, ירידה ואפס בדיוק.'))}`)}
    ${findings('growth')}
    ${note(t('A direction-only alert cannot supply a numerical forecast for revenue or earnings. Reported growth can include acquisitions, disposals and currency movements.',
      'מהתרעה על כיוון בלבד אי אפשר להסיק תחזית מספרית להכנסות או לרווחים. הצמיחה המדווחת עשויה לכלול רכישות, מכירות של פעילויות ושינויים בשערי חליפין.'))}`;
}

function years(r){
  const rows=tables.year.filter(v=>forSample(v)&&v.method===r.method&&v.ref===r.ref);
  const range=`<p>${t('If every ungraded disagreement resolved against or in favor of this method, the change in accuracy including unknown pairs could range as follows.',
    'אם כל המחלוקות שטרם נבדקו היו מוכרעות לרעת השיטה או לטובתה, השינוי האפשרי בדיוק לאחר הכללת הזוגות החסרים היה בטווח הבא.')}</p>${stats([
      [t('Unknown disagreements','מחלוקות ללא תוצאה'),fmt(r.unknown_switches)],
      [t('Lower change','שינוי מזערי'),pp(r.worst)],[t('Upper change','שינוי מרבי'),pp(r.best)]])}`;
  if (!rows.length) return card(t('Unresolved outcomes','תוצאות חסרות'),range);
  return card(t('Does the change persist across years?','האם השינוי נשמר לאורך השנים?'),
    `${titles(t('Performance by year','תוצאות לפי שנה'),
      [t('Decision year','שנת החלטה'),t('Graded','נבדקו'),t('Accuracy','דיוק'),t('Change in pp','שינוי בנק׳ אחוז'),
        t('Cleared','בוטלו'),t('Added','נוספו'),t('Severe gained','חמורים שנוספו לזיהוי'),t('Severe lost','חמורים שהוחמצו')],
      rows.map(y=>[esc(y.year),fmt(y.n),pct(y.accuracy),fmt(y.delta,2,true),fmt(y.removed),fmt(y.added),fmt(y.severe_gained),fmt(y.severe_lost)]),-1,false)}
      ${note(t('Cleared and added count false alarms. A severe case can be lost even when the total detected stays constant.','הביטולים והתוספות נוגעים להתרעות שווא. ייתכן שמקרה חמור הוחמץ גם כאשר מספר המקרים שזוהו לא השתנה.'))}
      ${range}`);
}
function evidence(r){
  const columns=[['q1',t('First quarter','רבעון ראשון')],['q2',t('Second quarter','רבעון שני')],
    ['q3',t('Third quarter','רבעון שלישי')],['nine',label('nine')],['annual',label('annual')]];
  const seasonal=t('Quarterly and annual comparisons','השוואות רבעוניות ושנתיות');
  const clearanceTable=titles(seasonal,
    [t('Period','תקופה'),t('Sales growth','צמיחת הכנסות'),t('Operating margin','שיעור רווח תפעולי'),t('Margin change','שינוי בשיעור הרווח')],
    columns.map(([key,name])=>[external(r[key+'_url'],name),pct(r[key+'_sales'],2),pct(r[key+'_margin'],2),pp(r[key+'_pp'])]));
  const personal=`<p>${r.proof==='1'?t('All three quarters met the sales and margin conditions.','כל שלושת הרבעונים עמדו בתנאי ההכנסות והרווחיות.'):
    t('At least one condition failed or was unavailable.','תנאי אחד לפחות לא התקיים או לא היה ניתן לבדיקה.')}</p>`;
  const peer=`${note(t('Last peer filing','דוח אחרון של חברות דומות')+' '+date(r.peer_date)+' · '+
    t('Median sales growth','חציון צמיחת ההכנסות')+' '+pct(r.peer_sales,2))}`;
  const forecasts=titles(t('Median change forecasts','תחזיות לשינוי לפי החציון'),
    [t('Measure','מדד'),t('Median forecast','תחזית החציון'),t('Third quarter','רבעון שלישי'),t('Nine months','תשעה חודשים'),t('Annual','שנתי'),t('Actual','בפועל')],
    Object.keys(metrics).map(k=>[tr(metrics[k]),...['median','q3','nine','annual','out'].map(p=>{const value=p==='out'?r['out_'+k]:r['c_'+k+'_'+p];return k.endsWith('margin')?pp(value):pct(value,2);})]));
  const forecastNote=note(t('Revenue growth and changes in profits relative to prior sales are percentages. Changes in margins are in percentage points.',
    'צמיחת ההכנסות והשינויים ברווח ביחס להכנסות קודמות מוצגים באחוזים. השינויים בשולי הרווח נמדדים בנקודות אחוז.'));
  return details(t('Quarterly evidence and growth forecasts','נתוני הרבעונים ותחזיות הצמיחה'),
    `<div class="stack">${clearanceTable}${personal}${peer}${forecasts}${forecastNote}</div>`);
}
function cases(){
  const cards=data.cards[state.group];
  const origin=Object.keys(data.cards).filter(k=>data.cards[k].length);
  const chosen=cards.filter((r,i)=>!state.caseFilter||i===+state.caseFilter);
  return `${ph(t('Why similar warnings diverge','מדוע התרעות דומות מסתיימות אחרת'),
    t('Start with the information available at the time. Compare the next disclosure with a competing explanation. Selected investigations carry no predictive accuracy credit.',
      'מתחילים במה שהיה ידוע בזמן אמת ומשווים את הדיווח הבא להסבר מתחרה. תחקירים נבחרים אלה אינם נכללים בחישוב דיוק התחזית.'))}
    <div class="filters">${choose('group',t('Investigation','תחום התחקיר'),origin.map(k=>[k,tr(groups[k])]),state.group)}
     ${choose('caseFilter',t('Company','חברה'),[['',t('All companies','כל החברות')],...cards.map((r,i)=>[String(i),esc(r.name)])],state.caseFilter)}</div>
    ${findings('cases')}
    <div class="two stories">${chosen.map(card=>{
      const c=card[state.lang];
      return `<article class="story"><h2><bdi>${esc(card.name)}</bdi></h2><h3>${esc(c.title)}</h3>
        ${[['clue',t('What was visible','מה כבר היה גלוי')],['outcome',t('What happened','מה קרה בפועל')],['decision',t('Investment implication','משמעות למשקיעים')]].map(([k,v])=>`<div><h4>${v}</h4><p>${esc(c[k])}</p></div>`).join('')}
        <div class="sources">${card.sources.map(s=>external(s.url,esc(s[state.lang]))).join('')}</div>
       </article>`;
    }).join('')}</div>
    ${note(t('Source links open in a new tab and require an internet connection. Original languages and company names are preserved.','קישורים למקורות נפתחים בכרטיסייה חדשה ודורשים חיבור לאינטרנט. שמות החברות והמסמכים במקור נשמרו.'))}`;
}
function costResult(){
  const r=pair('safe','base',state.sample);
  if (!r||!+r.n) return '';
  const saved=+r.removed - +r.added, missed=+r.lost - +r.gained;
  const ratio=state.assumption;
  const breakEven=missed>0&&saved>=0?fmt(saved/missed,2):'—';
  const indicator=ratio==='' ? t('Enter your own cost assumption to see the implied change.','הזינו הנחת עלות משלכם כדי לראות את השינוי המשתמע.'):
    !val(ratio)||Number(ratio)<0||!Number.isFinite(missed*Number(ratio))?
      t('Use a finite nonnegative number.','יש להזין מספר סופי שאינו שלילי.'):
    t('Change in total error cost','שינוי בעלות הטעויות הכוללת')+' '+fmt(missed*Number(ratio)-saved,2,true)+' '+t('false-alarm units. Negative values indicate savings.','ביחידות של עלות התרעת שווא. ערך שלילי מציין חיסכון.');
  return `${stats([[t('Fewer false alarms','הפחתת התרעות שווא'),fmt(saved)],
    [t('Extra missed declines','החמצות נוספות'),fmt(missed)],[t('Break-even ratio','יחס איזון'),breakEven]])}
    <p role="status">${indicator}</p>`;
}
function investment(){
  const prices=returns.filter(r=>val(r.net));
  const avg=prices.length?prices.reduce((s,r)=>s+Number(r.net),0)/prices.length:'';
  const ticker = row => ltr(esc(row.entry_ticker===row.exit_ticker?row.entry_ticker:row.entry_ticker+' → '+row.exit_ticker));
  const basis = row => {
    if(row.basis==='unresolved')return t('Unresolved','אין תוצאה');
    if(row.basis==='merger_scale_reversed')return t('Original share basis restored','שחזור מחיר למניה המקורית');
    if(row.basis==='historical_unadjusted')return t('Unadjusted history','סדרה ללא התאמות');
    if((row.basis||'').startsWith('cash_merger_'))return t('Cash merger','מיזוג במזומן')+' '+date(row.basis.slice(-10));
    return t('Adjusted prices','מחירים מתואמים');
  };
  const rows=returns.map(r=>[
    `<bdi>${esc(r.name)}</bdi><small>${ticker(r)} · ${esc(r.year)}</small>`,
    date(r.entry),date(r.exit),pct(r.gross,2),pct(r.net,2),basis(r),
    !known(r.actual)?'—':r.actual==='1'?t('Decline','שחיקה'):t('No decline','ללא שחיקה'),
    [r.price_url?external(r.price_url,t('Price','מחיר')):'',r.div_url&&r.div_url!==r.price_url?external(r.div_url,t('Additional evidence','מקור נוסף')):'',r.filing?external(r.filing,t('Filing','דוח')):''].filter(Boolean).join(' · ')||'—'
  ]);
  return `${ph(t('What would a cleared warning cost?','מה עלות הביטול של התרעה?'),
    t('Compare the three-quarter check with the combined rule. First count the errors. Then examine the separate historical decision to invest one dollar or hold cash.',
      'משווים את בדיקת שלושת הרבעונים לכלל המשולב. תחילה סופרים את הטעויות, ואז בוחנים בנפרד את ההחלטה ההיסטורית להשקיע דולר אחד או להחזיק מזומן.'))}
    ${card(t('Cost of a missed decline','עלות של החמצת שחיקה'),`<p>${t('One false alarm costs one unit. How many units would a missed decline cost? All declines have the same cost in this illustration. The break-even ratio divides false alarms avoided by extra missed declines.',
      'עלות התרעת שווא אחת היא יחידה אחת. כמה יחידות עולה החמצת שחיקה? בהמחשה זו העלות זהה לכל מקרי השחיקה. יחס האיזון מחלק את מספר התרעות השווא שנמנעו במספר ההחמצות הנוספות.')}</p>
      <div class="tools">${selectSample()}<label>${t('Assumed cost per miss','עלות משוערת להחמצה')}
        <input type="number" id="assumption" step="any" min="0" inputmode="decimal" dir="ltr" value="${esc(state.assumption)}"></label>
        ${action('reset-cost',t('Clear assumption','ניקוי ההנחה'),'light')}</div>
      <div class="stack" id="cost">${costResult()}</div>`)}
    ${card(t('US investments after canceled warnings','השקעות בארה״ב לאחר ביטול התרעות'),
      `<p>${t('The illustration uses the first regular opening after 12 December and the last regular close of the next year. It compares one US dollar invested in a share with cash yielding zero. Net returns deduct 0.10% at each end. Adjusted prices reflect splits and reinvested distributions. A cash merger replaces the closing price with cash consideration.',
        'ההמחשה משתמשת בפתיחת המסחר הרגיל הראשונה אחרי 12 בדצמבר ובנעילה הרגילה האחרונה בשנה הבאה. דולר אחד שהושקע במניה מושווה למזומן ללא ריבית. התשואה נטו כוללת עלות של 0.10% בכל צד. מחירים מתואמים משקפים פיצולים והשקעה מחדש של חלוקות. במיזוג במזומן התמורה מחליפה את מחיר הנעילה.')}</p>
      ${stats([[t('Measured returns','תשואות שנמדדו'),frac(prices.length,returns.length)],
        [t('Mean net return','תשואה נטו ממוצעת'),pct(avg,2)],
        [t('Cash did better','מזומן הניב יותר'),frac(prices.filter(r=>+r.net<0).length,prices.length)]])}
      ${note(t('Each measured decision receives equal weight. Holding periods overlap, and missing data stay missing. This comparison cannot establish portfolio performance or trading profits.',
        'כל החלטה שנמדדה מקבלת משקל זהה. תקופות ההחזקה חופפות, ונתונים חסרים נשארים חסרים. ההשוואה אינה מבססת ביצועים של תיק השקעות או רווחי מסחר.'))}
      ${rows.length?titles(t('Investment decisions','החלטות השקעה'),[t('Company','חברה'),t('Entry','כניסה'),t('End of period','סוף התקופה'),t('Gross','ברוטו'),t('Net','נטו'),t('Price basis','בסיס המחיר'),t('Outcome','תוצאה'),t('Sources','מקורות')],rows):''}`)}
    ${findings('investment')}`;
}
function methodology(){
  const heading=t('How to read the evidence','איך לקרוא את הראיות');
  const gloss=[
    [t('Accuracy','דיוק'),t('Correct warnings and correct quiet calls divided by all graded calls.','מספר ההתרעות הנכונות והתחזיות הנכונות ללא התרעה חלקי כלל התחזיות שנבדקו.')],
    [t('Precision','דיוק ההתרעות'),t('Declines among all graded warnings.','שיעור מקרי השחיקה מבין ההתרעות שנבדקו.')],
    [t('Recall','שיעור זיהוי'),t('Warnings among all actual declines with a call. Severe recall uses only qualifying transitions from profit to loss.','שיעור ההתרעות מבין כל מקרי השחיקה שעבורם הייתה תחזית. שיעור הזיהוי החמור נמדד רק במעברים מרווח להפסד שעברו את סף השחיקה.')],
    [t('Balanced accuracy','דיוק מאוזן'),t('The average of recall and the share of non-events correctly left quiet.','ממוצע שיעור הזיהוי ושיעור התחזיות הנכונות ללא התרעה בקרב מקרים ללא שחיקה.')],
    [t('Coverage','כיסוי'),t('Issued calls divided by attempts. A method can abstain. Missing outcomes are never successful calls.','מספר התחזיות שניתנו חלקי כלל הניסיונות. שיטה יכולה להימנע מתחזית. תוצאה חסרה לעולם אינה נחשבת להצלחה.')],
    [t('Unknowns','נתונים חסרים'),t('A dash means no usable value or a ratio with no valid denominator. Zero means an observed count or value of zero.','קו מסמן נתון שאינו זמין או מכנה שאינו מוגדר. אפס משקף ערך שנמדד או ספירה בפועל.')]
  ];
  const files=[
    ['request.md',t('Original question','השאלה המקורית')],['protocol.md',t('Frozen protocol','שיטה שהוקפאה מראש')],
    ['predictions.csv',t('Frozen calls','תחזיות שהוקפאו')],['ledger.csv',t('Graded decisions','פירוט החלטות')],
    ['summary.csv',t('All methods','כל השיטות')],['pairs.csv',t('Paired results','השוואות בזוגות')],
    ['quality.csv',t('Business quality','איכות העסק')],['growth.csv',t('Forecast errors','שגיאות תחזית')],
    ['returns.csv',t('Investment calculations','חישובי השקעות')],['fits.json',t('Statistical fits','מקדמי המודלים')],
    ['investigations.md',t('Company evidence','ראיות מהחברות')],['finance/README.md',t('Financial analysis','ניתוח פיננסי')],
    ['investors/README.md',t('Owner economics','ניתוח לבעלי המניות')],['reproduction.md',t('Reproduction','שחזור')],
    ['growth_tail.csv',t('Extreme errors','טעויות קיצוניות')],['paths.csv',t('Quarterly patterns','דפוסי רבעונים')],
    ['cvm_sensitivity.csv',t('Brazilian original filings','דיווחי מקור מברזיל')],['severe_review.csv',t('Severe misses','החמצות חמורות')],
    ['README.md',t('Research notes','מסמכי המחקר')],['qa/README.md',t('Independent review','בדיקה עצמאית')]
  ];
  return `${ph(heading,t('Decisions were reconstructed for the end of 12 December. Nine months were public. The target was the next full financial year compared with the year under way.','ההחלטות שוחזרו לסוף 12 בדצמבר. תוצאות תשעת החודשים הראשונים היו פומביות. היעד היה שנת הכספים המלאה הבאה לעומת השנה השוטפת.'))}
    ${card(t('The validation gates stay in place','תנאי האימות נשארו בתוקף'),`<p>${t('Eligible current-model observations must number at least 30 distinct cases. Both the direction match rate and its 95% Wilson lower bound must reach 75%. Every original safeguard and custody rule still applies. This historical review contributes zero eligible cases.',
      'נדרשות לפחות 30 תצפיות ייחודיות וכשירות של המודל הנוכחי. שיעור ההתאמה בכיוון וגבול וילסון התחתון ברמת סמך של 95% חייבים שניהם להגיע ל־75%. כל כללי האימות ושמירת הראיות המקוריים נותרו בתוקף. המחקר ההיסטורי הזה אינו מוסיף אף תצפית כשירה.')}</p>`,'well')}
    <div class="two">
      ${card(t('United States · 2020–2024','ארה״ב · 2020–2024'),`<p>${baseDescription('US')}</p>
        <p>${t('The same 781 attempts were already exposed. The forecast on record for v6 concerns performance against peers. For this experiment its negative direction serves as an absolute warning. Both the v6 and third-quarter calls must be available.',
          'תוצאות 781 הניסיונות כבר נחשפו. תחזית v6 המקורית עוסקת בביצועים מול חברות דומות. בניסוי זה הכיוון השלילי שלה משמש כהתרעה מוחלטת. נדרשות גם תחזית v6 וגם תחזית לרבעון השלישי.')}</p>`)}
      ${card(t('Brazil · 2017–2020','ברזיל · 2017–2020'),`<p>${baseDescription('BR')}</p>
        <p>${t('Use original consolidated reports, a calendar year and peers from the historical filings. The Brazilian subtotal before finance and taxes can include income from associates. Original versions and some late outcomes are missing. Keep the two countries separate.',
          'משתמשים בדוחות מאוחדים מקוריים לשנה קלנדרית ובחברות דומות מהדיווחים ההיסטוריים. סכום הביניים בברזיל לפני מימון ומסים עשוי לכלול רווחי חברות כלולות. חלק מגרסאות המקור ומהתוצאות האחרונות חסרים. המדינות נבדקות בנפרד.')}</p>`)}
    </div>
    ${card(t('What counts as deterioration?','מה נחשב לשחיקה?'),
      `<p>${t('Divide signed operating profit by positive sales in each column of the same annual report. A fall from 5% to 4.5% is exactly on the boundary and does not qualify. A severe case requires both this qualifying decline and a move from positive to negative operating profit.',
        'מחלקים את הרווח התפעולי, כולל הסימן, בהכנסות חיוביות בכל עמודה של אותו דוח שנתי. ירידה מ־5% ל־4.5% נמצאת בדיוק על הגבול ואינה נחשבת לשחיקה. מקרה חמור דורש גם שחיקה מעבר לסף וגם מעבר מרווח תפעולי חיובי להפסד.')}</p>
      ${details(t('Definitions of measures','הגדרות המדדים'),`<dl class="stack">${gloss.map(([term,explain])=>`<div><dt><strong>${term}</strong></dt><dd>${explain}</dd></div>`).join('')}</dl>`)}
      ${details(t('Statistical methods','שיטות סטטיסטיות'),`<p>${t('Earlier Brazilian observations from 2012–2015 trained the pooled and industry logistic models and a shallow classification tree. Test issuers were excluded from their own Brazilian training fold. All earlier training firms were used for the US transfer. The inputs are third-quarter operating margin, its year-on-year change, the nine-month margin change and third-quarter revenue growth.',
        'תצפיות קודמות מברזיל בשנים 2012–2015 שימשו לאימון המודלים הלוגיסטיים הכלליים והענפיים ועץ סיווג רדוד. חברות שנבדקו בברזיל הוצאו מקבוצת האימון שלהן. הבדיקה בארה״ב השתמשה בכל חברות האימון. הנתונים הם שיעור הרווח התפעולי ברבעון השלישי, השינוי בו לעומת אשתקד, השינוי בשיעור הרווח בתשעה חודשים וצמיחת ההכנסות ברבעון השלישי.')}</p>
        <p>${t('The grouped estimates resample years and US linked groups or Brazilian industries 5,000 times. Shared exposures, few years and repeated testing make the intervals descriptive. Historical locks cannot prove outside custody.',
          'לצורך אומדן הטווחים נדגמו מחדש שנים וקבוצות קשורות בארה״ב או ענפים בברזיל 5,000 פעמים. בשל החשיפות המשותפות, מיעוט השנים וריבוי הבדיקות, הטווחים תיאוריים. הקפאה מקומית של התחזיות אינה מוכיחה שמירה חיצונית של הנתונים.')}</p>`)}`)}
    ${findings('methods')}
    ${card(t('Cycle 21','מחזור 21'),`<p>${t('Require a fresh test with evidence of future margins, collectible amounts and actual loan access. Include healthy firms facing the same pressure. Record every alert removed and every severe event lost.',
      'נדרשת בדיקה חדשה עם ראיות על הרווחיות הצפויה, סכומים שניתן לגבות בפועל וזמינות אמיתית של אשראי. יש לכלול חברות בריאות החשופות לאותו לחץ ולתעד כל התרעה שבוטלה וכל מקרה חמור שהוחמץ.')}</p>${findings('next')}`)}
    ${card(t('Local research files','קובצי מחקר מקומיים'),`<p>${t('These links use the complete research folder. All interactive pages and tables work from this HTML file alone.',
      'קישורים אלה דורשים את תיקיית המחקר המלאה. כל העמודים והטבלאות האינטראקטיביים פועלים מתוך קובץ הדוח לבדו.')}</p>
      <div class="sources">${files.map(([url,name])=>`<a href="../${url}" target="_blank" rel="noopener">${name}</a>`).join('')}</div>`)}
    `;
}


function subgroupTable(title, rows) {
  if(!rows.length)return note(t('No matched observations.','אין תצפיות משותפות.'));
  return titles(title,[t('Group','קבוצה'),t('Graded','נבדקו'),t('Declines','שחיקה'),
    t('Detected','זוהו'),t('False alarms','התרעות שווא'),t('Severe caught','זיהוי חמור'),
    t('Correct','נכונות'),t('Accuracy','דיוק'),t('Balanced','דיוק מאוזן'),t('Recall','שיעור זיהוי')],
    rows.map(([key,r])=>[key,fmt(r.n),fmt(+r.tp + +r.fn),fmt(r.tp),fmt(r.fp),frac(r.hit_severe,r.severe),fmt(r.correct),pct(r.accuracy),pct(r.balanced),pct(r.recall)]));
}
function commonPanel(){
  const panels={
    broad:['Core comparisons','השוואות עיקריות'],
    legacy:['Earlier methods','שיטות קודמות'],
    every:['Expanded comparison','השוואה מורחבת']
  };
  const seen=new Set();
  const rows=tables.common.filter(r=>{
    if(!forSample(r)||r.panel!==state.panel||r.candidate!==state.method||seen.has(r.method))return false;
    seen.add(r.method);return true;
  });
  return `<div class="stack">
    <div class="tools">${choose('panel',t('Methods required together','שיטות נדרשות יחד'),opts(panels),state.panel)}</div>
    ${subgroupTable(tr(panels[state.panel]),rows.map(r=>[label(r.method),r]))}
    ${note(t('Every displayed method must have issued a call. This keeps the same graded decisions in every row. Adding a sparse method can leave very little evidence.',
      'רק החלטות שבהן כל השיטות המוצגות נתנו תחזית נכללות בהשוואה. אותן החלטות נבדקות בכל שורה. הוספת שיטה עם מעט נתונים עלולה להשאיר מעט מאוד ראיות.'))}
  </div>`;
}
function diagnostics(){
  const scopes={
    complete:['Three known quarters','שלושה רבעונים זמינים'],
    strict:['Comparable basis check','בדיקת בסיס השוואה'],
    full_grid:['Three later quarters known','שלושה רבעונים מאוחרים זמינים'],
    support:['Industry signal available','נתוני ענף זמינים'],
    early_only:['Only an earlier quarter warned','התרעה מוקדמת בלבד'],
    peer_only:['Only the industry warned','התרעה ענפית בלבד'],
    interrupted:['Earlier decline, third quarter quiet','שחיקה קודמת ורבעון שלישי שקט'],
    q3positive:['Third-quarter profit','רווח ברבעון השלישי'],
    recovered:['Three strong quarters','שלושה רבעונים חזקים'],
    margin_below_peak:['Smaller margin change in Q3 than Q2','שינוי נמוך יותר ברבעון השלישי לעומת השני']
  };
  const secondary={
    lower_op:['Operating profit fell','ירידה ברווח התפעולי'],lower_net:['Net income fell','ירידה ברווח הנקי'],
    turn:['Positive to negative operating income','מעבר מרווח תפעולי להפסד'],
    stress5:['Cash flow fell by ≥5% of prior sales','ירידת תזרים של לפחות 5% מההכנסות הקודמות'],
    cashflip:['Operating cash turned negative','תזרים הפעילות הפך לשלילי'],
    shortfall:['Current assets below current liabilities','נכסים שוטפים נמוכים מהתחייבויות שוטפות'],
    trigger:['Form 8-K, item 2.04','טופס 8-K, סעיף 2.04'],insolvent:['Form 8-K, item 1.03','טופס 8-K, סעיף 1.03']
  };
  const filter=r=>forSample(r)&&r.method===state.method;
  const row1=tables.mechanisms.filter(filter).map(r=>[tr(scopes[r.scope]),r]);
  const row2=tables.slices.filter(r=>filter(r)&&r.axis==='sector').map(r=>[sectorName(r.level),r]);
  const row3=tables.secondary.filter(filter).map(r=>[tr(secondary[r.target]),r]);
  const pairedWithBase=pair(state.method,'base');
  const baseNote=note(t('Here the method is always paired with the fixed warning combination for this market, regardless of the comparison above. Graded decisions for the margin decline before subgroup filters',
    'כאן השיטה נבדקת תמיד לצד שילוב ההתרעות הקבוע לשוק זה, ללא תלות בהשוואה שנבחרה למעלה. מספר ההחלטות שנבדקו לשחיקה בשיעור הרווח לפני סינון לקבוצות')+' · <b>'+fmt(pairedWithBase.n)+'</b>');
  const scope=t('Quarter history and industry exposure','היסטוריית רבעונים וחשיפה לענף');
  const company=t('Results by industry','תוצאות לפי ענף');
  const effects=t('Other financial outcomes','תוצאות פיננסיות נוספות');
  return card(t('Test the same method on different evidence','בחינת אותה שיטה על נתונים שונים'),`<p>${t('Method under test','שיטה נבדקת')} · <b>${label(state.method)}</b></p>
    ${details(t('Hold the sample fixed across methods','מדגם קבוע לכמה שיטות'),`<div id="common">${commonPanel()}</div>`)}
    ${details(scope,`${baseNote}${subgroupTable(scope,row1)}${note(t('Groups overlap. A quiet third quarter can follow a first- or second-quarter decline. Comparing changes between quarters still uses each quarter’s own prior-year season.','הקבוצות חופפות. רבעון שלישי שקט עשוי להגיע אחרי שחיקה ברבעון הראשון או השני. גם בהשוואה בין השינויים, כל רבעון נמדד ביחס לרבעון המקביל אשתקד.'))}`)}
    ${details(company,`${baseNote}${subgroupTable(company,row2)}${note(t('US industries use SIC codes. These are descriptive comparisons, often with few decisions in a group.','ענפי ארה״ב מוצגים לפי קודי SIC. ההשוואות תיאוריות, ולעיתים מבוססות על מספר קטן של החלטות בקבוצה.'))}`)}
    ${details(effects,`${baseNote}${titles(effects,[t('Outcome','תוצאה'),t('Graded','נבדקו'),t('Detected','זוהו'),t('False alarms','התרעות שווא'),t('Accuracy','דיוק'),t('Recall','שיעור זיהוי')],
      row3.map(([k,r])=>[k,fmt(r.n),frac(r.tp,+r.tp + +r.fn),fmt(r.fp),pct(r.accuracy),pct(r.recall)]))}
      ${note(t('Each outcome has its own eligibility rules. Filing items and balance-sheet gaps do not establish a new default. A sign change alone can fall short of the severe decline threshold.','לכל תוצאה כללי כשירות משלה. סעיפי דיווח ופערים במאזן אינם מוכיחים חדלות פירעון חדשה. שינוי סימן לבדו עשוי שלא לעבור את סף השחיקה החמורה.'))}`)}`);
}
function industryPanel(){
  const rows=['US','BR'].map(sample=>pair('industry','logit',sample));
  const title=t('Did industry models beat one universal model?','האם המודלים הענפיים גברו על מודל כללי אחד?');
  return card(title,`<p>${t('We fitted one logistic model across all sectors and separate models for industrial businesses, infrastructure and consumer services. Each industry model used its own subset of the training observations.',
    'הותאם מודל לוגיסטי כללי לכל הענפים ולצדו מודלים נפרדים לתעשייה, לתשתיות ולמוצרי צריכה ושירותים. כל מודל ענפי אומן על קבוצת התצפיות של הענף שלו.')}</p>
    ${titles(title,[t('History','מדגם היסטורי'),t('Graded','נבדקו'),t('Industry correct','נכונות בענפי'),t('Pooled correct','נכונות בכללי'),
      t('Change in pp','שינוי בנק׳ אחוז'),t('95% range in pp','טווח 95% בנק׳ אחוז'),t('Severe gained','חמורים שנוספו לזיהוי'),t('Severe lost','חמורים שהוחמצו')],
      rows.map(r=>[action('compare-industry',tr(locations[r.sample]),'',` data-sample="${r.sample}"`),fmt(r.n),fmt(r.correct),fmt(r.ref_correct),fmt(r.delta,2,true),rng(r.delta_lo,r.delta_hi,''),fmt(r.severe_gained),fmt(r.severe_lost)]))}
    ${note(t('Select a country for the full comparison. Both ranges include zero. A lasting improvement remains unproven.','בחירת מדינה מציגה את ההשוואה המלאה. שני הטווחים כוללים אפס. לא הוכח שיפור מתמשך.'))}`);
}


function followup(r){
  const reasons={
    no_consolidated:['No usable consolidated report','חסר דוח מאוחד מתאים'],revised:['Only a revision in the frozen extract','רק גרסה מתוקנת בנתונים שהוקפאו'],
    no_v1:['Missing original filing','חסר דוח מקורי'],sales_basis:['Incomparable revenue bases','בסיסי הכנסה שאינם בני השוואה'],
    sales_conflict:['Conflicting revenue figures','נתוני הכנסות סותרים'],basis:['No comparable statement basis','אין בסיס השוואה מתאים'],
    time:['Outside the filing window','מחוץ לחלון הדיווח'],op_missing:['Operating income missing','חסר רווח תפעולי']
  };
  const reason = reasons[r.missing]?tr(reasons[r.missing]):'';
  const name = t('Subsequent reports','דוחות מאוחרים');
  const signal = x => !known(x)?'—':x==='1'?t('Decline','שחיקה'):t('No decline','ללא שחיקה');
  const later = [1,2,3].map(i=>[external(r['next'+i+'_url'],t('Quarter ','רבעון ')+i+' · '+(+r.year+1)),date(r['next'+i+'_date']),signal(r['next'+i+'_event'])]);
  const series = titles(name,[t('Report','דוח'),t('Filed','מועד הגשה'),t('Quarterly outcome','תוצאה רבעונית')],later,-1,false);
  const failure = k => !known(r[k])?'—':r[k]==='1'?t('Failed','כשל'):t('Sustained','נשמר');
  const checks = r.sample==='US'?['op','fcf']:['op'];
  const end = external(r.second_url,t('Second annual filing','הדוח השנתי השני'))+' · '+date(r.second_date);
  const check = titles(t('Two-year durability','עמידות במשך שנתיים'),
    [t('Measure','מדד'),label('persistent'),label('both'),label('last'),t('Outcome','תוצאה')],
    checks.map(k=>[tr(outcomes[k+'_failure']),alertName(r[k+'_persistent']),alertName(r[k+'_both']),alertName(r[k+'_last']),failure(k+'_failure')]));
  return `${reason?note(t('No grade','ללא הערכה')+' · '+reason):''}
    ${details(t('Next quarters and two-year durability','הרבעונים הבאים ועמידות במשך שנתיים'),
      `<div class="stack">${series}${check}<p>${end}</p>${note(t('Durability requires two positive annual results. A warning anticipates at least one nonpositive year. Missing quarters can conceal earlier news.',
        'עמידות דורשת שתי תוצאות שנתיות חיוביות. התרעה משמעה צפי לשנה אחת לפחות ללא תוצאה חיובית. רבעונים חסרים עלולים להסתיר סימן מוקדם יותר.'))}</div>`)}`;
}
const renderers={overview,warning,decisions,quality:qualityView,growth:growthView,cases,investment,methods:methodology};
function validateState(){
  const all=models();
  if(!all.includes(state.ref))state.ref='base';
  if(!all.includes(state.method)||state.method===state.ref)state.method=state.ref==='safe'?'base':'safe';
  const qualityRows=quality.filter(r=>forSample(r));
  if(!qualityRows.some(r=>r.target===state.target))state.target='op_failure';
  if(!qualityRows.some(r=>r.target===state.target&&r.method===state.qualityMethod))state.qualityMethod='persistent';
}
function render(focusId=''){
  validateState();
  chrome();
  $('main').innerHTML=renderers[state.page]();
  if(focusId) $(focusId)?.focus({preventScroll:true});
}
function changePage(page){
  state.page=page;
  render();
  document.querySelector('h1').focus({preventScroll:true});
  window.scrollTo({top:0,behavior:'instant'});
}
function go(page){
  if(location.hash==='#'+page)changePage(page);
  else location.hash=page;
}
function clean(){
  Object.assign(state,{filter:'all',query:'',sector:'',year:'',offset:0});
  state.open.clear();
}
function updateList(){
  state.offset=0;
  state.open.clear();
  $('records').innerHTML=decisionList();
}
document.addEventListener('toggle',event=>{
  const el=event.target;
  if(el.classList.contains('record')&&el.isConnected){
    if(el.open)state.open.add(el.dataset.id);
    else state.open.delete(el.dataset.id);
  }
},true);
document.addEventListener('input',event=>{
  const id=event.target.id;
  if(id==='query'){
    state.query=event.target.value;
    updateList();
  }else if(id==='assumption'){
    state.assumption=event.target.value;
    $('cost').innerHTML=costResult();
  }
});
document.addEventListener('change',event=>{
  const {id,value}=event.target;
  if(event.target.tagName!=='SELECT')return;
  if(id==='where'){go(value);return;}
  if(id==='panel'){state.panel=value;$('common').innerHTML=commonPanel();$('panel').focus({preventScroll:true});return;}
  if(id==='sample')clean();
  if(id==='group')state.caseFilter='';
  if(id==='ref'&&state.method===value)state.method=state.ref;
  state[id]=value;
  if(['year','sector','filter'].includes(id)){updateList();return;}
  if(['ref','method'].includes(id)){
    state.offset=0;
    state.open.clear();
  }
  render(id);
});
document.addEventListener('click',event=>{
  const btn=event.target.closest('button[data-action]');
  if(!btn||btn.disabled)return;
  const {action,method,ref,filter,sample}=btn.dataset;
  switch(action){
    case 'lang':{
      state.lang=t('he','en');
      const url=new URL(location.href);
      url.searchParams.set('lang',state.lang);
      try {history.replaceState(null,'',url);} catch { /* Some file readers disallow URL replacement. */ }
      render('lang');
      break;
    }
    case 'compare-industry':clean();Object.assign(state,{sample,method:'industry',ref:'logit'});go('warning');break;
    case 'compare-us':clean(); Object.assign(state,{method:'safe',ref:'base',sample:'US'});go('warning');break;
    case 'investors':state.group='investors';state.caseFilter='';go('cases');break;
    case 'inspect':clean();Object.assign(state,{method,ref,filter,sample});go('decisions');break;
    case 'select':
      state.method=method;
      render('method');
      $('method').scrollIntoView({block:'center'});
      break;
    case 'clear':clean();render('query');$('query').scrollIntoView({block:'center'});break;
    case 'next':
    case 'prev':
      state.offset+=action==='next'?pageSize:-pageSize;
      $('records').innerHTML=decisionList();
      $('count').focus({preventScroll:true});
      $('count').scrollIntoView({block:'start'});
      break;
    case 'reset-cost':state.assumption='';$('assumption').value='';$('cost').innerHTML=costResult();$('assumption').focus();break;
  }
});
document.addEventListener('click',event=>{
  if(event.target.closest('a[href="#main"]')){
    event.preventDefault();
    $('main').focus({preventScroll:true});
    window.scrollTo({top:0,behavior:'instant'});
  }
});
window.addEventListener('hashchange',()=>changePage(route()));
render();
})();
