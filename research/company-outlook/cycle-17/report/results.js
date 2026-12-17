const modelExplanation = () => ({
  q1:t('Carry the year-over-year change in nine-month operating margin into the next first quarter. This gives the same warning as the nine-month change alone.',
       'מחילים את השינוי השנתי בשיעור הרווח התפעולי של תשעת החודשים על הרבעון הראשון הבא. ההתרעה זהה לזו של תשעת החודשים לבדם.'),
  current:t('Add the prior fourth quarter’s sales and operating profit to the published nine months. Compare that annual margin with last year’s.',
       'מוסיפים לתשעת החודשים שפורסמו את המכירות ואת הרווח התפעולי של הרבעון הרביעי אשתקד. משווים את שיעור הרווח השנתי לשנה שעברה.'),
  future:t('Repeat the year-over-year change in operating margin for the latest twelve months through September. Each twelve-month window covers all four seasons.',
       'חוזרים על השינוי השנתי בשיעור הרווח התפעולי ב־12 החודשים שהסתיימו בספטמבר. כל תקופה כזו כוללת את כל עונות השנה.'),
  long:t('Use half the change in nine-month operating margin over two years as the expected one-year change. This assumes a steady pace.',
       'מחצית מהשינוי במשך שנתיים בשיעור הרווח התפעולי בתשעת החודשים משמשת כאומדן לשינוי בשנה אחת. ההנחה היא שקצב השינוי קבוע.')
})[state.horizon];

function comparisonChart(rows) {
  const descriptions = {
    accuracy:t('Correct calls among graded cases. The dashed mark is the 75% goal.','תחזיות נכונות מתוך המקרים שנבדקו. הקו המקווקו מסמן את היעד של 75%.'),
    balanced:t('Mean of the detection rate and the share of non-declines correctly identified.','ממוצע שיעור הזיהוי של הירידות ושיעור הזיהוי של המקרים ללא ירידה.'),
    precision:t('Actual declines among all warnings. A dash means no warnings.','ירידות בפועל מתוך כלל ההתרעות. קו מציין שאין התרעות.'),
    recall:t('Detected declines among all declines.','ירידות שזוהו מתוך כלל הירידות.'),
    fn:t('Misses as a share of all declines. Lower is better.','החמצות מתוך כלל הירידות. עדיף שיעור נמוך.'),
    fp:t('False warnings as a share of all other outcomes. Lower is better.','התרעות שווא מתוך כלל המקרים ללא ירידה. עדיף שיעור נמוך.'),
    severe:t('Missed declines from operating profit to operating loss as a share of graded cases. Lower is better.','החמצות של ירידה מרווח תפעולי להפסד תפעולי מתוך כל המקרים שנבדקו. עדיף שיעור נמוך.')
  };
  const options = Object.fromEntries(Object.keys(descriptions).map(k=>[k,fieldNames()[k]]));
  const heading = t('Same companies and periods','אותן חברות ואותן תקופות');
  const h = metrics('early'), declines = rows.filter(c=>c.actual).length;
  const bars = modelKeys.map(k=>{
    const m = score(rows,k), x = fractionFields(m)[state.measure];
    const value = x ? rate(...x) : m.balanced;
    return `<div class="plot-row ${k==='early'?'selected':''}">
      <span>${nameOf(k)}</span>
      <span class="track ${state.measure==='accuracy'?'goal':''}" dir="ltr" aria-hidden="true">
        ${valid(value)?`<i class="bar ${k}" style="width:${value}%"></i>`:''}
      </span>
      <strong>${pct(value)}</strong>
      ${x ? `<span class="count">${frac(...x)}</span>` : ''}
    </div>`;
  });
  return `<section class="card plot ${state.measure==='balanced'?'balanced':''}" aria-label="${heading}">
    <div class="line"><h2>${heading}</h2>${select('measure',t('Measure','מדד'),options)}</div>
    <p class="meta">${t(
      `All models could be graded in ${frac(rows.length,h.attempts)} attempts. Of those, ${count(declines)} had a decline.`,
      `ב־${frac(rows.length,h.attempts)} ניסיונות אפשר היה לבדוק את כל המודלים. ב־${count(declines)} מהם נרשמה ירידה.`)}
      ${descriptions[state.measure]}</p>
    ${rows.length ? `<div class="plot-row axis" aria-hidden="true">
      <span></span><span class="ticks" dir="ltr"><span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span></span>
    </div>${bars.join('')}` : `<p>${t('No common sample. See the paired comparisons below.','אין מדגם משותף. אפשר לעיין בהשוואות המזווגות בהמשך.')}</p>`}
    <p class="meta">${t(
      'A negative peer call counts as a warning for v6, v7 and the peer benchmark. Their original three-way targets are shown separately under Reliability.',
      'תחזית שלילית ביחס לקבוצת ההשוואה נחשבת להתרעה בגרסאות v6 ו־v7 ובמדד הייחוס היחסי. תוצאות הסיווג המקורי לשלושה כיוונים מוצגות בנפרד בפרק האמינות.'
    )}</p>
  </section>`;
}

function tradeoff(m) {
  if (!m.n) return t('No matched outcomes.','אין תוצאות תואמות.');
  const saved = m.base_fn - m.fn, extra = m.fp - m.base_fp;
  let text = t(
    `The third-quarter rule missed ${m.base_fn} declines and raised ${m.base_fp} false alarms. This method missed ${m.fn} and raised ${m.fp}.`,
    `הכלל של הרבעון השלישי החמיץ ${m.base_fn} ירידות והפיק ${m.base_fp} התרעות שווא. השיטה הזאת החמיצה ${m.fn} ירידות והפיקה ${m.fp} התרעות שווא.`);
  if (saved*extra>0) {
    const ratio = num((extra/saved).toFixed(2));
    text += ' '+(saved>0 ? t(
      `That costs ${ratio} extra false alarms per additional decline detected, on balance.`,
      `בסיכום הכולל נוספו ${ratio} התרעות שווא לכל ירידה נוספת שזוהתה.`)
      : t(`That avoids ${ratio} false alarms per additional decline missed, on balance.`,
      `בסיכום הכולל נחסכו ${ratio} התרעות שווא לכל ירידה נוספת שהוחמצה.`));
  }
  return text;
}
function pairedHeadline() {
  const m = metrics('early');
  return `<aside>
    <h2>${t('Early warning vs. the latest quarter','התרעה מוקדמת מול הרבעון האחרון')}</h2>
    <p>${modelExplanation()}</p>
    <strong class="big">${pct(m.accuracy)}</strong>
    <p>${t(
      `${frac(m.tp+m.tn,m.n)} correct, compared with ${frac(m.base_hits,m.n)} for the company's own third quarter.`,
      `${frac(m.tp+m.tn,m.n)} תחזיות נכונות, לעומת ${frac(m.base_hits,m.n)} לפי הרבעון השלישי של החברה.`)}</p>
    <hr>
    <p>${tradeoff(m)}</p>
    <p>${t(
      `Accuracy difference in percentage points, with a 95% range`,
      `הפרש בדיוק בנקודות אחוז, עם טווח של 95%`)}<strong class="gap">${pp(m.delta)} · ${rng(m.dlo,m.dhi)}</strong></p>
    <p class="scope">${t(
      'This pair includes every case with both calls and a known outcome. Requiring all models can shrink the sample.',
      'ההשוואה כוללת את כל המקרים עם שתי התחזיות ותוצאה ידועה. כשדורשים את כל המודלים המדגם עלול להצטמצם.')}</p>
    ${go('companies',t('Inspect missed declines','בדיקת ירידות שהוחמצו'),'data-method="early" data-result="fn"')}
  </aside>`;
}
function definitions() {
  return detail('terms',t('How to read these numbers','איך לקרוא את התוצאות'),`<p>${t(
    'Operating margin is operating profit divided by positive sales. A fall from 10.0% to 9.5% is exactly half a percentage point and stays outside the target. A fall to 9.4% qualifies. Classification uses unrounded figures.',
    'שיעור הרווח התפעולי הוא הרווח התפעולי חלקי מכירות חיוביות. ירידה מ־10.0% ל־9.5% היא בדיוק חצי נקודת אחוז ולכן אינה נכללת ביעד. ירידה ל־9.4% נכללת. הסיווג נעשה לפני העיגול.')}</p>
    <p>${t(
    'Accuracy counts all correct decisions. Recall measures how many declines were detected. Precision measures how many warnings were justified. Balanced accuracy gives equal weight to recall and the share of non-declines correctly identified. A dash means the value cannot be calculated.',
    'הדיוק הוא שיעור התחזיות הנכונות. שיעור הזיהוי הוא חלקן של הירידות שזוהו מכלל הירידות. שיעור ההתרעות המוצדקות הוא חלקן של ההתרעות שהתממשו. דיוק מאוזן נותן משקל שווה לשיעור זיהוי הירידות ולשיעור הזיהוי של המקרים ללא ירידה. קו מציין נתון חסר או לא מוגדר.')}</p>
    <p>${t(
    'Misses are actual declines without a warning. False alarms are warnings without the defined decline. A severe miss includes a move from positive operating profit to loss. Those cases are already counted among misses.',
    'החמצה היא ירידה בפועל ללא התרעה. התרעת שווא היא התרעה ללא ירידה העומדת בהגדרה. החמצה חמורה כוללת מעבר מרווח תפעולי להפסד. החמצות אלה כבר נכללות בכלל ההחמצות.')}</p>
    <p>${t(
    'Forecast coverage counts calls even when the outcome is missing. A paired grade needs both the selected call and the latest-quarter rule plus an outcome. The 95% ranges reflect resampling of linked groups and years. The same companies and events recur across rows.',
    'כיסוי התחזיות כולל גם תחזיות שהתוצאה שלהן חסרה. בדיקה מזווגת מחייבת תחזית של השיטה ושל כלל הרבעון האחרון וכן תוצאה ידועה. טווחי 95% משקפים דגימה חוזרת של קבוצות קשורות ושנים. אותן חברות ואותם אירועים חוזרים בשורות שונות.')}</p>`);
}
function fullTable(rows) {
  const l = fieldNames();
  const values = modelKeys.map(k=>{
    const m = score(rows,k);
    return [nameOf(k), frac(m.tp+m.tn,m.n), pct(m.accuracy), pct(m.balanced), pct(m.precision), pct(m.recall),
            frac(m.fn,m.tp+m.fn),frac(m.fp,m.fp+m.tn),count(m.severe)];
  });
  return table(t('Full comparison on common cases','השוואה מלאה במקרים המשותפים'),[
    t('Method','שיטה'),t('Correct','נכונות'),l.accuracy,l.balanced,l.precision,l.recall,l.fn,l.fp,l.severe
  ],values,'wide-table');
}
function conclusion() {
  const {early:e,q3own:q,annual:a,never,nineown:n} = data.common[state.horizon];
  const words = {
    q1:t(
      `The third quarter had ${q.fn} misses and ${q.fp} false alarms. The nine-month transfer increased both counts to ${e.fn} and ${e.fp}. Smoothing the latest quarter did not improve early detection.`,
      `ברבעון השלישי היו ${q.fn} החמצות ו־${q.fp} התרעות שווא. העברת השינוי מתשעת החודשים העלתה את שני המספרים ל־${e.fn} ול־${e.fp}. מיתון השפעת הרבעון האחרון לא שיפר את הזיהוי המוקדם.`),
    current:t(
      `The estimate adds ${e.tp+e.tn-n.tp-n.tn} correct calls to the published nine months and misses ${e.fn-n.fn} more declines. This narrow gain in a largely reported year did not carry into a full future year.`,
      `האומדן הוסיף ${e.tp+e.tn-n.tp-n.tn} תחזיות נכונות לעומת תשעת החודשים שפורסמו, אך החמיץ עוד ${e.fn-n.fn} ירידות. השיפור הקטן בשנה שרובה כבר דווחה לא נשמר בשנה עתידית מלאה.`),
    future:t(
      `Compared with the latest quarter, the experiment caught ${q.fn-e.fn} more declines but added ${e.fp-q.fp} false alarms. Severe misses rose from ${q.severe} to ${e.severe}. Repeating the prior year had fewer misses (${a.fn}) and fewer false alarms (${a.fp}) than either. Never warning scored ${pct(never.accuracy)} and missed all ${never.fn} declines.`,
      `בהשוואה לרבעון האחרון זיהה הניסוי עוד ${q.fn-e.fn} ירידות, אך הוסיף ${e.fp-q.fp} התרעות שווא. מספר ההחמצות החמורות עלה מ־${q.severe} ל־${e.severe}. בחזרה על השנה הקודמת היו פחות החמצות (${a.fn}) ופחות התרעות שווא (${a.fp}) מבשתי השיטות. ללא התרעות הדיוק הגיע ל־${pct(never.accuracy)} אך כל ${never.fn} הירידות הוחמצו.`),
    long:t(
      `The two-year trend detected ${q.fn-e.fn} extra declines at the cost of ${e.fp-q.fp} more false alarms than the latest quarter. Severe misses fell from ${q.severe} to ${e.severe}. Only ${e.years} forecast years support this comparison.`,
      `המגמה הדו־שנתית זיהתה עוד ${q.fn-e.fn} ירידות במחיר של ${e.fp-q.fp} התרעות שווא נוספות לעומת הרבעון האחרון. מספר ההחמצות החמורות ירד מ־${q.severe} ל־${e.severe}. רק ${e.years} שנות תחזית עומדות בבסיס ההשוואה.`)
  };
  return `<p class="notice">${words[state.horizon]}</p>`;
}
function commonIntervals() {
  const heading = t('Uncertainty on the common sample','אי־ודאות במדגם המשותף');
  return detail('common-intervals',heading,`<p>${t(
    'These 95% ranges use only the cases with every model and benchmark available. The change is measured in percentage points against the company’s own third-quarter warning.',
    'טווחי 95% מבוססים רק על המקרים שבהם היו כל המודלים ומדדי הייחוס זמינים. השינוי נמדד בנקודות אחוז מול ההתרעה של החברה ברבעון השלישי.'
  )}</p>${table(heading,[t('Method','שיטה'),t('Correct','נכונות'),t('95% accuracy range','טווח דיוק 95%'),fieldNames().delta,t('95% change range (pp)','טווח השינוי 95% (נ״א)')],
    modelKeys.map(k=>{
      const m=data.common[state.horizon][k];
      return [nameOf(k),frac(m.tp+m.tn,m.n),rng(m.lo,m.hi,false),pp(m.delta),rng(m.dlo,m.dhi)];
    }))}`);
}
function results() {
  const common = cases().filter(complete);
  const {early} = data.common[state.horizon];
  return `<h1>${t(`Early warning missed ${early.fn} of ${early.tp+early.fn} declines`,`התרעה מוקדמת החמיצה ${early.fn} מתוך ${early.tp+early.fn} ירידות`)}</h1>
  <p class="lead">${t(
    'A decline is a drop of more than 0.5 percentage points in the company’s operating margin year over year. These historical results do not establish reliable accuracy of 75%.',
    'ירידה היא שחיקה של יותר מחצי נקודת אחוז בשיעור הרווח התפעולי של החברה לעומת התקופה המקבילה. התוצאות ההיסטוריות אינן מבססות דיוק אמין של 75%.')}</p>
  ${periods()}
  ${conclusion()}
  <div class="split">${comparisonChart(common)}${pairedHeadline()}</div>
  <p class="meta source-caution">${t(
    'Original filings showed that revenue tags for two pipeline companies covered only part of their sales. The automated results remain unchanged for audit. See the separate source check below.',
    'בדוחות המקוריים של שתי חברות להולכת גז נמצא שתיוג ההכנסות כלל רק חלק מהמכירות. תוצאות החישוב האוטומטי נשמרו ללא שינוי לצורכי ביקורת. בהמשך מוצגת בדיקה נפרדת מול המקורות.'
  )}</p>
  <section><h2>${t('Which errors matter?','אילו טעויות חשובות?')}</h2>
  <p>${t(
    'The table uses the same complete cases as the chart. Misses are divided by declines and false alarms by other outcomes. Severe misses count overlooked transitions from operating profit to loss. An avoided review and an avoided investment loss have different values. No cost is assigned here.',
    'הטבלה מבוססת על אותם מקרים מלאים שבתרשים. החמצות מוצגות מתוך הירידות והתרעות שווא מתוך שאר התוצאות. החמצות חמורות הן מעברים מרווח תפעולי להפסד שלא זוהו. לחיסכון בבדיקה ולמניעת הפסד בהשקעה יש ערך שונה. לא הונחה כאן עלות כספית.')}</p>
  ${fullTable(common)}
  ${commonIntervals()}
  ${definitions()}</section>
  ${supplement('results')}
  <section><h2>${t('Coverage and paired comparisons','כיסוי והשוואות מזווגות')}</h2>
  <p>${t(
    'Open a method for its calculation, limits and results against the company’s own third quarter on the same rows. Each pair can use a different sample. Original peer calls were repurposed as warnings. Annual v6 was designed for the year underway.',
    'אפשר לפתוח כל שיטה כדי לראות את החישוב, המגבלות והתוצאות מול הרבעון השלישי של החברה באותם מקרים. לכל זוג ייתכן מדגם שונה. התחזיות היחסיות שימשו כאן כהתרעות. הגרסה השנתית v6 נועדה במקור לשנה הנוכחית.')}</p>
  ${modelKeys.map(k=>methodRow(k)).join('')}</section>
  <div class="columns">
    <section><h2>${t('What changed in the accounts?','מה השתנה בדוחות?')}</h2>
      <p>${t('An inventory ratio can rise even when stock falls. Check the mix, ownership, order coverage and delivery dates before treating it as unsold goods.',
           'יחס המלאי למכירות יכול לעלות גם כשהמלאי קטן. כדאי לבדוק את ההרכב, הבעלות, הכיסוי בהזמנות ומועדי המסירה לפני שמסיקים שהסחורה לא נמכרה.')}</p>
      ${go('factors',t('Review the indicators','בדיקת סימני האזהרה'))}</section>
    <section><h2>${t('Would this change a decision?','האם ההתרעה משנה החלטה?')}</h2>
      <p>${t('Reconstruct what was public, what happened later and which facts would have justified revising the investment case. A price or a trade requires a separate valuation.',
           'כדאי לשחזר מה פורסם בזמן אמת, מה קרה בהמשך ואילו עובדות הצדיקו שינוי בהערכת ההשקעה. תמחור או החלטת מסחר דורשים הערכת שווי נפרדת.')}</p>
      ${go('studies',t('Read the company studies','לניתוח החברות'))}</section>
  </div>`;
}

