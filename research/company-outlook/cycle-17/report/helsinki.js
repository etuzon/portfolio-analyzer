function helsinkiPanel() {
  const {rates,grades}=data.helsinki;
  const labels={
    q3:nameOf('q3own'),nine:nameOf('nineown'),annual:nameOf('annual'),
    stock:nameOf('inventory'),trailing:t('Trailing 12 months','12 חודשים אחרונים'),
    always:nameOf('always'),never:nameOf('never')
  };
  const l=fieldNames();
  const overview=table(t('Helsinki challenge on seven common companies','הבדיקה בהלסינקי בשבע החברות המשותפות'),
    [t('Rule','שיטה'),t('Correct','נכונות'),l.accuracy,l.balanced,l.precision,l.recall,l.fn,l.fp],
    Object.entries(rates).map(([k,m])=>[labels[k],frac(m.tp+m.tn,m.n),pct(m.accuracy),pct(m.balanced),
    pct(m.precision),pct(m.recall),frac(m.fn,m.tp+m.fn),frac(m.fp,m.tn+m.fp)]),'wide-table');
  const issue = {
    Cargotec:t('Kalmar and MacGregor moved outside continuing operations.','קלמר ומקגרגור הועברו לפעילות מופסקת.'),
    Nokia:t('The 2024 comparative excludes Submarine Networks. Using the new scope would turn the inventory warning into a false alarm.',
      'נתוני ההשוואה בדוח 2024 הוציאו את פעילות הכבלים התת־ימיים. לפי ההיקף החדש התרעת המלאי הייתה הופכת להתרעת שווא.'),
    Kojamo:t('Investment property was outside the industry scope.','נדל״ן להשקעה לא נכלל בענפים שנבדקו.'),
    Neste:t('Inventory fell from €4,189m to €3,839m, while Q3 sales fell from €6,583m to €5,973m. The ratio rose. Check physical volumes and prices before assuming excess units.',
      'המלאי ירד מ־4,189 ל־3,839 מיליון אירו, ומכירות הרבעון השלישי ירדו מ־6,583 ל־5,973 מיליון אירו. היחס עלה. לפני שמניחים שיש עודף יחידות צריך לבדוק כמויות ומחירים.'),
    Konecranes:t('Q3 margin fell 0.67 points while the nine-month margin gained 4.85. The quarter alone raised a false alarm.',
      'שיעור הרווח התפעולי ברבעון השלישי ירד ב־0.67 נקודת אחוז ואילו בתשעת החודשים הוא עלה ב־4.85 נקודות אחוז. הרבעון לבדו הפיק התרעת שווא.')
  };
  const scope=t('Operating flows had been re-presented without comparable balance sheets. Inventory, prior-year and trailing figures were withheld.',
    'נתוני הפעילות הוצגו מחדש בלי התאמה מקבילה במאזנים. המלאי, השנה הקודמת ו־12 החודשים האחרונים לא נבדקו.');
  const records=grades.map((c,i)=>{
    const msg=issue[c.issuer]??(['Fortum','Metso'].includes(c.issuer)?scope:'');
    const heading=`<span><bdi>${esc(c.issuer)}</bdi> · ${valid(c.actual)?outcome(c.actual):statuses().ungraded}</span>`;
    const margins=valid(c.actual)?`<p>${t('Operating margin','שיעור רווח תפעולי')} · 2023 ${pct(c.m23)} · 2024 ${pct(c.m24)} · ${pp(c.change_pp)} ${t('percentage points','נקודות אחוז')}</p>`:'';
    const calls=c.sources.length?`<div class="figures">${Object.entries(labels).map(([k,label])=>labelValue(label,warning(c[k]))).join('')}</div>`:'';
    const caption=x=>{
      const y=x.period.slice(-4);
      return (x.period.startsWith('Q3')?t('Q3 ','רבעון שלישי '):t('Full year ','שנת '))+y+' · '+x.published+t(' · pp. ',' · עמ׳ ')+x.pages;
    };
    return detail('helsinki-'+i,heading,(msg?`<p>${msg}</p>`:'')+margins+calls+refs(c.sources.map(x=>link(x.url+'#page='+x.pages.split(',')[0],caption(x)))));
  });
  return `<section id="helsinki">
    <h2>${t('Helsinki · Seven correct calls in one market year','הלסינקי · שבע תחזיות נכונות בשנה אחת בשוק אחד')}</h2>
    <p>${t(
      'An independent reviewer fixed a 12-company sample and froze warnings using information public by 12/12/2023 before retrieving the 2023 and 2024 outcomes. One real estate company was outside scope. Two companies changed reporting scope. Two more lacked comparable historical balance sheets. Seven remained for a full comparison.',
      'בודק עצמאי קבע מדגם של 12 חברות וקיבע התרעות על סמך מידע שפורסם עד 12/12/2023 לפני איסוף תוצאות 2023 ו־2024. חברת נדל״ן אחת הייתה מחוץ לתחום המחקר. שתי חברות שינו את היקף הדיווח ולעוד שתיים חסרו מאזנים היסטוריים בני השוואה. שבע חברות נשארו להשוואה מלאה.'
    )}</p>
    <p class="notice">${t(
      'The inventory-to-sales warning matched all seven outcomes. Even under an independence assumption, the 95% Wilson interval is 64.6–100%. These companies shared a market and a year. No company crossed from profit to loss among graded cases. This retired historical exercise adds no prospective validation credit.',
      'ההתרעה לפי המלאי ביחס למכירות התאימה לכל שבע התוצאות. אפילו בהנחת אי־תלות רווח הסמך של 95% לפי וילסון הוא 64.6% עד 100%. החברות פעלו בשוק אחד ובשנה אחת. אף חברה שקיבלה תוצאה לא עברה מרווח להפסד. הבדיקה ההיסטורית הסתיימה ואינה מוסיפה תצפיות לאימות תחזיות שנרשמו מראש.'
    )}</p>
    ${overview}
    <p class="meta">${t(
      'The same strict decline of more than half a point applies. Inventory is the September balance divided by Q3 sales, compared with the same ratio a year earlier. Counting all nine comparable Q3 cases gives six correct, against eight for nine months. Open a company for the dated releases.',
      'גם כאן נדרשת ירידה של יותר מחצי נקודת אחוז. מחלקים את יתרת המלאי בספטמבר במכירות הרבעון השלישי ומשווים לאותו יחס אשתקד. בכל תשעת המקרים עם תוצאות בנות השוואה לרבעון השלישי נרשמו שש הצלחות, לעומת שמונה בתשעת החודשים. אפשר לפתוח חברה לעיון בדוחות המתוארכים.'
    )}</p>
    ${refs([link('https://www.seligson.fi/suomi/esitteet/Seligson_puolivuosikertomus_20230630.pdf#page=32',t('First 12 holdings on page 32','12 ההחזקות הראשונות בעמוד 32')),link('https://www.seligson.fi/sco/omx-helsinki-25-stock-exchange-releases/',t('Publication on 30/08/2023','פרסום מ־30/08/2023'))])}
    ${records.join('')}
  </section>`;
}
