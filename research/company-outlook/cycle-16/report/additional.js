function ownChanges(r) {
  const saved = r.ownQ3Misses - r.ownMisses, added = r.ownFalse - r.ownQ3False;
  const trade = saved > 0 && added > 0 ? t(
    `That adds ${num((added/saved).toFixed(2))} false alarms per extra decline caught. No costs were assigned.`,
    `לכל ירידה נוספת שזוהתה נוספו ${num((added/saved).toFixed(2))} התרעות שווא. לא נקבעה עלות לכל טעות.`
  ) : '';
  return `<p class="note">${t(
    `Against the company’s third quarter, the missed-decline rate changed by ${pp(r.ownMissesRange.delta)} points (95% range ${interval(r.ownMissesRange,true)}) and the false-alarm rate by ${pp(r.ownFalseRange.delta)} points (${interval(r.ownFalseRange,true)}). ${trade}`,
    `לעומת הרבעון השלישי של החברה, שיעור ההחמצות השתנה ב־${pp(r.ownMissesRange.delta)} נקודות אחוז (טווח 95% ${interval(r.ownMissesRange,true)}) ושיעור התרעות השווא ב־${pp(r.ownFalseRange.delta)} נקודות אחוז (${interval(r.ownFalseRange,true)}). ${trade}`
  )}</p>`;
}
function inventoryChallenge() {
  return `<h2>${t('Inventory tells two different stories','המלאי מצביע על שתי מגמות שונות')}</h2>
    <p>${t(
      'When September inventory rose relative to third-quarter sales, the warning missed 50 of 139 declines in the company’s own margin, versus 72 for repeating its third-quarter decline status. Across 324 comparable cases it raised 89 false alarms versus 88. Prior sales were checked against the earlier filing.',
      'התרעה על עלייה ביחס בין מלאי ספטמבר למכירות הרבעון השלישי החמיצה 50 מתוך 139 ירידות בשיעור הרווח התפעולי של החברה, לעומת 72 בחזרה על מצב הרבעון השלישי. ב־324 מקרים בני השוואה היו 89 התרעות שווא לעומת 88. נתוני המכירות הקודמות נבדקו מול הדוח הקודם.'
    )}</p>
    <p>${t(
      `The paired 95% range for the change in missed declines, ${num('[−33.33, +2.48]')} percentage points, includes zero. On a separate set of 255 peer comparisons the same warning cut correct calls from 140 to 120. Explore it only as a separate operating warning. Neither sample is independent validation.`,
      `הטווח המזווג של 95% לשינוי בשיעור ההחמצות, ${num('[−33.33, +2.48]')} נקודות אחוז, כולל אפס. בקבוצה נפרדת של 255 השוואות יחסיות אותה התרעה הורידה את מספר התחזיות הנכונות מ־140 ל־120. כדאי לבדוק אותה בנפרד כהתרעה תפעולית. אף מדגם אינו מספק אימות בלתי תלוי.`
    )}</p>
    ${group('inventory-sensitivity',t('Does the stock balance itself explain the warning?','האם יתרת המלאי עצמה מסבירה את ההתרעה?'),
      `<p>${t(
        'A ratio can rise simply because sales fall. In 37 of 178 warnings, stock was flat or lower. Of those 37, 21 were false alarms. Among 186 cases with steady or rising sales, misses still fell from 46 to 34 with 39 false alarms for both methods. In the 32 groups without issuer reuse, however, the warning saved only one miss. These are follow-up checks selected after the main results.',
        'יחס המלאי למכירות יכול לעלות רק מפני שהמכירות ירדו. ב־37 מתוך 178 התרעות המלאי לא גדל. מתוכן 21 היו התרעות שווא. ב־186 מקרים שבהם המכירות לא ירדו, מספר ההחמצות עדיין ירד מ־46 ל־34 עם 39 התרעות שווא בכל שיטה. אולם ב־32 קבוצות ללא חברה חוזרת נחסכה רק החמצה אחת. הבדיקות האלה נבחרו אחרי ניתוח התוצאות העיקריות.'
      )}</p>`)}`;
}
function extraStudies() {
  const keys = {repeat:t('Repeat prior direction','חזרה על הכיוון הקודם'), sustaining:t('Less sustaining spending','בניכוי השקעה לשימור'),all:t('Less all capital spending','בניכוי כל ההשקעה')};
  const rows = Object.entries(keys).map(([id,name])=>{
    const subset = data.capital.filter(c=>c.method===id);
    const total = k=>subset.reduce((n,r)=>n + Number(r[k]),0);
    return [name,frac(total('matched'),subset.length),total('missed'),total('false')];
  });
  const names = {reported:t('Reported sales growth','צמיחה מדווחת'),organic:t('Organic growth','צמיחה אורגנית'),price:t('Price contribution','תרומת המחיר'),volume:t('Volume contribution','תרומת הכמות'),guide:t('Organic guidance midpoint','אמצע תחזית הצמיחה האורגנית')};
  return `<section>
    <h2>${t('Checks against original statements','בדיקות מול הדוחות המקוריים')}</h2>
    <p>${t(
      'These additional questions came after the main results. The companies were selected for specific disclosures. Repeated years at the same company are not independent evidence.',
      'השאלות הנוספות עלו אחרי קבלת התוצאות העיקריות. החברות נבחרו בגלל גילויים מסוימים בדוחות. שנים חוזרות באותה חברה אינן ראיות בלתי תלויות.'
    )}</p>
    ${group('epd',t('Can sustaining investment reveal durable profit?','האם השקעה בשימור הפעילות מסייעת לחזות רווח מתמשך?'),
      `<p>${t(
        'For Enterprise Products Partners, use the first annual filings for 2018–2025. Compare operating cash less capital spending with current consolidated profit to predict the direction of next reported profit. By each filing date the target year had begun.',
        'בשותפות אנטרפרייז פרודקטס נבדקו הדוחות השנתיים המקוריים ל־2018 עד 2025. משווים את התזרים מפעילות שוטפת לאחר השקעות לרווח המאוחד הנוכחי, כדי לחזות את כיוון הרווח הבא. במועד פרסום כל דוח שנת היעד כבר החלה.'
      )}</p>
      ${table(t('Consolidated profit direction','כיוון הרווח המאוחד'),[t('Method','שיטה'),t('Correct','נכונות'),t('Misses out of two','החמצות מתוך שתיים'),t('False alarms','התרעות שווא')],rows)}
      <p>${t(
        'In 2023 the company reported $422m in cash spending to sustain operations. Its distributable cash calculation used $413m including accruals. Total capital spending was $3,266m. Deducting only sustaining cash missed both profit declines. Deducting all investment caught both but produced three false alarms. Neither amount measures cash available to minority owners.',
        'ב־2023 דווח על תשלום של 422 מיליון דולר לשימור הפעילות. בחישוב המזומן לחלוקה נכללו 413 מיליון דולר על בסיס הכולל צבירות. ההשקעה הכוללת הייתה 3,266 מיליון דולר. ניכוי תשלומי השימור בלבד החמיץ את שתי הירידות ברווח. ניכוי כל ההשקעות זיהה את שתיהן והפיק שלוש התרעות שווא. אף סכום אינו מודד את המזומן הזמין לבעלי זכויות המיעוט.'
      )}</p>${refs(...data.capital.filter(c=>c.method==='sustaining').map(c=>link(c.source,t('Annual report ','דוח שנתי ')+c.origin)),
        link(data.capital.at(-1).result,t('Annual report 2025','דוח שנתי 2025')))}`)}
    ${group('commercial', t('Pricing, volume and organic growth','תמחור, כמויות וצמיחה אורגנית'),
      `<p>${t(
        'For Procter & Gamble and Kimberly-Clark, test each negative disclosure separately against a drop of more than 0.5 points in next reported operating margin. There were 14 possible comparisons in 2019–2025. Keep comparable reporting periods and available inputs. “Repeat” carries forward the prior margin decline status.',
        'בפרוקטר אנד גמבל ובקימברלי קלארק נבדק בנפרד כל נתון שלילי מול ירידה של יותר מחצי נקודת אחוז בשיעור הרווח התפעולי בדוח הבא. בשנים 2019 עד 2025 היו 14 השוואות אפשריות. נכללו תקופות בנות השוואה עם נתונים זמינים. שיטת החזרה משתמשת במצב הירידה ברווחיות בדוח הקודם.'
      )}</p>
      ${table(t('Commercial indicators','מדדי מכירות'),
        [t('Warning','התרעה'),t('Cases','מקרים'),t('Misses','החמצות'),t('Repeat misses','החמצות בחזרה'),t('False alarms','התרעות שווא'),t('Repeat false alarms','התרעות שווא בחזרה')],
        data.commercial.map(r=>[names[r.id],r.n,frac(r.warningMiss,r.declines),frac(r.repeatMiss,r.declines),r.warningFalse,r.repeatFalse]))}
      <p>${t(
        'A negative price contribution caught just one decline, at P&G in 2019. Removing the $8,345m Shave Care impairment alone would erase that decline. Excluding three comparisons with changes in the reported basis leaves ten cases, with all three declines missed by price. Revenue guidance cannot settle an earnings forecast.',
        'תרומת מחיר שלילית זיהתה רק ירידה אחת, בפרוקטר אנד גמבל ב־2019. נטרול ירידת הערך של 8,345 מיליון דולר בתחום הגילוח לבדה היה מבטל את הירידה. אחרי הסרת שלוש השוואות שבהן השתנה בסיס הדיווח נותרו עשרה מקרים, ומדד המחיר החמיץ את כל שלוש הירידות. תחזית הכנסות אינה מספיקה כדי להכריע בתחזית רווח.'
      )}</p>${refs(
        link('https://www.sec.gov/Archives/edgar/data/80424/000008042418000050/fy1718q4amj8-kexhibit991.htm',t('P&G 2018','פרוקטר אנד גמבל 2018')),
        link('https://www.sec.gov/Archives/edgar/data/80424/000008042419000044/fy1819q4amj8-kexhibit991.htm',t('P&G 2019','פרוקטר אנד גמבל 2019'))
      )}`)}
  </section>`;
}
