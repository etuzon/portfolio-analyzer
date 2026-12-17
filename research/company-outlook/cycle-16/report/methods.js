function methods() {
  const history = [
    ['1–3', t('Annual v6 matched 41 of 92 outcomes in the first main study. Margin confirmation added eight hits in 337 cases. Cash confirmation later matched 211 of 414, behind simple repetition at 218.',
      'הגרסה השנתית v6 צדקה ב־41 מתוך 92 תוצאות במחקר העיקרי הראשון. דרישה לאישור לפי שיעור הרווח הוסיפה שמונה הצלחות ב־337 מקרים. דרישה לאישור תזרימי הניבה בהמשך 211 הצלחות מתוך 414, לעומת 218 בחזרה פשוטה על העבר.')],
    ['4–6', t('Peers chosen by profitability trailed selection by sales. A cash filter corrected 17 calls and lost 16. A margin trend rule trailed its comparison by three hits in 38 cases.',
      'בחירת חברות השוואה לפי רווחיות פיגרה אחרי בחירה לפי מכירות. סינון לפי תזרים תיקן 17 טעויות ויצר 16 חדשות. כלל מגמת הרווחיות פיגר בשלוש תחזיות נכונות ב־38 מקרים.')],
    ['7–9',t('The latest quarter beat nine months for the following first and second quarters. The ranking reversed in the year underway. Filing order, shared peers and changes of control limited interpretation.',
      'הרבעון האחרון הקדים את תשעת החודשים הראשונים בחיזוי שני הרבעונים הראשונים של השנה הבאה. הדירוג התהפך בשנה שכבר החלה. סדר פרסום הדוחות, חברות משותפות ושינויים בשליטה הגבילו את המסקנות.')],
    ['10–11',t('Accelerating growth produced 702 hits against 716 in 1,293 cases. Adding foreign filings yielded 210 annual grades in 429 calls, at most 46 groups without issuer reuse.',
      'האצה בצמיחה הניבה 702 הצלחות לעומת 716 ב־1,293 מקרים. דוחות מחו״ל הוסיפו 210 תוצאות שנתיות ב־429 תחזיות, לכל היותר 46 קבוצות ללא חברה חוזרת.')],
    ['12–13',t('Statement review changed 13 inputs without moving any direction. For the company’s own next full year, repeating the latest quarterly operating-margin change matched 195 of 509. Annual repetition matched 215.',
      'בדיקת הדוחות שינתה 13 נתוני קלט ללא שינוי בכיוון החזוי. בחיזוי שיעור הרווח התפעולי של החברה בשנה המלאה הבאה, חזרה על השינוי הרבעוני האחרון הניבה 195 הצלחות מתוך 509. חזרה על השינוי השנתי הניבה 215.')],
    ['14–15',t('A three-year margin median matched 99 of 225 against 133 for the latest quarter. Correcting recurring expenses moved 15 profit estimates but changed two directions. None of 32 reviewed contract notes tied a stock quantity to the following quarter.',
      'חציון שיעור הרווח בשלוש שנים הניב 99 הצלחות מתוך 225 לעומת 133 לרבעון האחרון. תיקון הוצאות חוזרות שינה 15 אומדני רווח ורק שני כיוונים. אף אחד מ־32 הביאורים שנבדקו לא קישר כמות מלאי לרבעון הראשון של השנה הבאה.')]
  ];
  return `<h1>${t('Methods, risks and next steps','שיטות, סיכונים והמשך המחקר')}</h1>
   <p class="lead">${t(
     'The study asks whether a company leads or lags its original peers in two financial measures. Share prices, investment returns and probabilities of profit are outside this test.',
     'השאלה היא אם חברה מובילה ביחס לקבוצת ההשוואה המקורית או מפגרת אחריה בשני מדדים כספיים. מחירי מניות, תשואות השקעה והסתברות לרווח נמצאים מחוץ לבדיקה.'
   )}</p>
   <div class="columns">
    <section><h2>${t('How a call is graded','איך בודקים תחזית')}</h2>
      <p>${t(
        'Subtract the original peer median from the company’s year-over-year sales growth and from its net profit margin. The two gaps are in percentage points.',
        'מחשבים את צמיחת המכירות לעומת התקופה המקבילה ואת שיעור הרווח הנקי. מכל מדד מחסרים את החציון שלו בקבוצת ההשוואה המקורית. שני ההפרשים נמדדים בנקודות אחוז.'
      )}</p>
      ${table(t('Classification','סיווג'),[t('Direction','כיוון'),t('Growth gap','פער צמיחה'),t('Margin gap','פער רווחיות')],[
        [direction('up'),num('&gt; +1'),num('&gt; +0.5')],
        [direction('down'),num('&lt; −1'),num('&lt; −0.5')],
        [direction('flat'),t('Every other combination','כל צירוף אחר'),t('Including ties','כולל שוויון')]
      ])}
      <p class="note">${t(
        'Both conditions must hold. Values within 10⁻¹⁰ points of a boundary count as equal. The exact direction must match. Missing evidence gets no grade.',
        'שני התנאים חייבים להתקיים יחד. מרחק של עד 10⁻¹⁰ נקודות אחוז מהסף נחשב לשוויון. הצלחה דורשת התאמה מלאה של הכיוון. בהיעדר נתונים אין ציון.'
      )}</p>
    </section>
    <section><h2>${t('What was knowable','מה היה ידוע בזמן אמת')}</h2>
      <p>${t(
        'The historical cutoff is 12 December each year. Use the first original US quarterly or annual filing in dollars under US accounting rules. December and March reports must arrive by 30 June and September reports by 12 December. Keep each filing’s own comparative columns.',
        'מועד התחזית ההיסטורי הוא 12 בדצמבר בכל שנה. משתמשים בדוח הרבעוני או השנתי המקורי הראשון בדולרים לפי התקינה האמריקאית. דוחות דצמבר ומרץ נדרשים עד 30 ביוני ודוחות ספטמבר עד 12 בדצמבר. שומרים על מספרי ההשוואה כפי שהופיעו באותו דוח.'
      )}</p>
      <p>${t(
        'Use every original peer even after exits. Missing or inconsistent inputs can leave an entire group ungraded. Tracking every attempt preserves the denominator, yet the surviving grades may still overrepresent easier cases.',
        'שומרים על כל חברות ההשוואה המקוריות גם לאחר יציאה מהשוק. נתונים חסרים או סותרים עלולים למנוע ציון לקבוצה שלמה. מעקב אחר כל ניסיון שומר על המכנה, אך ייתכן שהמקרים שקיבלו ציון קלים יותר לחיזוי.'
      )}</p>
    </section>
   </div>
   <section><h2>${t('How strong is the evidence?','מה עוצמת הראיות?')}</h2>
     <p>${uncertainty()} ${t(
       'Each paired range uses 5,000 draws. The same company can affect several groups as either a target or a peer. The same annual shock can affect many companies. Treat a range crossing zero as consistent with a reversed ranking.',
       'כל טווח מזווג מבוסס על 5,000 דגימות. אותה חברה יכולה להשפיע על כמה קבוצות כחברת יעד או כחברת השוואה. אותו זעזוע שנתי עלול להשפיע על חברות רבות. טווח שחוצה אפס מתיישב גם עם דירוג הפוך.'
     )}</p>
     <p>${t(
       'Historical outcomes were accessible before design. Reconstructing the information available at the time limits look-ahead in inputs, but cannot remove hindsight from method selection. Multiple tests and repeated samples increase the risk of overfitting.',
       'התוצאות ההיסטוריות היו נגישות לפני תכנון המחקר. שחזור המידע שהיה זמין אז מצמצם שימוש במידע עתידי בחישובים, אך אינו מבטל את השפעת הידע בדיעבד על בחירת השיטה. ריבוי בדיקות ושימוש חוזר באותם מדגמים מגדילים את הסיכון להתאמת יתר.'
     )}</p>
     <div class="callout">${t(
       'The annual validation rule still requires at least 30 eligible prospective observations, at least 75% correct and a lower 95% Wilson bound of at least 75%. All prior safeguards remain in force. None of the historical rows qualify.',
       'כלל האימות השנתי עדיין דורש לפחות 30 תצפיות כשירות שנרשמו מראש, לפחות 75% תחזיות נכונות וגבול תחתון של 75% לפחות ברווח סמך של 95% לפי וילסון. כל דרישות הבקרה הקודמות נשארו בתוקף. אף תוצאה היסטורית כאן אינה כשירה לאימות.'
     )}</div>
   </section>
   <section><h2>${t('What earlier cycles ruled out','מה למדנו מהסבבים הקודמים')}</h2>
     <p class="note">${t('These examples use different samples and targets. They cannot be pooled.','הדוגמאות מבוססות על מדגמים שונים ועל יעדים שונים. אין לאחד את התוצאות.')}</p>
     <dl class="history">${history.map(([id,s])=>`<div><dt>${num(id)}</dt><dd>${s}</dd></div>`).join('')}</dl>
   </section>
   <section><h2>${t('Next research cycle','סבב המחקר הבא')}</h2>
     <ol>
       <li>${t(
         'Preserve all 2,111 pending forecasts, original groups and dates. Retain qualifying first FY2026 originals from 01/01/2027 and first-quarter originals from 01/04/2027, under their existing windows. This report schedules nothing.',
         'לשמור את כל 2,111 התחזיות שממתינות לבדיקה, את הקבוצות המקוריות ואת המועדים. לשמר דוחות מקוריים ראשונים לשנת 2026 החל מ־01/01/2027 ולרבעון הראשון החל מ־01/04/2027 לפי חלונות הבדיקה הקיימים. הדוח אינו מתזמן פעולות.'
       )}</li>
       <li>${t(
         'Define a minimum useful improvement and maximum acceptable increases in missed declines, false alarms and severe errors before collecting a separate sample. Freeze rules, inputs, peers and dates under independent custody.',
         'לפני איסוף מדגם נפרד יש להגדיר שיפור מזערי בעל משמעות ועלייה מרבית מותרת בהחמצות, בהתרעות שווא ובטעויות חמורות. לקבע את הכללים, הנתונים, החברות והמועדים ולמסור את התיעוד למשמורת בלתי תלויה.'
       )}</li>
       <li>${t(
         'Require enough independent companies over several forecast years, keep exits visible and replicate on a second independent sample. Investigate company-specific warning signs in original disclosures before considering any combination.',
         'לדרוש מספיק חברות בלתי תלויות בכמה שנות תחזית, לתעד יציאות ולחזור על הבדיקה במדגם בלתי תלוי נוסף. יש לבחון התרעות ייחודיות לחברה בדוחות המקוריים לפני בחינת שילוב של כמה גורמים.'
       )}</li>
     </ol>
   </section>`;
}
