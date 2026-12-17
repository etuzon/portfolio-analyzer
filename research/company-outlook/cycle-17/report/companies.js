const statuses = () => ({
  all:t('All outcomes','כל התוצאות'),graded:t('Graded only','נבדקו בלבד'),
  fn:t('Missed decline','ירידה שהוחמצה'),fp:t('False alarm','התרעת שווא'),
  tp:t('Detected decline','ירידה שזוהתה'),tn:t('Correct non-warning','היעדר התרעה מוצדק'),
  severe:t('Severe miss','החמצה חמורה'),won:t('Corrected vs. Q3','תיקון מול רבעון 3'),
  lost:t('New error vs. Q3','טעות חדשה מול רבעון 3'),ungraded:t('Ungraded','ללא בדיקה')
});
const sectors = () => [...new Set(cases().map(c=>c.sector).filter(Boolean))].sort();
const noteLabels = () => state.horizon==='future' ? {
  backlog:t('Order backlog study','בדיקת צבר הזמנות'),
  guided_cases:t('Guidance · original pair','תחזית הנהלה · שתי החברות'),
  transfer_cases:t('Guidance · other issuers','תחזית הנהלה · יתר החברות')
} : {};
const status = (c,k=state.method) => !usable(c,k)?'ungraded':c.actual?(c[k]?'tp':'fn'):(c[k]?'fp':'tn');
const warning = value => valid(value) ? (value?t('Warn','התרעה'):t('No warning','ללא התרעה')) : t('Unavailable','אין נתון');
const outcome = value => valid(value) ? (value?t('Decline','ירידה'):t('No qualifying decline','אין ירידה לפי ההגדרה')) : t('Unknown','לא ידוע');
function matchStatus(c) {
  const r = state.result, s = status(c);
  if (r==='all') return true;
  if (r==='severe') return s==='fn' && c.severe===1;
  if (r==='graded') return s!=='ungraded';
  if (r==='won' || r==='lost') return s!=='ungraded' && c.q3own!==c[state.method] && ((c[state.method]===c.actual)===(r==='won'));
  return s===r;
}
function matches() {
  const q = state.query.trim().toLowerCase();
  return cases().filter(c =>
    (!q || c.name.toLowerCase().includes(q) || c.cik.includes(q)) &&
    (state.year==='all' || String(c.year)===state.year) &&
    (state.sector==='all' || c.sector===state.sector) &&
    (subset(c,state.sample) || c.note?.group===state.sample) && matchStatus(c)
  ).sort((a,b)=>a.name.localeCompare(b.name,'en')||a.year-b.year);
}
function filters() {
  const options = (list,all) => [['all',all],...list.map(k=>[k,k])];
  const choice = (id,label,values) => `<label>${label}<select id="${id}">${values.map(([k,v])=>
    `<option value="${esc(k)}"${state[id]===k?' selected':''}>${esc(v)}</option>`).join('')}</select></label>`;
  return `<div class="filters card">
    <label>${t('Company or SEC identifier (CIK)','חברה או מזהה ברשות ניירות הערך בארה״ב (CIK)')}<input id="query" type="search" dir="auto" autocomplete="off" value="${esc(state.query)}"></label>
    ${select('method',t('Method or indicator','שיטה או סימן אזהרה'),methods())}
    ${select('result',t('Result','תוצאה'),statuses())}
    ${select('sample',t('Sample','מדגם'),{...labels(),...noteLabels()})}
    ${choice('year',t('Forecast year','שנת תחזית'),options(originYears(),t('All years','כל השנים')))}
    ${choice('sector',t('Industry (SIC)','ענף (SIC)'),options(sectors(),t('All industries','כל הענפים')))}
    <button id="reset">${t('Clear filters','ניקוי מסננים')}</button>
  </div>`;
}

function disclosure(c) {
  const n=c.note;
  if(!n) return '';
  const title=noteLabels()[n.group];
  const basis={
    no_comparable_total:t('A comparable total was unavailable.','אין סך צבר בר השוואה.'),
    contract_including_exits:t('Contract work including activities being exited.','עבודות בחוזים כולל פעילויות בתהליך יציאה.'),
    mixed_awards:t('The issuer combines several award types.','החברה כוללת כמה סוגי זכיות בעבודה.'),
    executed_unearned:t('Signed work still to be earned.','עבודות חתומות שטרם הוכרה בגינן הכנסה.'),
    signed:t('Signed work.','עבודות חתומות.'),
    issuer_total:t('Total reported by the company.','סך הצבר בדיווח החברה.'),
    including_jvs:t('The total includes joint ventures. The near-term estimate uses the consolidated share.','הצבר כולל מיזמים משותפים. האומדן לטווח הקרוב מבוסס על החלק המאוחד.'),
    fixed:t('Fixed backlog.','צבר קבוע.'),
    signed_dredging:t('Signed dredging work.','עבודות חפירה ימית חתומות.'),
    contract:t('Contract backlog.','צבר חוזים.'),
    annual_only:t('Annual guidance only. No quarterly amount was inferred.','תחזית שנתית בלבד. לא נגזר ממנה סכום רבעוני.'),
    spin_off:t('A spin-off prevents comparison.','פיצול פעילות מונע השוואה.'),
    excluded_liteon:t('The Lite-On deal prevents comparison.','עסקת לייט־און מונעת השוואה.'),
    excluded_dec_deals:t('The original guide can be tested as a warning. December deals prevent a like-for-like fourth-quarter grade.',
      'אפשר לבחון את התחזית המקורית כהתרעה. עסקאות בדצמבר מונעות השוואה עקבית לתוצאה הרבעונית.'),
    includes_greencom:t('Includes GreenCom.','כולל את גרין־קום.')
  }[n.basis]||'';
  const dollars=x=>valid(x)?num(x.toLocaleString('en-US',{maximumFractionDigits:3})):'—';
  const backlog=n.group==='backlog';
  const facts=backlog?[
    [t('Prior September','ספטמבר אשתקד'),dollars(n.prior)],[t('September','ספטמבר'),dollars(n.total)],
    [t('Prior 12-month estimate','אומדן קודם ל־12 חודשים'),dollars(n.prior12)],
    [t('New 12-month estimate','אומדן חדש ל־12 חודשים'),dollars(n.near12)],
    [t('Lower total','ירידה בצבר הכולל'),warning(n.total_down)],[t('Lower near-term estimate','ירידה באומדן הקרוב'),warning(n.near_down)]
  ]:[
    [t('Third-quarter sales','מכירות רבעון שלישי'),dollars(n.quarter)],
    [t('Fourth-quarter sales range','טווח מכירות לרבעון הרביעי'),valid(n.low)?num(n.low+'–'+n.high):'—'],
    [t('Midpoint','אמצע הטווח'),dollars(n.mid)],
    [t('Lower midpoint vs. Q3','אמצע טווח נמוך מרבעון 3'),warning(n.guide??n.guide_down)]
  ];
  const note=backlog?t(
    'The next 12 months are an expected revenue window. Amounts may use disclosed conversion shares and can include estimates.',
    'תקופת 12 החודשים הבאים היא חלון הכנסה צפוי. הסכומים עשויים להתבסס על שיעורי המרה שדווחו ולכלול אומדנים.'
  ):t(
    'The fourth quarter had already begun. This separate test treats a midpoint below third-quarter sales as a warning for the following full year.',
    'הרבעון הרביעי כבר החל. בבדיקה הנפרדת, אמצע טווח נמוך ממכירות הרבעון השלישי משמש כהתרעה לשנה המלאה הבאה.'
  );
  return `<div class="later"><h2>${title} · ${t('US$ millions','מיליוני דולרים')}</h2>
    <p>${basis} ${note}</p><div class="figures">${facts.map(x=>labelValue(...x)).join('')}</div>
    ${backlog?'':refs([link(n.origin||n.exhibit,t('Original guidance','תחזית ההנהלה המקורית')+' · '+(n.guided||n.filed))])}
  </div>`;
}
function caseRow(c) {
  const grade = status(c), key = state.method;
  const severe = grade==='fn' && c.severe;
  const badge = severe?'severe':grade;
  const pipeline = ['0000099250','0000110019'].includes(c.cik);
  const caution = pipeline ? `<p class="source-caution"><b>${t('Check total revenue.','יש לבדוק את סך ההכנסות.')}</b> ${t(
    'In 2018–2021 the company’s tagged revenue could cover a single activity. An operating margin calculated automatically from that figure is unreliable. Verify total revenue in the original statements before interpreting the margin or the warning.',
    `בדוחות החברה לשנים ${num('2018–2021')} הנתון שתויג כהכנסות עשוי לכלול תחום פעילות אחד בלבד. אי אפשר להסתמך על שיעור הרווח התפעולי שחושב אוטומטית מנתון זה. לפני שמסיקים מסקנה משיעור הרווח או מההתרעה יש לאמת את סך ההכנסות בדוחות המקוריים.`
  )}</p>` : '';
  const heading = `<span class="company"><bdi>${esc(c.name)}</bdi><small>${num('12/12/'+c.year)} · ${t('Target','יעד')} ${period(c.horizon,c.year)}</small></span>
      ${labelValue(t('Prediction','תחזית'),warning(c[key]))}
      ${labelValue(t('Actual change (pp)','שינוי בפועל (נ״א)'),pp(c.delta))}
      <span class="badge ${grade}">${statuses()[badge]}</span>`;
  const margin = x=>valid(x)?num(x.toFixed(3)+'%'):'—';
  const list = flag=>keys('factor').filter(k=>c[k]===flag).map(nameOf);
  const positive=list(1), unknown=list(null);
  const pointInTime=`<p class="meta">${num('CIK '+c.cik)} · ${num('SIC '+(c.sector||'—'))}</p>
    ${caution}
    <h2>${t('Known at the cutoff','מידע במועד התחזית')} · ${num('12/12/'+c.year)}</h2>
    <p><b>${nameOf(key)}</b> · ${warning(c[key])}. ${s(defs[key].formula)}</p>
    ${c.fallback?`<p>${t(
      `v7 used its backup for this group, the ${c.horizon==='current'?'nine-month':'third-quarter'} peer call.`,
      `גרסה v7 השתמשה בחלופה המקורית בקבוצה זו, התחזית היחסית לפי ${c.horizon==='current'?'תשעת החודשים':'הרבעון השלישי'}.`)}</p>`:''}
    <p>${t('Estimated change in operating margin under the early warning method, in percentage points','שינוי חזוי בשיעור הרווח התפעולי לפי שיטת ההתרעה המוקדמת, בנקודות אחוז')} · <b>${pp(c.forecast_delta)}</b></p>
    <div class="figures">${modelKeys.map(k=>labelValue(nameOf(k),warning(c[k]))).join('')}</div>
    <p><b>${t('Indicators triggered','סימנים שהפעילו התרעה')} (${positive.length})</b> · ${positive.join(' · ')||t('None','אין')}</p>
    <p><b>${t('Unresolved indicators','סימנים שלא ניתן לבדוק')} (${unknown.length})</b> · ${unknown.join(' · ')||t('None','אין')}</p>
    ${refs([link(c.url,t('Third-quarter filing','דוח רבעון שלישי')),link(c.prev_url,t('Earlier third quarter','רבעון שלישי מקביל')),link(c.base_url,t('Prior annual filing','דוח שנתי קודם'))])}`;
  const missingOutcome = {
    sales_basis:t('Sales concepts differ or cannot be reconciled.','הגדרות המכירות שונות או אינן ניתנות להתאמה.'),
    op_missing:t('Comparable operating income is unavailable.','אין נתוני רווח תפעולי בני השוואה.'),
    sales_conflict:t('Conflicting sales figures.','נתוני המכירות סותרים.')
  };
  const why = [
    !valid(c[key])?t('The selected method has no call.','אין תחזית בשיטה שנבחרה.'):'',
    key!=='q3own' && !valid(c.q3own)?t('The third-quarter benchmark is unavailable.','נתוני הרבעון השלישי להשוואה חסרים.'):'',
    !valid(c.actual)?missingOutcome[c.reason]||t('No eligible outcome.','אין תוצאה כשירה לבדיקה.'):''
  ].filter(Boolean).join(' ');
  const later=`<div class="later">
    <h2>${t('Reported later','דווח בהמשך')} · ${period(c.horizon,c.year)}</h2>
    <div class="figures">
      ${labelValue(t('Comparative margin','שיעור רווח בתקופת ההשוואה'),margin(c.prior_margin))}
      ${labelValue(t('Target margin','שיעור רווח בתקופת היעד'),margin(c.margin))}
      ${labelValue(t('Change (pp)','שינוי (נ״א)'),valid(c.delta)?num(sign(c.delta,4)):'—')}
      ${labelValue(t('Outcome','תוצאה'),outcome(c.actual))}
    </div>
    ${why?`<p class="notice">${why}</p>`:''}
    ${c.severe?`<p>${t('Operating profit turned into a loss.','הרווח התפעולי הפך להפסד.')}</p>`:''}
    ${c.strict===0 ? `<p>${t('Comparison figures differ from the previous original. This case is outside the matching-figures check.','נתוני ההשוואה שונים מהדוח המקורי הקודם. המקרה אינו נכלל בבדיקה הדורשת נתוני השוואה זהים.')}</p>`:''}
    ${c.note?.release?`<p>${link(c.note.release,t('Fourth-quarter sales','מכירות ברבעון הרביעי')+' · '+c.note.released)} · ${num(c.note.result)} ${t('US$ million','מיליון דולר')}</p>`:''}
    ${refs([link(c.outcome,t('Outcome filing','הדוח לתקופת היעד')),link(c.prior_url,t('Original for the comparison period','הדוח המקורי לתקופת ההשוואה'))])}
    </div>`;
  return detail(`company-${c.horizon}-${c.year}-${c.cik}`,heading,pointInTime+disclosure(c)+later,'record');
}
function records() {
  const rows=matches(), total=rows.length, limit=10;
  if (!total) return `<p class="notice" role="status">${t('No cases match. Clear the filters or try a different period.','אין מקרים מתאימים. אפשר לנקות מסננים או לבחור תקופה אחרת.')}</p>`;
  state.page=Math.min(state.page,Math.floor((total-1)/limit));
  const start=state.page*limit, stop=Math.min(start+limit,total);
  const m=score(rows,state.method);
  return `<div class="line">
    <p id="count" tabindex="-1" role="status">${t(`Showing ${num((start+1)+'–'+stop)} of ${count(total)}`,
      `מוצגים ${num((start+1)+'–'+stop)} מתוך ${count(total)}`)} · ${t('Graded','נבדקו')} ${count(m.n)}</p>
    <div class="actions">
      <button id="prev" ${start?'':'disabled'}>${t('Previous','הקודם')}</button>
      <button id="next" ${stop===total?'disabled':''}>${t('Next','הבא')}</button>
    </div>
  </div>
  ${state.result==='all' && m.n ? `<p class="meta">${t('Among these cases','במקרים אלה')} · ${nameOf(state.method)} · ${t('Correct','נכונות')} ${frac(m.tp+m.tn,m.n)} · ${fieldNames().fn} ${frac(m.fn,m.tp+m.fn)} · ${fieldNames().fp} ${frac(m.fp,m.tn+m.fp)}</p>`:''}
  ${noteLabels()[state.sample]?`<p class="notice">${t(
    'Counts and row summaries use the selected method. Open each company for the separate disclosure test.',
    'הספירות וסיכומי השורות מתייחסים לשיטה שנבחרה. לפתיחת בדיקת הגילוי הנפרדת יש לבחור חברה.'
  )}</p>`:''}
  ${rows.slice(start,stop).map(caseRow).join('')}`;
}
function companies() {
  return `<h1>${t('Investigate a prediction','בדיקה של תחזית')}</h1>
    <p class="lead">${t(
      'Select a method and outcome. Open a company to inspect the warning, what the filings showed at the time, and what emerged later. A decline means a drop of more than 0.5 percentage points in operating margin.',
      'אפשר לבחור שיטה ותוצאה ולפתוח חברה כדי לבדוק את ההתרעה, את המידע שפורסם בזמן אמת ואת מה שהתברר בהמשך. ירידה היא שחיקה של יותר מחצי נקודת אחוז בשיעור הרווח התפעולי.'
    )}</p>
    ${periods()}${filters()}
    <p class="meta">${t(
      'Grading requires a method call, the company’s own third-quarter benchmark and an outcome. Forecast year is the year of the December cutoff. Figures are rounded for display.',
      'לבדיקה דרושים תחזית בשיטה שנבחרה, נתוני ייחוס של החברה לרבעון השלישי ותוצאה. שנת התחזית היא השנה שבה חל מועד הבדיקה בדצמבר. המספרים מעוגלים בתצוגה.'
    )}</p><div id="records">${records()}</div>`;
}

