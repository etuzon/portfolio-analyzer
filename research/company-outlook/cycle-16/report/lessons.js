function examples() {
  const cases = [
    [2023,'q1','0000884144', t('Asure · A tax program paused','אשור · עצירה בתוכנית הטבות מס'),
      t('On 13/11/2023 the company said one-time work on employee retention tax credits drove a $3.557m increase in services, hardware and other revenue. The tax authority had paused processing new claims. Separate these services from the recurring business.',
        'ב־13/11/2023 דיווחה החברה שעבודה חד־פעמית על זיכויי מס לשימור עובדים הובילה לעלייה של 3.557 מיליון דולר בהכנסות משירותים, חומרה ואחרים. רשות המסים כבר עצרה את הטיפול בבקשות חדשות. היה מקום להפריד שירותים אלה מההכנסה החוזרת.'),
      t('In the first quarter of 2024 the line fell $3.729m, mainly due to the credits. Recurring sales rose $2.317m. Annual v6 caught the relative decline. Extrapolating growth in v7 produced the opposite call.',
        'ברבעון הראשון של 2024 ירדו ההכנסות בסעיף הזה ב־3.729 מיליון דולר, בעיקר בגלל זיכויי המס. ההכנסות החוזרות עלו ב־2.317 מיליון דולר. הגרסה השנתית v6 זיהתה את הירידה היחסית. המשך מגמת הצמיחה בגרסה v7 הוביל לתחזית הפוכה.')],
    [2023,'q1','0001262823',t('Westlake · Correct direction, excessive margin gap','וסטלייק · כיוון נכון ופער רווחיות מוגזם'),
      t('Third-quarter prices fell 20% year over year and volume fell 1%. Check which part of the revenue pressure reflects price. Applying the change in profitability to the comparable first quarter gave a negative peer call.',
        'ברבעון השלישי ירדו המחירים ב־20% והכמות ב־1% לעומת השנה הקודמת. היה חשוב לבדוק איזה חלק מהלחץ על ההכנסות נבע מהמחיר. החלת השינוי ברווחיות על הרבעון הראשון המקביל הניבה תחזית שלילית מול הקבוצה.'),
      t('In the following first quarter prices fell 19%, partly offset by 8% higher volume. The relative decline eluded both v6 and the latest quarter. The margin gap was −2.19 points versus −10.72 projected by v7.',
        'ברבעון הראשון הבא ירדו המחירים ב־19% ועלייה של 8% בכמות קיזזה חלק מהפגיעה. גם v6 וגם הרבעון האחרון החמיצו את הירידה היחסית. פער הרווחיות בפועל היה מינוס 2.19 נקודות אחוז לעומת מינוס 10.72 בתחזית v7.')],
    [2021,'future','0001370637',t('Etsy · Acquisitions obscured a slowdown','אטסי · רכישות הסתירו האטה'),
      t('Third-quarter merchandise sales to new buyers fell 8% as physical stores reopened. Including Depop and Elo7 on a comparable basis, pro forma revenue grew from $474.910m to $534.395m, slower than reported growth. The recent growth rate was a risky starting point.',
        'מכירות הסחורות לקונים חדשים ברבעון השלישי ירדו ב־8% עם פתיחת החנויות מחדש. בהשוואה הכוללת את דפופ ואת אלואי בשתי התקופות, ההכנסות פרופורמה עלו מ־474.910 ל־534.395 מיליון דולר. הצמיחה הייתה איטית מהצמיחה המדווחת. הסתמכות על הקצב האחרון הייתה מסוכנת.'),
      t('Even adding back the full $1,045.022m goodwill charge in 2022 at fixed taxes gives a 13.67% margin, below the peer median of 16.93%. That sensitivity leaves the negative outcome unchanged.',
        'גם בהחזרת מלוא ההפחתה של 1,045.022 מיליון דולר במוניטין בשנת 2022 ובהנחת מס ללא שינוי מתקבל שיעור רווח של 13.67%, מתחת לחציון של 16.93% בקבוצה. התוצאה נותרת שלילית בבדיקת הרגישות.')],
    [2022,'future','0001274494',t('First Solar · A known policy change','פירסט סולאר · שינוי מדיניות שהיה ידוע'),
      t('By the third-quarter report, management already expected to qualify for the US manufacturing credit under section 45X. A scenario tied to eligible output could have challenged the negative call. The final amount was still unknown.',
        'בדוח הרבעון השלישי ההנהלה כבר צפתה זכאות לזיכוי מס אמריקאי על ייצור לפי סעיף 45X. תרחיש המבוסס על תפוקה מזכה היה מאפשר לערער על התחזית השלילית. הסכום הסופי עדיין לא היה ידוע.'),
      t('The credit cut 2023 cost of sales by $659.7m. Removing that amount while holding taxes and the rest fixed would turn the positive result neutral. This isolates the accounting scale, without reconstructing what the business would have done.',
        'הזיכוי הפחית את עלות המכירות ב־659.7 מיליון דולר ב־2023. נטרול הסכום בהנחת מס ושאר נתונים קבועים היה הופך את התוצאה מחיובית לניטרלית. כך אפשר לבודד את גודל ההשפעה החשבונאית. תגובת העסק בהיעדר התמריץ אינה ידועה.')],
    [2022,'long','0000946563',t('Retractable Technologies · Excess inventory','רטרקטבל טכנולוגיות · עודף מלאי'),
      t('The third-quarter filing reported no recent US government orders and excess stock while capacity expanded. Compare end-customer purchases with shipments to distributors before assuming that past sales can repeat.',
        'בדוח הרבעון השלישי דווח על היעדר הזמנות חדשות לאחרונה מהממשל האמריקאי ועל עודפי מלאי לצד הרחבת כושר הייצור. לפני הנחה שהמכירות יחזרו על עצמן כדאי להשוות את קניות הצרכנים הסופיים למשלוחים למפיצים.'),
      t('Sales fell to $33.050m in 2024 from $43.597m a year earlier. Customer inventories mattered. Both annual v6 and the longer-term v7 projection pointed in the opposite direction.',
        'המכירות ירדו ב־2024 ל־33.050 מיליון דולר לעומת 43.597 מיליון דולר בשנה הקודמת. המלאי אצל הלקוחות השפיע על התוצאות. גם הגרסה השנתית v6 וגם התחזית לטווח ארוך של v7 הצביעו על כיוון הפוך.')]
  ];
  return `<section id="lessons"><h2>${t('Five cases across periods','חמישה מקרים מתקופות שונות')}</h2>
    <p class="note">${t(
      'These selected cases span all search filters. Later facts explain errors. They were unavailable at the forecast date.',
      'המקרים שנבחרו מוצגים ללא תלות בסינון. מידע שהתפרסם אחר כך עוזר להסביר טעויות. הוא לא היה זמין בזמן התחזית.'
    )}</p>
    ${cases.map(([year,h,cik,title,before,after])=>{
      const c = data.cases.find(x=>x.year===year && x.h===h && x.cik===cik);
      return group('ex-'+cik,title,`<p><b>${t('Known by','מידע עד')} ${num(`12/12/${year}`)}</b> · ${before}</p>
        <p><b>${period(h,year)}</b> · ${after}</p>
        <p>${t('v7 forecast','תחזית v7')} ${direction(c.v7)} · ${t('Actual','תוצאה')} ${direction(c.actual)}</p>
        ${refs(link(c.source,t('Earlier filing','דוח קודם')),link(c.outcome,t('Outcome filing','דוח התוצאה')))}`);
    }).join('')}
  </section>`;
}
function mismatch(id,prefix=false) {
  const a = data.replay[id];
  return `<div class="callout"><h2>${prefix ? t('Next full year · ','השנה המלאה הבאה · ') : ''}${t('Relative weakness can miss a real decline','חולשה יחסית עלולה להחמיץ ירידה בפועל')}</h2>
    <p>${t(
      `In ${a.own_margin_down} of ${a.both_available} cases with both outcomes, the company’s operating margin fell more than 0.5 points year over year. Even perfect prediction of the peer category would miss ${frac(a.only_own_down,a.own_margin_down)} of those declines (${pct(a.only_own_down,a.own_margin_down)}). In the other direction, ${frac(a.only_peer_down,a.peer_down)} relative declines lacked that margin drop.`,
      `ב־${a.both_available} מקרים היו נתונים לשתי הבדיקות. ב־${a.own_margin_down} מהם ירד שיעור הרווח התפעולי ביותר מחצי נקודת אחוז לעומת התקופה המקבילה. גם חיזוי מדויק לחלוטין של הכיוון היחסי היה מחמיץ ${frac(a.only_own_down,a.own_margin_down)} מהירידות האלה (${pct(a.only_own_down,a.own_margin_down)}). מנגד, ב־${frac(a.only_peer_down,a.peer_down)} מהירידות היחסיות לא נרשמה ירידה כזאת ברווחיות.`
    )}</p>
    <p>${t('Track the company’s own margin and the peer result separately.','כדאי לעקוב בנפרד אחרי שיעור הרווח של החברה ואחרי התוצאה ביחס לקבוצה.')}</p>
  </div>`;
}
function legTests(h) {
  const legs = data.legs.filter(r=>r.h===h.id);
  const base = model(h,legs[0].base), a=model(h,'v7');
  const label = {gOnly:t('Sales growth only','צמיחת מכירות בלבד'),mOnly:t('Net margin only','שיעור רווח נקי בלבד')};
  const q=data.q4;
  const q4 = ['current','q1'].includes(h.id) ? group('implied', t('What about the quarter already underway?','ומה לגבי הרבעון שכבר החל?'), `<p>${t(
    `The fourth quarter is the next report in December, but it is already in progress. Only ${frac(q.v7.attempts,h.attempted)} attempts supported a projection and ${q.v7.n} had comparable outcomes inferred by subtraction. v7 matched ${q.v7.hits} and missed ${frac(q.v7.misses,q.v7.declines)} declines. The third-quarter benchmark matched ${q.q3.hits} and missed ${frac(q.q3.misses,q.q3.declines)}. Keep these overlapping results separate.`,
    `בדצמבר הדוח הבא מתייחס לרבעון הרביעי שכבר החל. רק ב־${frac(q.v7.attempts,h.attempted)} מקרים התאפשרה תחזית, וב־${q.v7.n} מהם הושגה תוצאה בת השוואה באמצעות חיסור. לגרסה v7 היו ${q.v7.hits} הצלחות והיא החמיצה ${frac(q.v7.misses,q.v7.declines)} ירידות. לרבעון השלישי היו ${q.q3.hits} הצלחות והוא החמיץ ${frac(q.q3.misses,q.q3.declines)} ירידות. יש לשמור את התוצאות החופפות בנפרד.`
  )}</p>`) : '';
  return `<section><h2>${t('Changing one assumption at a time','שינוי הנחה אחת בכל פעם')}</h2>
    <p>${t(
      `Start with ${methodNames()[base.id].toLowerCase()}. Replace just one gap with the v7 estimate. Keep the other gap unchanged. Compare each version on the same ${base.n} outcomes.`,
      `מתחילים בשיטת ההשוואה של ${methodNames()[base.id]}. מחליפים פער אחד בלבד באומדן של v7 ומשאירים את השני כפי שהיה. משווים כל גרסה על אותן ${base.n} תוצאות.`
    )}</p>
    ${table(t('One assumption at a time','שינוי הנחה אחת בכל פעם'),[
      t('Change','שינוי'),t('Correct','נכונות'),t('Accuracy Δ (pp)','שינוי בדיוק (נ״א)'),t('95% range (pp)','טווח 95% (נ״א)'),t('Misses','החמצות'),t('False alarms','התרעות שווא'),t('Severe','חמורות')
    ],[
      [methodNames()[base.id],count(base.hits),pp(0),'—',base.misses,base.false,base.severe],
      ...legs.map(r=>[label[r.id],r.hits,pp(r.delta),interval(r,true),r.misses,r.false,r.severe]),
      [methodNames().v7,a.hits,pp(h.vs.find(r=>r.id===base.id).delta),interval(h.vs.find(r=>r.id===base.id),true),a.misses,a.false,a.severe]
    ])}
    <p class="note">${t('Differences and 95% ranges are in percentage points.','הפרשים וטווחי 95% מוצגים בנקודות אחוז.')}</p>
    ${h.id==='current' ? `<p>${t(
      'Projecting only sales growth added 12 correct directions and caught five more declines. The paired range crosses zero. This exploratory result does not establish an advantage for a wholly future period.',
      'חיזוי צמיחת המכירות בלבד הוסיף 12 תחזיות נכונות וזיהה עוד חמש ירידות. הטווח המזווג חוצה אפס. ממצא ראשוני זה אינו מבסס יתרון בחיזוי תקופה שכולה בעתיד.'
    )}</p>` : ''}
    ${q4}
  </section>`;
}
