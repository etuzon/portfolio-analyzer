function chart() {
  const series = ['v6','q3','v7'];
  return `<div class="chart">
    <div class="chart-head">
      <h2>${t('Four forecasting horizons','ארבע תקופות חיזוי')}</h2>
      ${select('metric',t('Measure','מדד'),metricNames())}
    </div>
    <p class="note">${metricDescription()}</p>
    <div class="legend">${series.map(id => `<span><i class="series-${id}"></i>${methodNames()[id]}</span>`).join('')}</div>
    <div class="chart-row axis" aria-hidden="true">
      <span>${t('Period and coverage','תקופה וכיסוי')}</span>
      <span class="ticks" dir="ltr"><span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span></span>
      ${series.map(id => `<span>${id === 'q3' ? t('Q3','רבעון 3') : id}</span>`).join('')}
    </div>
    ${data.horizons.map(h => `<div class="chart-row">
      <div>${go('compare', horizonNames()[h.id], h.id)}
        <span class="small">${frac(h.graded,h.attempted)} ${t('graded','נבדקו')}</span>
      </div>
      <div class="tracks" dir="ltr">${series.map(id => bar(model(h,id))).join('')}</div>
      ${series.map(id => {
        const m = model(h,id);
        return `<div class="readout ${id}">
          <span class="key">${id === 'q3' ? t('Q3','רבעון 3') : id}</span>
          <strong>${pct(...measure(m))}</strong>
          <span class="small">${frac(...measure(m))}</span>
        </div>`;
      }).join('')}
    </div>`).join('')}
    <p class="note">${t(
      'Each row compares the same companies and periods. The current year includes nine months of published results. The rows overlap. Annual v6 serves as a reference outside the current year.',
      'בכל שורה משווים את אותן חברות באותן תקופות. בשנה הנוכחית כבר פורסמו תוצאות של תשעה חודשים. השורות חופפות. מחוץ לשנה הנוכחית הגרסה השנתית v6 משמשת להשוואה בלבד.'
    )}</p>
  </div>`;
}
function overview() {
  const future = data.horizons.find(h => h.id === 'future');
  const a = model(future, 'v7'), b = model(future, 'q3'), c = model(future, 'v6');
  return `<h1>${t('Does v7 catch deterioration earlier?','האם גרסה v7 מזהה הידרדרות מוקדם יותר?')}</h1>
    <p class="lead">${t(
      'Keep annual v6 unchanged. v7 missed more declines than the latest quarter at all three wholly future horizons. This review adds new readings of original filings. Previously accessible outcomes cannot establish reliable 75% accuracy on future forecasts.',
      'מומלץ להשאיר את הגרסה השנתית v6 ללא שינוי. בכל שלוש התקופות שהיו במלואן בעתיד החמיצה גרסה v7 יותר ירידות מחזרה על הרבעון האחרון. נוספו בדיקות חדשות של דוחות מקוריים. תוצאות שכבר היו נגישות אינן מוכיחות דיוק אמין של 75% בתחזיות עתידיות.'
    )}</p>
    <div class="landing">
      ${chart()}
      <aside>
        <h2>${t('A full year ahead','שנה שלמה קדימה')}</h2>
        <p>${t(
          `For the next full year, v7 matched ${frac(a.hits,a.n)} outcomes. Repeating the latest quarter matched ${num(b.hits)} and annual v6 matched ${num(c.hits)}.`,
          `בשנה המלאה הבאה היו לגרסה v7 בסך הכול ${frac(a.hits,a.n)} תחזיות נכונות. חזרה על הרבעון האחרון הניבה ${num(b.hits)} תחזיות נכונות והגרסה השנתית v6 הניבה ${num(c.hits)}.`
        )}</p>
        <strong class="big">${frac(a.misses,a.declines)}</strong>
        <p>${t(
          `relative declines went undetected by v7. The latest quarter missed ${num(b.misses)} and annual v6 missed ${num(c.misses)}. `,
          `מהירידות היחסיות לא זוהו בגרסה v7. חזרה על הרבעון האחרון החמיצה ${num(b.misses)} ירידות והגרסה השנתית v6 החמיצה ${num(c.misses)}. `
        )}</p>
        <p>${grades()}</p>
        ${go('cases',t('Inspect missed declines','בדיקת ירידות שהוחמצו'),'future').replace('<a ', '<a data-filter="misses" ')}
      </aside>
    </div>
    <section>
      <h2>${t('Can missing results rescue the forecast?','האם התוצאות החסרות משנות את המסקנה?')}</h2>
      <p>${t(
        'Even giving v7 every ungraded case as a hit leaves all three wholly future periods below 75%. These extremes apply only to the attempted companies and dates. They make no assumption about unseen forecasts.',
        'אפילו אם נניח שגרסה v7 צדקה בכל המקרים שלא נבדקו, שיעור ההצלחה נשאר מתחת ל־75% בכל שלוש התקופות שכולן בעתיד. גבולות אלה מתייחסים רק לחברות ולמועדים שנכללו בניסיון. אין כאן הנחה לגבי תחזיות חדשות.'
      )}</p>
      ${table(t('Limits on the original sample','גבולות במדגם המקורי'),[
        t('Target period','תקופת היעד'),t('Missing','חסרות'),t('If all wrong','אם כולן שגויות'),t('If all correct','אם כולן נכונות')
      ],data.horizons.map(h=>{
        const n=h.attempted, missing=n-h.graded, a=model(h,'v7').hits;
        const rate=k=>frac(k,n)+' · '+num((100*k/n).toFixed(2)+'%');
        return [horizonNames()[h.id],count(missing),rate(a),rate(a+missing)];
      }))}
    </section>
    ${mismatch('future',true)}
    <div class="columns">
      <section><h2>${t('The hardest comparison','ההשוואה המכריעה')}</h2>
        <p>${t(
          `Compare v7 with the simplest relevant method. Using nine months of reported data already gave ${frac(model(data.horizons[1],'nine').hits,data.horizons[1].graded)} correct directions for the current year. v7 added just one correct call. Forecasting only growth added 12, with a paired range that includes no improvement.`,
          `כדאי להשוות את v7 לשיטה הפשוטה שמתאימה לתקופה. דיווחי תשעת החודשים הראשונים לבדם כבר הניבו ${frac(model(data.horizons[1],'nine').hits,data.horizons[1].graded)} תחזיות נכונות בשנה הנוכחית. גרסה v7 הוסיפה תחזית נכונה אחת בלבד. חיזוי צמיחה בלבד הוסיף 12, אך הטווח המזווג כולל גם אפשרות שאין שיפור.`
        )}</p>
        ${go('compare',t('Compare all seven methods','השוואה בין שבע השיטות'),'current')}
      </section>
      <section><h2>${t('What would change the decision?','מה ישנה את ההחלטה?')}</h2>
        <p>${t(
          'Keep all 2,111 pending forecasts intact. A new method needs independent evidence across several years, with comparable coverage and explicit limits on missed declines and false alarms. This study adds zero validation observations.',
          'יש לשמור על כל 2,111 התחזיות שטרם נבדקו. נדרשות ראיות בלתי תלויות מכמה שנים, כיסוי דומה וגבולות מוגדרים להחמצת ירידות ולהתרעות שווא. המחקר הנוכחי לא מוסיף תצפיות לאימות.'
        )}</p>
        ${go('methods',t('Review risks and next steps','סיכונים והצעדים הבאים'))}
      </section>
    </div>`;
}
