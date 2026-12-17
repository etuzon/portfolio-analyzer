Object.assign(state,{quality:'op_failure',growth:'sales',secondary:'lower_op'});
const targets = () => ({
  quality:{
    op_failure:t('Operating profit','רווח תפעולי'),
    fcf_failure:t('Cash after capital spending','תזרים לאחר השקעה')
  },
  growth:{
    sales:t('Revenue growth','צמיחת הכנסות'),opmargin:t('Operating margin change','שינוי בשיעור הרווח התפעולי'),
    netmargin:t('Net margin change','שינוי בשיעור הרווח הנקי'),op:t('Operating profit','רווח תפעולי'),
    net:t('Net profit','רווח נקי'),eps:t('Diluted EPS','רווח מדולל למניה')
  },
  secondary:{
    lower_op:t('Lower operating profit','ירידה ברווח התפעולי'),
    lower_net:t('Lower net profit','ירידה ברווח הנקי'),
    lower_cfo:t('Lower operating cash flow','ירידה בתזרים מפעילות שוטפת'),
    lower_fcf:t('Lower cash after investment','ירידה בתזרים לאחר השקעה'),
    op_loss:t('Operating loss','הפסד תפעולי'),
    shortfall:t('Negative working capital','הון חוזר שלילי'),
    distress:t('8-K item 1.03 or 2.04','דיווח 8-K לפי סעיף 1.03 או 2.04')
  }
});

function outcomeComparison(mode) {
  const isGrowth=mode==='growth', quality=mode==='quality', target=state[mode];
  const periodKey=quality?'long':isGrowth?state.horizon:'future';
  const values=(isGrowth?data.growth:data.other_common)[periodKey+'-'+target];
  const rows=Object.entries(values), m=rows[0][1];
  const l=fieldNames(), title=targets()[mode][target];
  function method(k) {
    if (isGrowth) {
      if(k.endsWith('_trend')) return target==='eps'?t('Nine-month direction','כיוון לפי תשעה חודשים'):t('Period estimate','אומדן לתקופה');
      if(k.endsWith('_q3')) return t('Repeat Q3','חזרה על רבעון 3');
      if(k.endsWith('_annual')) return t('Repeat prior year','חזרה על השנה הקודמת');
      return t('No change','ללא שינוי');
    }
    if(k.endsWith('_last')) return t('Last year nonpositive','בשנה שעברה אפס או פחות');
    if(k.endsWith('_both')) return t('Either year nonpositive','באחת משתי השנים אפס או פחות');
    return nameOf(k);
  }
  const scope=data.metrics[periodKey].early.attempts;
  const available=quality||!isGrowth?m.attempts:m.n;
  const qualification=isGrowth?t('Usable forecasts and outcome','תחזיות ותוצאה זמינות'):t('All calls available','כל התחזיות זמינות');
  const counts = `<div class="figures">
    ${labelValue(qualification,frac(available,scope))}
    ${labelValue(t('Graded cases','מקרים שנבדקו'),frac(m.n,scope))}
    ${labelValue(t('Adverse outcomes','תוצאות שליליות'),frac(m.tp+m.fn,m.n))}
    ${labelValue(t('Linked groups / years','קבוצות קשורות / שנים'),num(m.groups+' · '+m.years))}
  </div>`;
  const names = [t('Method','שיטה'),t('Correct','נכונות'),l.accuracy,l.balanced,l.precision,l.recall,
    t('Misses','החמצות'),l.fp];
  const tab = table(title,names,rows.map(([k,a])=>[
    method(k),frac(a.tp+a.tn,a.n),pct(a.accuracy),pct(a.balanced),pct(a.precision),pct(a.recall),
    frac(a.fn,a.tp+a.fn),frac(a.fp,a.tn+a.fp)
  ]),'wide-table');
  const base=quality?t('the last reported year','השנה האחרונה שדווחה'):t('the third quarter','הרבעון השלישי');
  const why=t(
    `The 95% ranges use the same cases for every row. Changes in accuracy are measured against ${base} in percentage points.`,
    `טווחי 95% מבוססים על אותם מקרים בכל שורה. השינוי בדיוק מוצג בנקודות אחוז לעומת ${base}.`);
  const head=t('Accuracy and paired uncertainty','דיוק ואי־ודאות בהשוואה המזווגת');
  const intervals=detail(mode+'-intervals',head,`<p>${why}</p>${table(head+' · '+title,
    [names[0],l.accuracy,t('95% accuracy range','טווח דיוק 95%'),l.delta,t('95% change range (pp)','טווח שינוי 95% (נ״א)')],
    rows.map(([k,r])=>[method(k),pct(r.accuracy),rng(r.lo,r.hi,false),pp(r.delta),rng(r.dlo,r.dhi)]))}`);
  const errors=t('Size of the error in percentage points','גודל השגיאה בנקודות אחוז');
  const money=isGrowth && valid(m.mae)?`<h3>${errors}</h3>
   <p class="meta">${t(
    'The direction can be right even if the amount is far off. Bias is the average forecast less the actual result. Open the largest error for original sources.',
    'גם כשהכיוון נכון, האומדן הכמותי עלול לסטות במידה רבה. ההטיה היא ממוצע ההפרש בין התחזית לתוצאה. אפשר לפתוח את הטעות הגדולה ביותר לעיון במקורות.'
   )}</p>
   ${table(errors,[names[0],t('Mean absolute error','ממוצע השגיאה המוחלטת'),t('Median absolute error','חציון השגיאה המוחלטת'),
      t('Bias','הטיה'),t('Largest error','שגיאה מרבית'),t('Share of total error','מכלל השגיאה המוחלטת')],
     rows.map(([k,r])=>[method(k),num(r.mae.toFixed(2)),num(r.median.toFixed(2)),pp(r.bias),num(r.peak.toFixed(2)),pct(r.share_pct)]))}
   ${detail('outlier',t('Largest miss by the period estimate','הטעות הגדולה ביותר באומדן לתקופה'),
    `<p><bdi>${esc(m.biggest)}</bdi> · ${num('12/12/'+m.year)} · ${t('Target','יעד')} ${period(periodKey,m.year)}</p>
     <p>${title} · ${t('Forecast','תחזית')} ${pp(m.predicted)}${target==='sales'?'%':''} · ${t('Actual','תוצאה')} ${pp(m.actual)}${target==='sales'?'%':t(' pp',' נ״א')}</p>
     ${refs([link(m.source,t('Third-quarter filing','דוח רבעון שלישי')),link(m.result,t('Outcome filing','הדוח לתקופת היעד'))])}`)}
   `:'';
  return counts+tab+intervals+money;
}

function growthNote() {
  if(state.growth==='eps') return t(
    'Use the sign of the nine-month change in reported diluted EPS at every horizon. Stock splits, share issuance and repurchases affect comparability.',
    'בכל התקופות משתמשים בכיוון השינוי ברווח המדולל למניה כפי שדווח בתשעת החודשים. פיצולי מניות, הנפקות ורכישות עצמיות משפיעים על יכולת ההשוואה.');
  return ({
    q1:t('Transfer the latest nine-month year-over-year change to the next first quarter.',
      'מחילים את השינוי בתשעת החודשים מול התקופה המקבילה על הרבעון הראשון הבא.'),
    current:t('Add the preceding fourth quarter’s amounts to the published nine months, then compare with the prior year.',
      'מוסיפים לתשעת החודשים שפורסמו את סכומי הרבעון הרביעי אשתקד ומשווים לשנה שעברה.'),
    future:t('Repeat the change across two trailing twelve-month periods ending in September.',
      'חוזרים על השינוי בין שתי תקופות רצופות של 12 חודשים שהסתיימו בספטמבר.'),
    long:t('Use compound annual sales growth over two like nine-month intervals, half the two-year margin change or the two-year earnings direction, according to the selected measure.',
      'לפי המדד שנבחר, מחשבים קצב צמיחת מכירות שנתי מצטבר בין תקופות מקבילות של תשעה חודשים בהפרש שנתיים, מחצית מהשינוי הדו־שנתי בשיעור הרווח או כיוון השינוי ברווח במשך שנתיים.')
  })[state.horizon];
}

function secondaryPanels() {
  const selectTarget = mode => select(mode,t('Target','יעד'),targets()[mode]);
  return `<section class="card panel"><div class="line">
      <h2>${t('Two years of positive results','שנתיים של תוצאות חיוביות')}</h2>${selectTarget('quality')}
    </div>
    <p class="meta">${t(
      'The event is zero or less in either of the next two full years. One rule warns when the last reported year was nonpositive. The second warns when at least one of the last two reported years was nonpositive. Other warnings are reused for comparison only.',
      'האירוע שנבדק הוא תוצאה של אפס או פחות באחת משתי השנים המלאות הבאות לפחות. כלל אחד מתריע אם התוצאה בשנה האחרונה שדווחה לא הייתה חיובית. השני מתריע אם כך היה בשנה אחת לפחות משתי השנים שדווחו. שאר ההתרעות משמשות להשוואה בלבד.'
    )}</p>
    ${outcomeComparison('quality')}</section>
    <section class="card panel"><div class="line">
      <h2>${t('Growth forecasts','תחזיות צמיחה')}</h2>${selectTarget('growth')}
    </div>
    ${periods()}
    <p>${growthNote()}</p>
    <p class="meta">${t(
      'A negative change of any size counts as a decline. Zero counts with increases. This test uses no half-point cutoff. Sales growth is a percentage. Margin changes are percentage points. Only direction is graded for operating income, net income and diluted EPS.',
      'כל שינוי שלילי נחשב לירידה. אפס מסווג יחד עם עלייה. כאן אין סף של חצי נקודת אחוז. צמיחת המכירות נמדדת באחוזים והשינוי בשיעורי הרווח בנקודות אחוז. ברווח התפעולי, ברווח הנקי וברווח המדולל למניה נבדק רק הכיוון.'
    )}</p>
    ${outcomeComparison('growth')}</section>
    <section class="card panel"><div class="line">
      <h2>${t('Other warning targets','יעדים נוספים להתרעה')}</h2>${selectTarget('secondary')}
    </div>
    <p class="meta">${t(
      'For the next full year only, test each warning from the primary study against a different event. Lower amounts use the signed change against the preceding year. Cash after investment subtracts cash purchases of property, plant and equipment from operating cash flow. Negative working capital means current liabilities exceed current assets.',
      'בשנה המלאה הבאה בלבד בודקים כל התרעה מהמחקר העיקרי מול אירוע אחר. ירידה בסכום נמדדת לפי סימן ההפרש מול השנה הקודמת. לחישוב התזרים לאחר השקעה מפחיתים מהתזרים השוטף את התשלומים לרכישת רכוש קבוע. הון חוזר שלילי פירושו שההתחייבויות השוטפות גבוהות מהנכסים השוטפים.'
    )}</p>
    ${state.secondary==='distress'?`<p class="notice">${t(
      'The event is a new original 8-K filing with item 1.03 or 2.04 during that year. A merger or emergence from earlier bankruptcy may also trigger a filing. This is a disclosure count. A missing notice cannot establish financial health, especially after an exit.',
      'האירוע הוא דיווח מקורי חדש בטופס 8-K לפי סעיף 1.03 או 2.04 באותה שנה. גם מיזוג או יציאה מהליך פשיטת רגל קודם עשויים להביא לדיווח כזה. נספרו דיווחים בלבד. היעדר דיווח אינו מעיד על חוסן פיננסי, במיוחד לאחר יציאה מהשוק.'
    )}</p>`:''}
    ${outcomeComparison('secondary')}</section>`;
}
