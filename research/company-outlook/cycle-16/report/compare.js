function ruleText(h) {
  return ({
    q1:t(
      'Repeat third-quarter sales growth. Add the year-over-year change in third-quarter net margin to the previous first quarter’s margin. This preserves the seasonal mix. A one-time expense in either quarter can distort it.',
      'משתמשים בקצב צמיחת המכירות של הרבעון השלישי. לשיעור הרווח הנקי ברבעון הראשון הקודם מוסיפים את השינוי השנתי בשיעור הרווח הנקי ברבעון השלישי. כך נשמר התמהיל העונתי, אבל הוצאה חד־פעמית באחד הרבעונים עלולה לעוות את התחזית.'
    ),
    current:t(
      'Start with nine months of reported dollars. Subtract last year’s first nine months from its full year to reconstruct the fourth quarter. Project that quarter using third-quarter sales growth and the change in net margin. Add projected sales and net profit to the reported figures before calculating annual ratios. Reclassifications can invalidate the subtraction.',
      'מתחילים בסכומים המדווחים של תשעת החודשים הראשונים. מחסרים מהשנה הקודמת את תשעת החודשים הראשונים שלה כדי לשחזר את הרבעון הרביעי. מעדכנים את הרבעון לפי צמיחת המכירות והשינוי בשיעור הרווח הנקי ברבעון השלישי. מחברים את המכירות והרווח הנקי החזויים לנתונים שפורסמו ורק אז מחשבים יחסים שנתיים. שינוי בסיווג החשבונאי עלול לפגוע בחישוב.'
    ),
    future:t(
      'Use year-over-year sales growth and net margin over the twelve months to September. In each of the two comparison periods, subtract nine months from the corresponding full year and add the next nine months. All seasons are represented, but old gains can dominate.',
      'משתמשים בצמיחה השנתית במכירות ובשיעור הרווח הנקי ב־12 החודשים שהסתיימו בספטמבר. לכל אחת משתי התקופות מחסרים תשעה חודשים מהשנה המלאה ומוסיפים את תשעת החודשים הבאים. כך כוללים את כל העונות, אבל רווחים ישנים עדיין עלולים להטות את התוצאה.'
    ),
    long:t(
      'Use the first nine months of three consecutive years. Annual sales growth equals the square root of the latest sales divided by sales two years earlier, minus one. The median net margin limits the influence of one extreme year. Deals, a change in the business or a strong fourth quarter can defeat both assumptions.',
      'משתמשים בתשעת החודשים הראשונים של שלוש שנים רצופות. הצמיחה השנתית שווה לשורש הריבועי של היחס בין המכירות האחרונות למכירות לפני שנתיים, פחות אחת. חציון שיעורי הרווח הנקי מצמצם את ההשפעה של שנה חריגה אחת. עסקאות, שינוי בפעילות או רבעון רביעי חזק עלולים לערער את שתי ההנחות.'
    )
  })[h];
}
function compare() {
  const h = horizon(), methods = methodNames(), v7 = model(h,'v7');
  const base = h.id === 'current' ? 'nine' : 'q3';
  const neutral = data.cases.filter(c=>c.h===h.id && c.v7==='flat' && c.actual==='flat');
  const shifted = neutral.filter(c=>c.axis).length;
  const rows = h.methods.map(m => [
    methods[m.id],
    `<div class="mini">${bar(m,true)}<strong>${pct(m.hits,m.n)}</strong></div>`,
    frac(m.hits,m.n), interval(m), frac(m.misses,m.declines), frac(m.false,m.n - m.declines), count(m.severe)
  ]);
  const versus = h.vs.map(r => {
    const ref = model(h,r.id);
    return [methods[r.id],pp(r.delta),interval(r,true),diff(v7.hits - ref.hits),diff(v7.misses - ref.misses),diff(v7.severe - ref.severe)];
  });
  return `<h1>${t('How v7 compares','השוואת התחזיות')}</h1>
    ${periods()}${windowNote(h.id)}
    <div class="box">
      <div class="numbers">
        ${[[frac(h.graded,h.attempted),t('Graded attempts','מקרים שנבדקו')],
           [pct(h.graded,h.attempted),t('Coverage','כיסוי')],
           [count(h.issuers),t('Distinct target companies','חברות יעד שונות')],
           [count(h.fallback),t('Backup calls among grades','תחזיות גיבוי שקיבלו ציון')]].map(([v,l])=>`<div><strong>${v}</strong>${l}</div>`).join('')}
      </div>
      ${table(t('Matched outcomes','תוצאות שניתנות להשוואה'),[
        t('Method','שיטה'),t('Accuracy','דיוק'),t('Hits / graded','נכונות / נבדקו'),t('95% Wilson range','טווח וילסון 95%'),
        t('Misses / declines','החמצות / ירידות'),t('False / nonnegative','התרעות שווא / ללא ירידה'),t('Severe','חמורות')
      ], rows,'compare-table')}
      <p class="note"><span class="screen">${t('The dashed line marks 75%.','הקו המקווקו מסמן 75%.')}</span> ${t('Wilson intervals assume independent observations. Repeated targets, common peers and years weaken that assumption.','טווחי וילסון מניחים תצפיות בלתי תלויות. חברות שחוזרות במדגם, חברות השוואה משותפות ושנים משותפות מחלישות את ההנחה.')}</p>
      <p class="note">${h.id!=='current'?t('Annual v6 was designed for the year underway. It is shown here only for comparison. ','הגרסה השנתית v6 נועדה לשנה שכבר החלה. היא מוצגת כאן להשוואה בלבד. '):''}${grades()} ${riskNote()}</p>
      <p class="note">${t(
        `Of ${neutral.length} correct neutral v7 calls, ${shifted} put at least one of the two gaps in the wrong band. Several combinations of growth and margin can produce the same neutral result.`,
        `מתוך ${neutral.length} תחזיות ניטרליות נכונות בגרסה v7, ב־${shifted} מקרים סווג לפחות פער אחד באופן שגוי. כמה צירופים של צמיחה ורווחיות יכולים להוביל לאותה תוצאה ניטרלית.`
      )}</p>
      ${go('cases',t('Inspect individual predictions','בדיקת תחזיות בודדות'),h.id)}
    </div>
    <section><h2>${t('What v7 changes','מה משתנה בגרסה v7')}</h2>
      <p>${ruleText(h.id)}</p>
      <p>${t(
        `Calculate each company separately, then compare with peer medians. If any member lacks consistent inputs, the whole group uses the same backup method (${methods[base]}). Excluding those substitutions leaves ${frac(h.coreHits,h.coreN)} correct for v7 and ${frac(h.coreBaseHits,h.coreN)} for that benchmark.`,
        `מחשבים כל חברה בנפרד ומשווים לחציונים בקבוצה. אם חסרים נתונים עקביים לחברה אחת, כל הקבוצה עוברת לאותה שיטת גיבוי (${methods[base]}). ללא ההחלפות נותרו ${frac(h.coreHits,h.coreN)} תחזיות נכונות בגרסה v7 לעומת ${frac(h.coreBaseHits,h.coreN)} בשיטת הגיבוי.`
      )}</p>
      ${group('controls', t('How the other methods work','איך פועלות שיטות ההשוואה'),controls())}
    </section>
    ${legTests(h)}
    <section><h2>${t('Differences on the same cases','הפרשים באותם מקרים')}</h2>
      <p>${t('Subtract each comparison method from v7. A positive accuracy difference favors v7. Negative changes in errors favor v7.','מחסרים מהתוצאה של v7 את התוצאה של כל שיטת השוואה. הפרש חיובי בדיוק או הפרש שלילי במספר הטעויות הם לטובת v7.')}</p>
      ${table(t('Matched differences','הפרשים מזווגים'),[
        t('Compared with','בהשוואה לשיטה'),t('Accuracy (points)','דיוק (נקודות אחוז)'),t('95% range (points)','טווח 95% (נקודות אחוז)'),
        t('Correct calls','תחזיות נכונות'),t('Missed declines','ירידות שהוחמצו'),t('Severe errors','טעויות חמורות')
      ],versus)}
      <p class="note">${uncertainty()} ${t('For v7 accuracy, the corresponding range is','לדיוק של v7 הטווח המקביל הוא')} ${interval(data.ranges[h.id])}.</p>
    </section>`;
}
const diff = n => num(n > 0 ? '+' + n : n < 0 ? '−' + Math.abs(n) : 0);
function controls() {
  return `<p>${t(
    'Annual v6 is the existing annual model. Only the year underway is its intended target here. For other periods, the same annual call is a reference. The quarter, first nine months and prior year each repeat their own direction relative to peers. Always neutral predicts the middle category on every case.',
    'הגרסה השנתית v6 נועדה כאן רק לשנה שכבר החלה. בתקופות האחרות אותה תחזית שנתית משמשת להשוואה בלבד. שיטות הרבעון האחרון, תשעת החודשים הראשונים והשנה הקודמת חוזרות כל אחת על הכיוון היחסי באותה תקופה. השיטה הניטרלית בוחרת תמיד בקטגוריית האמצע.'
  )}</p><p>${t(
    'The historical mode uses the most frequent outcome from 2012–2017 forecasts with similar third-quarter gaps. Each sales and margin gap has three bands, making nine possible groups. A tie or fewer than 30 grades keeps the third-quarter direction.',
    'שיטת השכיח ההיסטורי בוחרת בתוצאה הנפוצה ביותר בתחזיות מהשנים 2012–2017 עם פערים דומים ברבעון השלישי. לכל אחד משני הפערים שלושה תחומים, ובסך הכול תשע קבוצות. בתיקו או בפחות מ־30 תוצאות חוזרים לכיוון של הרבעון השלישי.'
  )}</p>`;
}
