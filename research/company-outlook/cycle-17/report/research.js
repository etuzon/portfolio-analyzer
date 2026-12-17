function peerHistory() {
  const controls = ['v6','v7','q3','nine','persistence'];
  const row = (h,key) => {
    const [n,d] = data.peer[h][key];
    return `${pct(rate(n,d))}<small>${frac(n,d)}</small>`;
  };
  return `<section><h2>${t('Cycle 16 used a different target','בסבב 16 נבדק יעד אחר')}</h2>
    <p>${t(
      'The original peer test had three outcomes. Both sales growth and net margin had to beat the peer medians by more than 1 and 0.5 percentage points respectively for a positive result. Falling short by more than both thresholds gave a negative result. Everything else was mixed.',
      'במבחן היחסי המקורי היו שלוש תוצאות אפשריות. תוצאה חיובית דרשה שצמיחת המכירות ושיעור הרווח הנקי יעלו על חציון קבוצת ההשוואה ביותר מנקודת אחוז וביותר מחצי נקודת אחוז, בהתאמה. פיגור מעבר לשני הספים נתן תוצאה שלילית. שאר הצירופים סווגו כמעורבים.'
    )}</p>
    ${table(t('Cycle 16 three-way peer accuracy','דיוק הסיווג היחסי לשלושה כיוונים בסבב 16'),[
      t('Target period','תקופת היעד'),'v6','v7',t('Third quarter','רבעון שלישי'),t('Nine months','תשעה חודשים'),t('Prior year','שנה קודמת')
    ],Object.entries(horizons()).map(([h,name])=>[name,...controls.map(k=>row(h,k))]))}
    <p>${t(
      'In 479 following years with both outcomes, 190 companies lost more than half a point of operating margin. In 109 of those cases the company did not also lag its peers on both measures. Even a perfect peer classifier would have missed those declines.',
      'ב־479 שנים מלאות עם שתי התוצאות נרשמו 190 מקרים של שחיקה של יותר מחצי נקודת אחוז בשיעור הרווח התפעולי. ב־109 מהם החברה לא פיגרה במקביל אחרי קבוצת ההשוואה בשני המדדים. גם סיווג יחסי מושלם היה מחמיץ את הירידות האלה.'
    )}</p>
    <p class="meta">${t(
      'These are historical three-way matches only. In Cycle 17 the same negative calls are tested separately as possible warnings of a decline in the company’s own operating margin. Do not compare percentages across the two questions.',
      'כאן מוצגות רק התאמות היסטוריות בסיווג לשלושה כיוונים. בסבב 17 התחזיות השליליות נבדקות בנפרד כהתרעה אפשרית מפני שחיקת הרווחיות התפעולית של החברה. אין להשוות את שיעורי ההצלחה בין שתי השאלות.'
    )}</p></section>`;
}
function priorDecisions() {
  const entries = [
    ['1–3',t('Annual v6 matched 41 of 92 main outcomes. Margin confirmation added eight hits in 337 attempts. Cash confirmation then matched 211 of 414 against 218 by repeating the prior year. Low coverage and modest improvements ruled out a switch.',
      'הגרסה השנתית v6 צדקה ב־41 מתוך 92 מקרים עיקריים. אישור לפי שיעור הרווח הוסיף שמונה הצלחות ב־337 מקרים. אישור לפי התזרים הניב 211 הצלחות מתוך 414, לעומת 218 בחזרה על השנה שעברה. הכיסוי הנמוך והשיפור המצומצם לא הצדיקו החלפה.')],
    ['4–6',t('Selecting peers by profitability trailed a sales match. A cash veto fixed 17 errors and caused 16. A margin veto trailed its reference by three of 38. Corrections can introduce new errors.',
      'בחירת חברות השוואה לפי רווחיות פיגרה אחרי בחירה לפי מכירות. פסילה לפי תזרים תיקנה 17 טעויות ויצרה 16. פסילה לפי שיעור הרווח פיגרה בשלוש הצלחות מתוך 38. תיקון עלול ליצור טעויות חדשות.')],
    ['7–9',t('The latest quarter beat nine months for the following quarters. The order reversed in the year underway. Annual v6 plus quarterly adjustments reached 346 of 744 against 458 for the third quarter alone. Filing order and overlapping groups matter.',
      'הרבעון האחרון גבר על תשעת החודשים בחיזוי הרבעונים הבאים. הסדר התהפך בשנה שכבר החלה. התאמות רבעוניות לגרסה השנתית v6 הניבו 346 הצלחות מתוך 744, מול 458 לרבעון השלישי לבדו. לסדר פרסום הדוחות ולחפיפה בין קבוצות יש חשיבות.')],
    ['10–11',t('Projecting acceleration lost 702 to 716 on 1,293 observations. Only 210 of 429 foreign annual calls could be scored mechanically, in at most 46 groups without issuer reuse. Fiscal periods and profit definitions limit comparison.',
      'חיזוי לפי האצה הניב 702 הצלחות מול 716 ב־1,293 מקרים. רק 210 מתוך 429 תחזיות שנתיות לחברות זרות היו ניתנות לבדיקה אוטומטית, ב־46 קבוצות לכל היותר ללא שימוש חוזר בחברות. תקופות הדיווח והגדרות הרווח מגבילות את ההשוואה.')],
    ['12–13',t('Reading originals corrected 13 inputs without changing a direction. Following-year operating margin directions matched 195 of 509 for quarterly persistence and 215 for annual persistence. Neither answers today’s binary question.',
      'קריאת המקורות תיקנה 13 נתוני קלט בלי לשנות כיוון תחזית. בכיוון שיעור הרווח התפעולי לשנה הבאה היו 195 הצלחות מתוך 509 בחזרה על שינוי רבעוני ו־215 בחזרה על שינוי שנתי. אלה מבחנים שונים מהשאלה הבינארית הנוכחית.')],
    ['14–15',t('Three-year median net margin matched 99 of 225 against 133 for the third quarter. Restoring recurring expenses moved 15 estimates and only two directions. None of 32 contract disclosures quantified goods tied to the next first quarter.',
      'חציון שיעור הרווח הנקי בשלוש שנים הניב 99 הצלחות מתוך 225 מול 133 ברבעון השלישי. החזרת הוצאות חוזרות שינתה 15 אומדנים ורק שני כיוונים. אף אחד מ־32 גילויי החוזים לא כימת מוצרים המיועדים לרבעון הראשון הבא.')],
    ['16',t('v7 trailed the third quarter across every fully future horizon. Inventory relative to sales saved 22 missed own-margin declines with one extra false alarm in 324 pairs. In the 32 non-overlapping cases only one miss was saved. Re-examining these cases is exploratory.',
      'גרסה v7 פיגרה אחרי הרבעון השלישי בכל תקופה שכולה בעתיד. המלאי ביחס למכירות צמצם את מספר ההחמצות ב־22 במחיר התרעת שווא נוספת ב־324 זוגות. ב־32 המקרים ללא חפיפה נחסכה החמצה אחת בלבד. בדיקה חוזרת של אותם מקרים היא מחקר ראשוני בלבד.')]
  ];
  return detail('history',t('Why earlier methods were set aside','מדוע שיטות קודמות נזנחו'),`<dl class="history">${entries.map(([year,text])=>`<div><dt>${num(year)}</dt><dd>${text}</dd></div>`).join('')}</dl>`);
}
function frequencyTable() {
  const row = (h,v)=>{
    const a=data.training.find(r=>r.horizon===h && r.q3own===v);
    return `${frac(a.declines,a.n)} · ${warning(a.decision)}`;
  };
  return `<section><h2>${t('What did the statistical model learn?','מה למד המודל הסטטיסטי?')}</h2>
  <p>${t(
    'Each cell shows declines out of usable outcomes at 2012–17 forecast dates, then the resulting decision. The rule takes the majority for each horizon and third-quarter warning state. A tie or an empty cell gives no call. All training outcomes closed by 30/06/2020.',
    'בכל תא מוצגים מספר הירידות מתוך התוצאות הזמינות לתחזיות מהשנים 2012–2017 וההחלטה שהתקבלה. הכלל בוחר ברוב בכל תקופת יעד ובכל מצב התרעה ברבעון השלישי. בשוויון או בתא ריק אין תחזית. בדיקת תוצאות האימון הסתיימה עד 30/06/2020.'
  )}</p>
  ${table(t('Training observations','תצפיות אימון'),[t('Target','יעד'),t('No Q3 warning','ללא התרעה ברבעון 3'),t('Q3 warning','התרעה ברבעון 3')],
    Object.entries(horizons()).map(([h,label])=>[label,row(h,0),row(h,1)]))}
  <p>${t(
    'The rule copies the third quarter in the first two rows and never warns in the two fully future years. A seemingly high hit rate can coexist with zero detection. Few independent years, overlapping companies and numerous possible predictors make a complex fitted model particularly vulnerable to overfitting.',
    'הכלל חוזר על הרבעון השלישי בשתי השורות הראשונות ואינו מתריע כלל בשתי השנים המלאות הבאות. שיעור הצלחה שנראה גבוה יכול להתקיים לצד אפס זיהויים. מספר קטן של שנים בלתי תלויות, חפיפה בין חברות וריבוי משתנים אפשריים מגבירים את הסיכון להתאמת יתר במודל מורכב.'
  )}</p></section>`;
}
function validation() {
  return `<h1>${t('How much can we trust these results?','עד כמה אפשר לסמוך על התוצאות?')}</h1>
    <p class="lead">${t(
      'The main historical groups were already accessible in Cycle 16. Reconstructing a forecast from original disclosures restricts the inputs. It cannot remove prior knowledge of outcomes from the choice of a research question.',
      'הקבוצות ההיסטוריות העיקריות כבר היו נגישות בסבב 16. שחזור על סמך דיווחי המקור מגביל את נתוני הקלט. הוא אינו מבטל את השפעת הידע המוקדם על בחירת שאלת המחקר.'
    )}</p>
    <div class="notice">${t(
      'No new prospective validation credit. The existing annual rule still requires at least 30 distinct qualifying prospective observations, at least 75% accuracy and a lower 95% Wilson bound of at least 75%. All study-specific safeguards remain in force.',
      'לא נוספו תצפיות לאימות תחזיות שנרשמו מראש. כלל האימות השנתי הקיים עדיין דורש לפחות 30 תצפיות כשירות ונפרדות שנרשמו מראש, דיוק של 75% לפחות וגבול תחתון של 75% לפחות ברווח סמך של 95% לפי וילסון. דרישות הבקרה של כל מחקר נשמרו.'
    )}</div>
    <div class="columns">
      <section><h2>${t('What was public?','מה היה זמין לציבור?')}</h2>
        <p>${t(
          'Use the first eligible original US quarterly or annual filing with comparable calendar periods and US dollar figures. The historical cutoff is 12 December. September reports must be public by that date and March and December reports by the relevant 30 June. Preserve comparative amounts as published in each filing.',
          'משתמשים בדוח הרבעוני או השנתי האמריקאי המקורי הראשון שעומד בתנאים, עם תקופות קלנדריות בנות השוואה ונתונים בדולרים. מועד התחזית הוא 12 בדצמבר. דוחות ספטמבר נדרשים עד אז ודוחות מרץ ודצמבר עד 30 ביוני הרלוונטי. נתוני ההשוואה נשמרים כפי שהוצגו בכל דוח.'
        )}</p>
        <p>${t(
          'No later roster is required. Exits remain in the attempt count. An unavailable outcome, an absent disclosure or conflicting figures can still leave the graded sample biased. A later restatement cannot fill a gap at the forecast date.',
          'אין דרישה להופיע ברשימה מאוחרת יותר. חברות שיצאו מהשוק נשארות בספירת הניסיונות. תוצאה חסרה, גילוי חסר או סתירה בנתונים עדיין עלולים להטות את המדגם שנבדק. אין להשלים נתון חסר באמצעות הצגה מחדש שהתפרסמה מאוחר יותר.'
        )}</p></section>
      <section><h2>${t('How fragile is the ranking?','עד כמה הדירוג יציב?')}</h2>
        <p>${t(
          'The 95% ranges use 5,000 repeated samples. Linked groups of companies and forecast years are drawn independently, then crossed. Shared companies include peers. Fewer than two groups or years leaves the range unavailable. Few years mean limited evidence across economic conditions.',
          'טווחי 95% מבוססים על 5,000 דגימות חוזרות. דוגמים בנפרד קבוצות של חברות קשורות ושנות תחזית ואז מצליבים ביניהן. הקשרים כוללים גם חברות השוואה. כשיש פחות משתי קבוצות או פחות משנתיים אין טווח. מספר השנים הקטן מגביל את הראיות לגבי מצבים כלכליים שונים.'
        )}</p>
        <p>${t(
          'Indicators share inputs. Exploring many of them raises the chance of finding a favorable result by accident. Historical coverage, policy rates and industry splits cannot establish a causal effect or an investment return.',
          'לסימני האזהרה יש נתוני קלט משותפים. ריבוי הבדיקות מגדיל את הסיכוי למצוא תוצאה חיובית במקרה. הכיסוי ההיסטורי וחלוקה לפי ריבית וענף אינם מבססים קשר סיבתי או תשואה להשקעה.'
        )}</p></section>
    </div>
    ${definitions()}${helsinkiPanel()}${frequencyTable()}${peerHistory()}${priorDecisions()}
    ${supplement('validation')}
    <section><h2>${t('Recommendations for Cycle 18','המלצות לסבב 18')}</h2>
      <ol>
        <li>${t('Keep annual v6, experimental v7 and all 2,111 pending forecasts untouched. Preserve the first qualifying FY2026 originals from 01/01/2027 and Q1 originals from 01/04/2027 in their existing windows. This report schedules no action.',
        'לשמור על הגרסה השנתית v6, הגרסה הניסיונית v7 ועל כל 2,111 התחזיות שממתינות לבדיקה. לשמר דוחות מקוריים ראשונים לשנת 2026 החל מ־01/01/2027 ולרבעון הראשון החל מ־01/04/2027 בחלונות הקיימים. הדוח אינו מתזמן פעולות.')}</li>
        <li>${t('For a separate warning test, define a useful improvement and acceptable extra reviews before seeing new outcomes. Verify title, shipment commitments, conversion dates, cancellations and credit terms from dated notes. Separate business quality and growth.',
        'לבדיקת התרעה נפרדת יש להגדיר שיפור בעל ערך ומספר מקובל של בדיקות נוספות לפני חשיפת תוצאות חדשות. לבדוק בעלות, התחייבויות אספקה, מועד המרה להכנסה, ביטולים ותנאי אשראי בביאורים מתוארכים. להשאיר את איכות העסק והצמיחה בנפרד.')}</li>
        <li>${t('Require approval before enrollment. Freeze the method and companies under independent custody across several future dates, retain exits and require independent replication before considering a change.',
        'לקבל אישור לפני רישום תחזיות. לקבע את השיטה ואת החברות במשמורת בלתי תלויה בכמה מועדים עתידיים, לתעד חברות שיצאו מהשוק ולדרוש שחזור בלתי תלוי לפני בחינת שינוי.')}</li>
      </ol></section>`;
}

function outlooks() {
  return `<h1>${t('Business quality and growth','איכות העסק וצמיחה')}</h1>
    <p class="lead">${t(
      'A business can remain profitable while its margin falls. Revenue can grow as cash generation weakens. Each question needs its own evidence, benchmark and time horizon.',
      'חברה יכולה להישאר רווחית גם כששיעור הרווח יורד. ההכנסות עשויות לגדול בזמן שהתזרים נשחק. לכל שאלה נדרשים ראיות, מדד ייחוס ותקופת יעד משלה.'
    )}</p>
    <div class="columns">
      <section><h2>${t('Can the business sustain earnings?','האם החברה יכולה לשמור על הרווחיות?')}</h2>
        <p>${t(
          'Test operating profit above zero in each of the two future years. Separately test positive operating cash flow after purchases of property, plant and equipment in both years. Positive cash after all capital spending is a narrow resilience measure. Owner earnings require a maintenance estimate.',
          'בודקים אם הרווח התפעולי חיובי בכל אחת משתי השנים הבאות. בנפרד בודקים אם בשתי השנים יישאר תזרים חיובי מפעילות שוטפת אחרי רכישות רכוש קבוע. זהו מדד מצומצם לחוסן. כדי לאמוד רווח לבעלים צריך לזהות את ההשקעה הדרושה לשימור הפעילות.'
        )}</p></section>
      <section><h2>${t('What drives the next change?','מה מניע את השינוי הבא?')}</h2>
        <p>${t(
          'Distinguish sales growth from margin changes and the directions of operating profit, net profit and diluted earnings per share. Separate organic changes from acquisitions, currency, price and volume. Do not add quarterly earnings per share or compute growth from a negative profit base.',
          'מפרידים בין צמיחת מכירות, שינוי בשיעורי הרווח וכיוון הרווח התפעולי, הרווח הנקי והרווח המדולל למניה. מבדילים בין צמיחה אורגנית לבין רכישות, מטבע, מחיר וכמות. אין לחבר רווחים רבעוניים למניה או לחשב צמיחה מבסיס רווח שלילי.'
        )}</p></section>
    </div>
    ${secondaryPanels()}${supplement('outlooks')}
    <section><h2>${t('Why keep the models separate?','מדוע להפריד בין המודלים?')}</h2>
    <p>${t(
      'Margin deterioration, sustained profit and sales growth can move in opposite directions. Combining the three would require a defined investment decision, direct evidence of incremental usefulness and a new independent test. No combined score was built.',
      'שחיקה בשיעור הרווח, רווח מתמשך וצמיחה במכירות עשויים לנוע בכיוונים מנוגדים. שילובם יחייב הגדרה של החלטת ההשקעה, ראיות לתועלת נוספת ומבחן עצמאי חדש. לא נבנה ציון משולב.'
    )}</p>${go('studies',t('Read the company studies','לניתוח החברות'))}</section>`;
}
function studies() {
  const items = data.cases.map((item,i)=>{
    const title = `<span><bdi>${s(item.name)}</bdi> · ${s(item.title)}</span>`;
    const note = (field,heading) => item[field]?`<h2>${heading}</h2><p>${narrative(item[field])}</p>`:'';
    const content = note('before',t('What was visible','מה היה ידוע'))+
      note('after',t('What happened later','מה התברר בהמשך'))+
      note('action',t('The decision at the time','ההחלטה בזמן אמת'))+
      (item.context?`<p class="notice">${narrative(item.context)}</p>`:'')+
      refs(item.sources.map(x=>link(x.url,x.label)));
    return detail('study-'+i,title,content,'study');
  });
  return `<h1>${t('What an investor could have known','מה אפשר היה לדעת בזמן אמת')}</h1>
    <p class="lead">${t(
      'These cases were chosen to examine mechanisms and mistakes. They cannot establish the frequency of a warning or the returns from trading on it. Open each case to compare earlier disclosures with later results.',
      'המקרים נבחרו כדי ללמוד כיצד נוצרים השינויים והיכן אפשר לטעות. אין להסיק מהם מהי שכיחות ההתרעה או התשואה ממסחר על פיה. אפשר לפתוח כל מקרה ולהשוות את הגילויים המוקדמים לתוצאות המאוחרות.'
    )}</p>
    ${items.join('')}
    ${israeliPanel()}
    ${supplement('studies')}`;
}
