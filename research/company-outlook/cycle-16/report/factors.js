function factorText() {
  return {
    sustainable: [
      t('Sustainable earnings','רווחיות לאורך זמן'),
      t('Third-quarter net margin falls below both previous annual margins. Profitability may be weakening, but comparing a single quarter with entire years can mistake seasonality for a lasting change.',
        'שיעור הרווח הנקי ברבעון השלישי נמוך מבכל אחת משתי השנים הקודמות. הרווחיות עשויה להישחק, אבל השוואה של רבעון אחד לשנים שלמות עלולה לבלבל בין עונתיות לשינוי מתמשך.')
    ],
    owner: [
      t('Cash after investment','מזומן לאחר השקעה'),
      t('Last year’s operating cash flow less tagged cash purchases of property, plant and equipment falls short of net income. This tests cash conversion using disclosed purchases, which can omit other spending. Owner earnings require an estimate of maintenance spending. Working capital already enters cash flow.',
        'התזרים השנתי מפעילות שוטפת בניכוי התשלומים שתויגו כרכישת רכוש קבוע נמוך מהרווח הנקי. כך בודקים כמה מהרווח נשאר במזומן אחרי הרכישות שדווחו. ייתכנו הוצאות נוספות. חישוב הרווח לבעלים דורש אומדן של ההשקעה הנחוצה לשימור הפעילות. השינויים בהון החוזר כבר כלולים בתזרים.')
    ],
    pricing: [
      t('Pricing power','כוח תמחור'),
      t('Third-quarter gross margin falls from a year earlier. Customer pricing may no longer offset costs. Product mix, currency and input prices can produce the same signal without any loss of pricing power.',
        'שיעור הרווח הגולמי ברבעון השלישי ירד בהשוואה לרבעון המקביל. ייתכן שהמחירים כבר לא מפצים על העלויות. גם תמהיל מוצרים, מטבע ומחירי תשומות יכולים להסביר את הירידה ללא פגיעה בכוח התמחור.')
    ],
    execution: [
      t('Operational track record','ביצועי ההנהלה לאורך זמן'),
      t('Both the last annual and latest third-quarter operating margins fell year over year. Recurring deterioration deserves investigation. These figures alone cannot assign responsibility to management.',
        'שיעור הרווח התפעולי ירד גם בשנה הקודמת וגם ברבעון השלישי האחרון לעומת התקופות המקבילות. הרעה חוזרת מצדיקה בדיקה. אין די בכך כדי לייחס אותה להנהלה.')
    ],
    efficiency: [
      t('Cost efficiency','יעילות תפעולית'),
      t('Selling, general and administrative expenses absorb a larger share of third-quarter sales than a year earlier. Fixed costs may be growing too fast. Check investment in future capacity before assuming that costs can be cut.',
        'הוצאות מכירה, הנהלה וכלליות תופסות נתח גדול יותר ממכירות הרבעון השלישי לעומת אשתקד. ייתכן שההוצאות הקבועות צומחות מהר מדי. לפני שמניחים שאפשר לקצץ בהן יש לבדוק השקעה בצמיחה עתידית.')
    ],
    acquisition: [
      t('Acquisitions and disposals','רכישות ומימושים'),
      t('A Form 8-K item 2.01 reported before the cutoff this year marks a completed acquisition or disposal. Both can break comparability. Recover like-for-like organic sales separately from the transaction and exchange rates.',
        'דיווח לפי סעיף 2.01 בטופס 8-K מתחילת השנה ועד לתחזית מצביע על רכישה או מימוש שהושלמו. שניהם עשויים לשבש את ההשוואה. יש להפריד בין הצמיחה האורגנית בפעילות הקיימת לבין השפעת העסקה ושינויי המטבע.')
    ],
    demand: [
      t('Customer demand','ביקוש מצד לקוחות'),
      t('Third-quarter sales fall year over year. Lower throughput can raise fixed cost per unit. Check volume and price separately, as currency translation and disposals can reduce sales even when customer demand holds.',
        'מכירות הרבעון השלישי ירדו מול הרבעון המקביל. פחות יחידות עלולות לייקר את העלות הקבועה ליחידה. יש לבדוק כמות ומחיר בנפרד. גם השפעות מטבע ומכירת פעילות יכולות להסביר את הירידה.')
    ],
    inventory: [
      t('Inventory intensity','מלאי ביחס למכירות'),
      t('September inventory divided by third-quarter sales rises year over year. More stock per dollar of sales can signal future discounts. Building stock to shorten delivery times would give the same warning.',
        'היחס בין המלאי בספטמבר למכירות הרבעון השלישי עלה לעומת אשתקד. מלאי גדול יותר לכל דולר מכירות עלול להוביל להנחות. גם הגדלת מלאי לקיצור זמני אספקה תפעיל אותה התרעה.')
    ],
    orders: [
      t('Customer advances','מקדמות מלקוחות'),
      t('Current contract liabilities relative to third-quarter sales fall year over year. Advance payments may be shrinking. Payment terms and recognition dates can change this ratio independently of the order backlog.',
        'ההתחייבויות השוטפות בגין חוזים ביחס למכירות הרבעון השלישי ירדו לעומת אשתקד. ייתכן שהמקדמות קטנו. גם תנאי תשלום ומועדי הכרה בהכנסה עשויים לשנות את היחס בלי שינוי בצבר ההזמנות.')
    ],
    liquidity: [
      t('Liquidity','נזילות'),
      t('At September, current liabilities exceed current assets. Near-term payments could outpace collections. Rapid customer receipts or committed credit can offset the apparent shortfall.',
        'בספטמבר ההתחייבויות השוטפות עולות על הנכסים השוטפים. ייתכן שהתשלומים יקדימו את הגבייה. גבייה מהירה או מסגרת אשראי מחייבת עשויות לכסות את הפער.')
    ],
    leverage: [
      t('Refinancing pressure','לחץ למחזור חוב'),
      t('The current portion of long-term debt exceeds cash and equivalents in September. Check dated maturities, restrictions, unused facilities and financing terms. This is a narrow test of a possible funding gap.',
        'החלויות השוטפות של חוב לזמן ארוך עולות בספטמבר על המזומנים ושווי המזומנים. זהו מבחן מצומצם לפער מימון אפשרי. יש לבדוק מועדי פירעון, מגבלות שימוש, מסגרות פנויות ותנאי מימון.')
    ],
    capital: [
      t('Return on capital','תשואה על ההון המושקע'),
      t('Annual operating profit divided by average invested capital falls. Capital equals assets less cash and current liabilities plus current maturities of long-term debt, with positive balances required. The pre-tax return can fall while a new plant ramps up. Check utilization and tax before drawing conclusions.',
        'הרווח התפעולי השנתי חלקי ההון המושקע הממוצע ירד. ההון מחושב כנכסים בניכוי מזומנים והתחייבויות שוטפות ובתוספת חלויות שוטפות של חוב לזמן ארוך. נדרשות יתרות חיוביות. התשואה לפני מס עלולה לרדת בזמן הרצה של מפעל. צריך לבדוק ניצולת ומס לפני הסקת מסקנות.')
    ],
    peers: [
      t('Competitor sales','מכירות המתחרים'),
      t('Median third-quarter sales growth among peers is negative. A shrinking market may pressure the company, yet a company losing less ground than peers can rank ahead. Verify shared markets and customers.',
        'חציון צמיחת המכירות ברבעון השלישי בקבוצת ההשוואה שלילי. שוק מתכווץ עלול לפגוע בחברה, אך חברה שנפגעה פחות ממתחרותיה יכולה להוביל בדירוג היחסי. יש לוודא שהתחרות היא באותם שווקים ועל אותם לקוחות.')
    ],
    macro: [
      t('US interest rates','הריבית בארצות הברית'),
      t('The upper limit of the US federal funds target range in June exceeds its level a year earlier. Floating-rate debt can become more expensive. The signal is shared across an entire forecast year and has no issuer-specific measure of exposure.',
        'הגבול העליון של טווח ריבית היעד בארצות הברית ביוני עלה לעומת יוני הקודם. חוב בריבית משתנה עשוי להתייקר. ההתרעה זהה לכל החברות באותה שנת תחזית ואינה מודדת את החשיפה של חברה מסוימת.')
    ],
    event: [
      t('Adverse disclosures','דיווחים על אירועים שליליים'),
      t('A Form 8-K item 1.03, 2.04 or 4.02 was filed between January and the cutoff. It can signal bankruptcy, a debt trigger or unreliable accounts. Read the announcement before inferring a cash impact.',
        'דיווח בטופס 8-K לפי סעיף 1.03, 2.04 או 4.02 מתחילת השנה ועד מועד התחזית עשוי להעיד על הליך פשיטת רגל, עילה להעמדת חוב לפירעון או בעיית מהימנות בדוחות. יש לקרוא את הדיווח לפני הסקת מסקנות על התזרים.')
    ]
  };
}
const metricCell = (label,v) => `<span class="labelled">${label}<strong>${v}</strong></span>`;
function factorRow(r) {
  const [title,note] = factorText()[r.id];
  const change = valid(r.delta) && r.delta!==0 ? (r.delta > 0 ? 'positive' : 'negative') : '';
  const head = `<span class="factor-name">${title}</span>
    ${metricCell(t('Matched','הושוו'),count(r.n))}
    ${metricCell(t('Accuracy Δ (pp)','שינוי בדיוק (נ״א)'),`<span class="${change}">${pp(r.delta)}</span>`)}
    ${metricCell(t('95% range (pp)','טווח 95% (נ״א)'),interval(r,true))}
    ${metricCell(t('Misses Δ','שינוי בהחמצות'),r.n ? diff(r.misses-r.baseMisses) : '—')}`;
  const raw = r.n ? `<p>${t(
    `The warning alone flagged ${frac(r.flagged,r.n)} cases. Of those flagged, ${count(r.trueFlags)} were actual declines (${pct(r.trueFlags,r.flagged)}). It missed ${frac(r.declines-r.trueFlags,r.declines)} declines and raised ${count(r.flagged-r.trueFlags)} false alarms.`,
    `הגורם לבדו התריע ב־${frac(r.flagged,r.n)} מקרים. ב־${count(r.trueFlags)} מהמקרים האלה אכן הייתה ירידה (${pct(r.trueFlags,r.flagged)}). הוא החמיץ ${frac(r.declines-r.trueFlags,r.declines)} ירידות והפיק ${count(r.flagged-r.trueFlags)} התרעות שווא.`
  )}</p>
    ${table(title+' · '+t('Peer-relative performance','ביצועים ביחס לקבוצת ההשוואה'),
      [t('Peer comparison','השוואה יחסית'),t('Correct','נכונות'),t('Accuracy','דיוק'),t('Misses','החמצות'),t('False alarms','התרעות שווא'),t('Severe','חמורות')],
      [[t('Q3 alone','רבעון שלישי בלבד'),frac(r.baseline,r.n),pct(r.baseline,r.n),frac(r.baseMisses,r.declines),count(r.baseFalse),count(r.baseSevere)],
       [t('Q3 with this warning','רבעון שלישי והתרעה זו'),frac(r.hits,r.n),pct(r.hits,r.n),frac(r.misses,r.declines),count(r.false),count(r.severe)]])}`
    : `<p>${t('No matching peer results.','אין תוצאות מתאימות להשוואה יחסית.')}</p>`;
  const own = r.ownN ? `<h3>${t('A different question','שאלה נפרדת')}</h3><p>${t(
    `Did the company’s own operating margin fall by more than half a percentage point year over year? This comparison covers ${count(r.ownN)} cases, including ${count(r.ownDeclines)} declines.`,
    `האם שיעור הרווח התפעולי של החברה עצמה ירד ביותר מחצי נקודת אחוז לעומת התקופה המקבילה? נבדקו ${count(r.ownN)} מקרים, ובהם ${count(r.ownDeclines)} ירידות.`
  )}</p>${table(title+' · '+t('Operating margin','שיעור רווח תפעולי'),[
    t('Company alone','החברה עצמה'),t('Misses / declines','החמצות / ירידות'),t('False alarms / other','התרעות שווא / יתר המקרים')
  ], [
    [t('Repeat Q3 decline status','חזרה על המצב ברבעון השלישי'),frac(r.ownQ3Misses,r.ownDeclines),frac(r.ownQ3False,r.ownN-r.ownDeclines)],
    [t('Warning alone','התרעה בלבד'),frac(r.ownMisses,r.ownDeclines),frac(r.ownFalse,r.ownN-r.ownDeclines)]
  ])}${ownChanges(r)}` : `<p>${t('No matching company margin results.','אין תוצאות מתאימות לשיעור הרווח של החברה.')}</p>`;
  return group('test-'+r.id,head,`<p>${note}</p>${raw}${own}`);
}
function factors() {
  const tests = data.factors.filter(f => f.h === state.horizon);
  return `<h1>${t('What each warning adds','התרומה של כל התרעה')}</h1>
    ${periods()}${windowNote(state.horizon)}
    <p>${t(
      'Test one warning at a time. When Q3 is neutral but either sales growth or net margin already trails peers beyond its cutoff, the warning changes that call to negative. Other calls stay intact. No warning carries a weight in v7.',
      'בודקים כל התרעה בנפרד. כשהתחזית של הרבעון השלישי ניטרלית אבל הצמיחה במכירות או שיעור הרווח הנקי כבר מתחת לסף השלילי ביחס לקבוצה, ההתרעה משנה את התחזית לשלילית. שאר התחזיות אינן משתנות. אף התרעה לא קיבלה משקל בגרסה v7.'
    )}</p>
    <p class="note">${t(
      'Each difference uses Q3 alone on the same cases. Higher accuracy in percentage points (pp) and fewer misses are better. A dash means insufficient data. Open a row for the warning on its own, severe errors and a separate test of operating margin.',
      'ההפרש מחושב לעומת הרבעון השלישי לבדו באותם מקרים. עדיפים עלייה בדיוק בנקודות אחוז (נ״א) וירידה במספר ההחמצות. קו מציין מחסור בנתונים. פתיחת שורה מציגה את ההתרעה לבדה, טעויות חמורות ובדיקה נפרדת לשיעור הרווח התפעולי.'
    )}</p>
    ${mismatch(state.horizon)}
    ${state.horizon==="future" ? inventoryChallenge() : ""}
    <div class="tests">${tests.map(factorRow).join('')}</div>
    <p class="note">${uncertainty()} ${t('Testing many warnings increases the chance of an apparent gain. Coverage differs from row to row.','בדיקת התרעות רבות מגדילה את הסיכוי ליתרון מקרי. הכיסוי משתנה משורה לשורה.')}</p>
    ${extraStudies()}
    <section><h2>${t('Where the filings need a closer look','מה עדיין דורש עיון בדוחות')}</h2>
      <p>${t(
        'Prices and volumes, organic growth, true order backlog, management guidance, maintenance investment and exposure to geopolitical shocks require individual disclosures. The comparisons above use limited indicators. They cannot identify the effect of those underlying factors.',
        'מחירים וכמויות, צמיחה אורגנית, צבר הזמנות בפועל, תחזיות ההנהלה, השקעה בשימור הפעילות וחשיפה לזעזועים גאופוליטיים דורשים דיווחים פרטניים. המדדים המצומצמים בטבלה אינם מבודדים את השפעת הגורמים האלה.'
      )}</p>
      ${go('israel',t('Read the Israeli company studies','מחקרי החברות הישראליות'))}
    </section>`;
}
