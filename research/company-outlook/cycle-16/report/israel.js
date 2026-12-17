const cited = (key,label,page) => link(data.links[key] + (page ? '#page='+page : ''),label);
function investors() {
  return `<div class="columns">
    <section><h2>${t('Warren Buffett','וורן באפט')}</h2>
      <p>${t(
        'Start with reported earnings. Add back applicable noncash charges and deduct the investment and working capital needed to maintain competitiveness and sales volume. Estimate a range when sustaining investment is unclear.',
        'מתחילים ברווח המדווח, מוסיפים בחזרה הוצאות מתאימות שאינן כרוכות בתשלום מזומן ומפחיתים השקעה והון חוזר שנדרשים לשמירה על כושר התחרות והיקף המכירות. כשההשקעה הנדרשת אינה ברורה, כדאי להציג טווח.'
      )}</p>
      <p>${t(
        'Israeli toolmaker ISCAR helped customers get more out of their machines. In textiles, rivals adopted the same equipment and competed away the savings. Ask whether repeat purchases and retained cash confirm a durable advantage.',
        'כלי החיתוך של ישקר הישראלית שיפרו את תפוקת המכונות של הלקוחות. בענף הטקסטיל, מתחרים אימצו ציוד דומה והתחרות העבירה את החיסכון ללקוחות. כדי לבדוק אם היתרון נשמר יש לבחון רכישות חוזרות ומזומן שנשאר בעסק.'
      )}</p>
      ${refs(cited('b86',t('Owner earnings, 1986','רווח לבעלים, 1986')),
        link('https://www.berkshirehathaway.com/letters/2006ltr.pdf#page=4',t('ISCAR, 2006','ישקר, 2006')),
        link('https://www.berkshirehathaway.com/letters/1985.html',t('Textiles, 1985','טקסטיל, 1985')))}
    </section>
    <section><h2>${t('Ishay Davidi','ישי דוידי')}</h2>
      <p>${t(
        'Control can change management, strategy, investment and oversight. Before assuming improvement, name the operational constraint, the person able to fix it, the financing and a measurable milestone. Separate acquisitions from growth in the existing business.',
        'שליטה מאפשרת לשנות את ההנהלה, האסטרטגיה, ההשקעות והבקרה. לפני שמניחים שיהיה שיפור יש לזהות את המגבלה התפעולית, מי יכול לפתור אותה, מה מקור המימון ואיך תימדד ההתקדמות. יש להפריד בין רכישות לצמיחה של הפעילות הקיימת.'
      )}</p>
      <p>${t(
        'A minority shareholder cannot order a turnaround. Check what remains per share after debt service, new shares and the cost of the changes. These tests are our interpretation of the investment principles.',
        'בעל מניות מיעוט אינו יכול לכפות מהלך הבראה. כדאי לבדוק כמה נשאר למניה אחרי שירות החוב, הנפקות ועלות השינויים. מבחנים אלה הם הפרשנות שלנו לעקרונות ההשקעה.'
      )}</p>
      ${refs(link('https://www.ynet.co.il/articles/0,7340,L-4935203,00.html',t('On control, 2017','על רכישת שליטה, 2017')),
        cited('d19',t('Interview, 2018','ריאיון, 2018')),cited('fim',t('FIMI profile','פרופיל בפימי')))}
    </section>
  </div>`;
}
function guideCases() {
  const reasons = {
    'no guidance': t('No range','אין טווח'),
    'recast comparison at origin': t('Changed basis at forecast','שינוי בדיווח בעת התחזית'),
    'recast comparison at outcome': t('Changed basis at outcome','שינוי בדיווח בעת התוצאה'),
    'USG excluded':t('Acquisition excluded','רכישה מחוץ לתחזית')
  };
  const rows = data.guidance.map(c => {
    const ok = c.compound_ok === '1' && c.midpoint_ok === '1';
    const hit = Math.sign(+c.midpoint - c.base) === Math.sign(+c.actual - c.base);
    const verdict = ok ? (hit ? t('Correct','נכון') : t('Missed decline','החמצת ירידה')) : reasons[c.reason];
    const firm = c.company==='g' ? t('Gilat','גילת') : t('Ormat','אורמת');
    const dollars = x => x ? num((+x).toFixed(3)) : '—';
    return [firm+' '+c.year,cited(c.origin,num(c.cut)),dollars(c.base),dollars(c.midpoint),dollars(c.actual),verdict,cited(c.actual_source,num(c.actual_release))];
  });
  return group('guideCases',t('Inspect all 16 attempts and original releases','כל 16 הניסיונות והדיווחים המקוריים'),`<p>${t(
    'Amounts in millions of US dollars. Follow each date to the original publication. The direction compares with prior sales. A row with a scope change or missing range is outside the 11 matched comparisons.',
    'הסכומים במיליוני דולרים אמריקאיים. התאריכים מקשרים לפרסומים המקוריים. הכיוון נמדד מול המכירות הקודמות. שינוי בבסיס ההשוואה או היעדר טווח מוציאים את הרשומה מ־11 המקרים שנבדקו יחד.'
  )}</p>
    ${table(t('Initial revenue guidance','תחזית הכנסות ראשונית'),[
      t('Target','יעד'),t('Forecast date','מועד התחזית'),t('Prior sales','מכירות קודמות'),t('Midpoint','אמצע הטווח'),t('Actual','בפועל'),t('Direction test','בדיקת כיוון'),t('Results date','מועד התוצאה')
    ],rows)}`);
}
function guidance() {
  const modelNames = {level:t('Repeat sales','חזרה על המכירות'), compound:t('Repeat growth','חזרה על צמיחה'), midpoint:t('Range midpoint','אמצע הטווח')};
  const rows = data.israel.filter(r=>r.panel==='guidance' && r.company==='all').map(r=>[
    modelNames[r.model],frac(+r.direction_hits,+r.n),frac(+r.misses,+r.declines),num(+r.false),num((+r.average_error_pct_base).toFixed(2)+'%')
  ]);
  return `<section><h2>${t('Did management guidance help?','האם תחזיות ההנהלה עזרו?')}</h2>
    <p>${t(
      'At each annual release from 2017 through 2024, use the first revenue range for the year already underway. Compare the midpoint with repeating last year’s sales or growth. Only 11 of 16 attempts have all three forecasts on a comparable basis.',
      'בכל פרסום שנתי מ־2017 עד 2024 משתמשים בטווח ההכנסות הראשון לשנה שכבר התחילה. משווים את אמצע הטווח לחזרה על המכירות או על הצמיחה של השנה הקודמת. רק ב־11 מתוך 16 ניסיונות אפשר להשוות את שלוש התחזיות באותו בסיס דיווח.'
    )}</p>
    ${table(t('Matched annual company revenue','הכנסות שנתיות על בסיס אחיד'),[
      t('Method','שיטה'),t('Correct direction','כיוון נכון'),t('Misses / declines','החמצות / ירידות'),
      t('False alarms','התרעות שווא'),t('Mean absolute error / prior sales','טעות מוחלטת ממוצעת ביחס למכירות הקודמות')
    ],rows)}
    <p>${t(
      'The midpoint matched the direction at Ormat Technologies in 7 of 7 years and at Gilat in 2 of 4. Actual sales landed inside the initial range in 7 of 11 cases. Both missed declines came at Gilat. The two surviving businesses were selected deliberately. They cannot represent the Israeli market.',
      'אמצע הטווח חזה נכון את כיוון המכירות באורמת טכנולוגיות ב־7 מתוך 7 שנים ובגילת ב־2 מתוך 4. ב־7 מתוך 11 מקרים היו המכירות בטווח הראשוני. שתי ההחמצות של ירידה היו בגילת. שתי החברות שרדו לאורך התקופה ונבחרו במכוון. אי אפשר להסיק מהן על כלל השוק הישראלי.'
    )}</p>
    <p>${t(
      'On 10 comparable cases, adjust each midpoint by the last forecast error (actual less forecast) as a fraction of its prior sales, scaled to the new sales base. Mean absolute error rose from 3.16% to 3.70%. One more decline was caught at the cost of one false alarm.',
      'ב־10 מקרים דומים תיקנו את אמצע הטווח לפי הטעות הקודמת. חילקנו את הפער בין המכירות בפועל לתחזית במכירות שלפניהן והכפלנו בבסיס המכירות החדש. הטעות המוחלטת הממוצעת עלתה מ־3.16% ל־3.70%. זוהתה ירידה נוספת במחיר של התרעת שווא אחת.'
    )}</p>
    ${guideCases()}
  </section>`;
}
function israel() {
  return `<h1>${t('Israeli companies under scrutiny','חברות ישראליות במבחן')}</h1>
    <p class="lead">${t(
      'The following examples test revenue, earnings quality and the scope for operational change. They use separate questions and dates and add no validation credit to v7.',
      'הדוגמאות בוחנות הכנסות, איכות רווח ואפשרות לשינוי תפעולי. שאלות המחקר והמועדים שונים מאלה של v7. הדוגמאות אינן מוסיפות תוצאות לאימות הגרסה.'
    )}</p>
    ${investors()}${guidance()}
    <section><h2>${t('How the interpretation can go wrong','מה עלול להטעות בניתוח')}</h2>
    ${group('tadir',t('Tadir-Gan · Control and the cost of a turnaround','תדיר־גן · שליטה ומחיר ההבראה'),
       `<p>${t(
         'By 30/08/2018, Tadir-Gan had reported fewer orders and a funding gap at ADB, responsible for 69% of group sales. A prior rights issue backed by controlling FIMI funds had not resolved the problem. The operating constraint was visible.',
         'עד 30/08/2018 דיווחה תדיר־גן על ירידה בהזמנות ועל מחסור במימון בחברת ADB, שהייתה אחראית ל־69% ממכירות הקבוצה. הנפקת זכויות קודמת בתמיכת קרנות פימי בעלות השליטה לא פתרה את הבעיה. המגבלה התפעולית כבר הייתה גלויה.'
       )}</p><p>${t(
         'The 2019 report showed a narrowing of the net loss from $18.001m to $3.245m. The loss from continuing operations actually grew from $3.018m to $3.245m. A discontinued loss of $14.983m had disappeared. Track the business that remains.',
         'בדוח 2019 הצטמצם ההפסד הנקי מ־18.001 ל־3.245 מיליון דולר. ההפסד מפעילות נמשכת דווקא גדל מ־3.018 ל־3.245 מיליון דולר. הפסד של 14.983 מיליון דולר מפעילות שהופסקה נעלם. יש לעקוב אחר הפעילות שנותרה.'
       )}</p>${refs(cited('t18',t('First half of 2018','מחצית ראשונה 2018'),3),cited('t19',t('Annual report 2019','דוח שנתי 2019'),61))}`,true)}
    ${group('strauss',t('Strauss · Prices, volume and changing segments','שטראוס · מחירים, כמויות ושינוי מגזרים'),
       `<p>${t(
         'On 26/02/2024 the Bank of Israel reported that seasonally adjusted GDP fell 5.2% in the previous quarter versus Q3 amid the war. Card purchases were recovering unevenly. Assess the firm’s own staffing, distribution, currency and customer exposure before projecting demand.',
         'ב־26/02/2024 דיווח בנק ישראל כי על רקע המלחמה התוצר מנוכה העונתיות ירד ב־5.2% ברבעון הקודם לעומת הרבעון השלישי. ההתאוששות ברכישות בכרטיסי אשראי לא הייתה אחידה. לפני חיזוי ביקוש יש לבחון את כוח האדם, ההפצה, המטבע והלקוחות של החברה עצמה.'
       )}</p><p>${t(
         'In management’s figures, 2023 Israel sales of ₪4,074m and Israel Coffee of ₪793m belong together for the 2024 comparison. The combined sales of ₪5,170m grew 6.2%. Omitting coffee from the base would suggest 26.9%. Coffee sales grew 4.7% on pricing while operating profit fell from ₪107m to ₪95m.',
         'בנתוני ההנהלה יש לחבר לצורך ההשוואה ל־2024 את המכירות בישראל ב־2023 בסך 4,074 מיליון ש״ח ומכירות קפה ישראל בסך 793 מיליון ש״ח. המכירות המאוחדות בסך 5,170 מיליון ש״ח עלו ב־6.2%. השמטת הקפה מבסיס ההשוואה הייתה מציגה עלייה של 26.9%. מכירות הקפה צמחו ב־4.7% בעקבות התמחור, בעוד הרווח התפעולי ירד מ־107 ל־95 מיליון ש״ח.'
       )}</p>${refs(cited('boi',t('Bank of Israel','בנק ישראל')),cited('s23o',t('2023 original','דוח מקורי 2023'),256),cited('s23o',t('2023 coffee','קפה 2023'),260),cited('s24',t('2024 segments','מגזרי 2024'),270))}`)}
    ${group('gilat',t('Gilat · Nonrecurring income and acquired sales','גילת · הכנסה חד־פעמית ומכירות מפעילות שנרכשה'),
       `<p>${t(
         'On 16/02/2021, operating profit of $37.611m for 2020 included a $53.633m net merger and litigation benefit. Removing that item alone implies a $16.022m loss. On 15/02/2022, the first 2021 result showed a $2.534m operating profit. The adjustment anticipated a decline while giving the wrong sign of profit.',
         'ב־16/02/2021 דווח על רווח תפעולי של 37.611 מיליון דולר ב־2020, כולל הטבה נטו של 53.633 מיליון דולר ממיזוג ומהליך משפטי. נטרול הסעיף לבדו מצביע על הפסד של 16.022 מיליון דולר. בדיווח הראשון לשנת 2021 מ־15/02/2022 נרשם רווח תפעולי של 2.534 מיליון דולר. הנטרול הצביע על ירידה אך חזה הפסד במקום רווח.'
       )}</p><p>${t(
         'On 26/02/2024 the company discussed its DataPath purchase and guided to $305m–$325m in sales. The reported $305.448m cleared the low end. Operating profit nevertheless fell from $28.085m to $27.697m. Separate acquired sales and product mix from organic demand.',
         'ב־26/02/2024 דנה החברה ברכישת DataPath וצפתה מכירות של 305 עד 325 מיליון דולר. בפועל נרשמו 305.448 מיליון דולר, מעל הרף התחתון. בכל זאת הרווח התפעולי ירד מ־28.085 ל־27.697 מיליון דולר. חשוב להפריד את המכירות שנרכשו ואת תמהיל המוצרים מהביקוש האורגני.'
       )}</p>${refs(cited('g20s',t('2020 results','תוצאות 2020')),cited('g21s',t('2021 results','תוצאות 2021')),cited('g23',t('Initial range','תחזית ראשונית')),cited('g24f',t('2024 report','דוח 2024')))}`)}
    ${group('ormat',t('Ormat · Backlog can double-count sales','אורמת · סכנת ספירה כפולה של הזמנות'),
       `<p>${t(
         'Ormat Technologies’ $243m product backlog at 26/02/2018 included revenue already recognized that year. Subtract the recognized part before forecasting remaining sales. Five available changes in the reported balance pointed in the same direction as simply repeating prior segment sales growth. No pair met every comparability requirement.',
         'צבר ההזמנות במגזר המוצרים של אורמת טכנולוגיות בסך 243 מיליון דולר נכון ל־26/02/2018 כלל הכנסות שכבר הוכרו באותה שנה. יש להפחית את החלק שכבר הוכר לפני חיזוי יתרת המכירות. כל חמשת השינויים הזמינים בצבר הצביעו על אותו כיוון כמו חזרה על מגמת מכירות המגזר בשנה הקודמת. אף זוג לא עמד בכל דרישות ההשוואה.'
       )}</p>${refs(cited('o17',t('2017 results','תוצאות 2017')),cited('o17k',t('2017 annual report','דוח שנתי 2017')),cited('o23',t('2023 results','תוצאות 2023')),cited('o24',t('2024 results','תוצאות 2024')))}`)}
    </section>`;
}
