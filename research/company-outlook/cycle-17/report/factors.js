function compareRows(k,m) {
  const rows = cases().filter(c=>usable(c,k)), q = score(rows,'q3own'), headings=fieldNames();
  const pair = [[k,m],['q3own',q]];
  const label=t('Same cases for each pair','אותם מקרים בכל זוג')+' · '+local(defs[k].name);
  const measures = table(label,[t('Method','שיטה'),t('Correct','נכונות'),headings.accuracy,headings.balanced,headings.precision,headings.recall,headings.fn,headings.fp,headings.severe],
    pair.map(([id,v])=>[nameOf(id),frac(v.tp+v.tn,v.n),pct(v.accuracy),pct(v.balanced),pct(v.precision),pct(v.recall),frac(v.fn,v.tp+v.fn),frac(v.fp,v.fp+v.tn),count(v.severe)]),'wide-table');
  const counts = `<div class="figures">
      ${labelValue(t('Correct warnings','התרעות מוצדקות'),count(m.tp))}
      ${labelValue(t('Correct non-warnings','היעדר התרעה מוצדק'),count(m.tn))}
      ${labelValue(t('Errors corrected vs. Q3','טעויות שתוקנו לעומת רבעון 3'),count(m.won))}
      ${labelValue(t('New errors vs. Q3','טעויות שנוספו לעומת רבעון 3'),count(m.lost))}
    </div>`;
  const ranges = `<p>${t(
    `The 95% range for this method’s accuracy is ${rng(m.lo,m.hi,false)}. The paired difference against the third quarter is ${pp(m.delta)} percentage points, with a 95% range of ${rng(m.dlo,m.dhi)}.`,
    `טווח 95% לדיוק השיטה הוא ${rng(m.lo,m.hi,false)}. ההפרש המזווג מול הרבעון השלישי הוא ${pp(m.delta)} נקודות אחוז, בטווח 95% של ${rng(m.dlo,m.dhi)}.`)}</p>`;
  const checks = `<p class="meta">${t(
    `Macro F1 averages the F1 scores for decline and non-decline (${pct(m.f1)}). Resampling uses ${count(m.groups)} linked groups and ${count(m.years)} origin years. The 95% ranges for the changes in miss and false-positive rates are ${rng(m.miss_lo,m.miss_hi)} and ${rng(m.fp_lo,m.fp_hi)} percentage points.`,
    `ממוצע מדדי F1 לירידה ולאי־ירידה הוא ${pct(m.f1)}. הדגימה החוזרת כוללת ${count(m.groups)} קבוצות קשורות ו־${count(m.years)} שנות תחזית. טווחי 95% לשינוי בשיעור ההחמצות ובשיעור התרעות השווא הם ${rng(m.miss_lo,m.miss_hi)} ו־${rng(m.fp_lo,m.fp_hi)} נקודות אחוז, בהתאמה.`
  )}</p><p class="meta">${t(
    `Among all paired calls, resolving every unknown disagreement against or for this method would bound the difference in accuracy at ${rng(m.bound_lo,m.bound_hi)} points. These limits describe extreme scenarios.`,
    `בכל התחזיות המזווגות, אם כל מחלוקת ללא תוצאה תוכרע לרעת השיטה או לטובתה, ההפרש בדיוק ינוע בין הגבולות ${rng(m.bound_lo,m.bound_hi)} בנקודות אחוז. אלה מצבי קיצון ולא רווח סמך.`
  )}</p>`;
  return (k==='q3own' ? '' : `<p>${tradeoff(m)}</p>`)+measures+counts+ranges+checks;
}

function methodRow(k,rank=0) {
  const m = metrics(k), l = fieldNames(), def = defs[k];
  const rankText = rank && m.n ? `<span class="rank">${rank}</span>` : '';
  const detection = def.group==='factor' ? `<small>${m.n?t(
    `Detected ${frac(m.tp,m.tp+m.fn)} · ${m.fp} false alarms`,
    `זוהו ${frac(m.tp,m.tp+m.fn)} · ${m.fp} התרעות שווא`
  ):t('No matched data','אין נתונים תואמים')}</small>`:'';
  const heading = `<span class="method-name">${rankText}${nameOf(k)}${detection}</span>
    ${labelValue(l.n,frac(m.n,m.attempts))}
    ${def.group==='factor' && ['precision','recall','balanced'].includes(state.sort) ? labelValue(l[state.sort],pct(m[state.sort])) : labelValue(l.accuracy,pct(m.accuracy))}
    ${labelValue(l.delta,pp(m.delta))}
    ${labelValue(t('95% range (pp)','טווח 95% (נ״א)'),rng(m.dlo,m.dhi))}`;
  const info = `<p><b>${t('Test','בדיקה')}</b> · ${narrative(def.formula)}</p>
    <p><b>${t('Interpretation','משמעות')}</b> · ${narrative(def.caution)}</p>
    <p>${t(
      `A prediction was possible in ${frac(m.issued,m.attempts)} attempts (${pct(rate(m.issued,m.attempts))}). ${count(m.n)} had both a third-quarter benchmark and a grade.`,
      `ניתן היה להפיק תחזית ב־${frac(m.issued,m.attempts)} ניסיונות (${pct(rate(m.issued,m.attempts))}). ב־${count(m.n)} מקרים היו גם נתוני ייחוס לרבעון השלישי ותוצאה לבדיקה.`)}</p>
    ${m.n ? compareRows(k,m) : `<p>${t('No grade is possible in the matched sample.','אין מקרים שאפשר לבדוק במדגם המזווג.')}</p>`}
    <div class="actions">${go('companies',t('Explore predictions','בדיקת התחזיות'),`data-method="${k}" data-result="all"`)}
    ${m.fn ? go('companies',t('Missed declines','ירידות שהוחמצו'),`data-method="${k}" data-result="fn"`):''}
    ${m.fp ? go('companies',t('False alarms','התרעות שווא'),`data-method="${k}" data-result="fp"`):''}</div>`;
  return detail('method-'+k,heading,info,'method');
}

function subgroupTable() {
  const l = fieldNames(), k = state.method;
  const rows = cases().filter(c=>usable(c,k));
  const line = (label,list)=>{
    const m = score(list,k), b = score(list,'q3own');
    return [label,count(m.n),pct(m.accuracy),pct(b.accuracy),pct(m.balanced),frac(m.fn,m.tp+m.fn),frac(m.fp,m.tn+m.fp),count(m.severe)];
  };
  const tableRows = [
    ...Object.entries(labels()).filter(([id])=>id!=='common')
      .map(([id,label])=>line(id==='all'?t('All matched cases','כל המקרים המזווגים'):label,rows.filter(c=>subset(c,id)))),
    ...originYears().map(y=>line(t('Origin ','שנת תחזית ')+y,rows.filter(c=>String(c.year)===y)))
  ];
  return `<section><div class="line"><h2>${t('Does the signal travel?','האם הממצא חוזר בקבוצות אחרות?')}</h2>
    ${select('method',t('Rule to examine','שיטה לבדיקה'),methods())}</div>
    <p>${t(
      'These overlapping slices use matched forecasts and outcomes for the selected rule and the latest quarter. A small group or a single year can produce a large swing.',
      'הקבוצות חופפות. בכל קבוצה נבדקו אותן תחזיות ותוצאות לפי השיטה שנבחרה ולפי הרבעון האחרון. מדגם קטן או שנה בודדת עלולים להשפיע מאוד על התוצאה.'
    )}</p>
    ${table(t('Sample and period checks','בדיקות לפי מדגם ותקופה'),[
      t('Scope','קבוצה'),l.n,l.accuracy,t('Q3 accuracy','דיוק רבעון 3'),l.balanced,l.fn,l.fp,l.severe
    ],tableRows,'wide-table')}
    <p class="meta">${t(
      'The training exclusion removes groups with any company seen in 2012–17. Matching comparison figures require agreement of comparative sales and operating profit with the original filing. The non-reuse check admits groups in time order and excludes any previously admitted company, including peers. Manufacturing covers SIC 2000–3999. US rates compare the June federal funds target upper bound with the previous June.',
      'מחוץ לקבוצות האימון נשארות רק קבוצות שאין בהן חברה שהופיעה בשנים 2012–2017. התאמת נתוני ההשוואה דורשת שמכירות ורווח תפעולי יתאימו לדוח המקורי. בבדיקה ללא שימוש חוזר מכניסים קבוצות בסדר כרונולוגי ומחריגים כל חברה שכבר נכללה, גם כחברת השוואה. תעשייה כוללת קודי SIC בטווח 2000–3999. בריבית ארה״ב משווים את הגבול העליון של ריבית היעד ביוני ליוני אשתקד.'
    )}</p>
    ${go('companies',t('Filter the individual cases','סינון המקרים הבודדים'),`data-method="${k}" data-result="all"`)}
    </section>`;
}
function factors() {
  const l = fieldNames();
  const order = {delta:l.delta, recall:l.recall, precision:l.precision, balanced:l.balanced, n:t('Graded cases','מספר מקרים שנבדקו')};
  const value = k => metrics(k)[state.sort] ?? -Infinity;
  const ranking = keys('factor').sort((a,b)=>value(b)-value(a));
  const filters = {
    all:t('All indicators','כל הסימנים'),
    saved:t('Fewer missed declines','פחות החמצות'),
    fewer:t('Fewer misses, no added alarms','פחות החמצות בלי עוד התרעות שווא'),
    cost:t('Fewer misses, more false alarms','פחות החמצות ויותר התרעות שווא'),
    severe:t('Fewer severe misses','פחות החמצות חמורות')
  };
  const visible = ranking.filter(k=>{
    const m=metrics(k), better=m.n>0 && m.fn<m.base_fn;
    return {
      all:true, saved:better, fewer:better&&m.fp<=m.base_fp, cost:better&&m.fp>m.base_fp,
      severe:m.n>0 && m.severe<m.base_severe
    }[state.balance];
  });
  const rank = i => ranking.findIndex(k=>value(k)===value(ranking[i]))+1;
  const top = metrics(ranking[0]);
  return `<h1>${t('One warning at a time','בדיקה של כל סימן בנפרד')}</h1>
    <p class="lead">${t(
      'Each indicator stands alone. The default order shows the change in accuracy against the company’s own third quarter, in percentage points. Different disclosures mean different samples. No ranking proves a reliable advantage.',
      'כל סימן נבדק לבדו. סדר ברירת המחדל משקף את השינוי בדיוק מול הרבעון השלישי של החברה בנקודות אחוז. הבדלים בגילוי מובילים למדגמים שונים. הדירוג אינו מוכיח יתרון מהימן.'
    )}</p>
    ${periods()}
    ${state.sort==='delta'&&state.balance==='all'?`<p class="notice">${t(
      `${nameOf(ranking[0])} leads on accuracy change. It caught ${frac(top.tp,top.tp+top.fn)} declines. On the same sample, never issuing a warning would have achieved ${pct(rate(top.tn+top.fp,top.n))} accuracy. Inspect recall before judging usefulness.`,
      `בראש הדירוג לפי שינוי בדיוק נמצא הסימן ״${nameOf(ranking[0])}״. הוא זיהה ${frac(top.tp,top.tp+top.fn)} ירידות. הימנעות מכל התרעה הייתה מניבה דיוק של ${pct(rate(top.tn+top.fp,top.n))} באותו מדגם. להערכת התועלת חשוב לבחון גם את שיעור הזיהוי.`
    )}</p>`:''}
    <section><h2>${t(`${ranking.length} historical tests`,`${ranking.length} בדיקות היסטוריות`)}</h2>
    <div class="paired-filters">
      ${select('balance',t('Change vs. Q3','שינוי מול רבעון 3'),filters)}
      ${select('sort',t('Rank by','דירוג לפי'),order)}
    </div>
    <p class="meta">${t(
      'Quarterly and nine-month changes use the same period a year earlier unless specified. Open a test for the calculation, coverage and errors. The 95% range is for the paired accuracy change. A range crossing zero allows a reversal. No adjustment for testing multiple hypotheses.',
      'השינויים ברבעון ובתשעת החודשים נמדדים מול התקופה המקבילה אשתקד אלא אם צוין אחרת. בפתיחת בדיקה מוצגים החישוב, הכיסוי והטעויות. טווח 95% מתייחס לשינוי המזווג בדיוק. אם הטווח חוצה אפס, גם היפוך במסקנה אפשרי. הטווחים לא תוקנו לריבוי השערות.'
    )}</p>
    <div class="actions">${go('factors-check',t('Compare industries and years','השוואה לפי ענף ושנה'))}</div>
    <p class="meta" role="status">${visible.length?t(
      `Showing ${visible.length} of ${ranking.length}. Ranks refer to the full list. The filter compares counts within each matched pair.`,
      `מוצגים ${visible.length} מתוך ${ranking.length}. המיקום בדירוג מתייחס לרשימה המלאה. הסינון משווה את הספירות בכל זוג תואם.`
    ):t('No indicator meets these conditions. Change the filter to see other comparisons.','אין סימן שעומד בתנאים אלה. אפשר לשנות את הסינון כדי לראות השוואות אחרות.')}</p>
    ${visible.map(k=>methodRow(k,valid(value(k))?rank(ranking.indexOf(k)):0)).join('')}</section>
    ${definitions()}
    <div id="factors-check" tabindex="-1">${subgroupTable()}</div>
    ${supplement('factors')}`;
}

