state.israelCompany='all';
state.israelMethod='wip';
const noteFields=()=>({
  none:t('Never warn','ללא התרעות'), all:t('Always warn','התרעה תמיד'),
  q3:t('Q3 margin','שיעור רווח ברבעון השלישי'), annual:t('Last annual margin','שיעור רווח שנתי אחרון'),
  inventory:t('Inventory / sales','מלאי ביחס למכירות'), raw:t('Raw materials / sales','חומרי גלם ביחס למכירות'),
  wip:t('Work in process / sales','מלאי בתהליך ביחס למכירות'), finished:t('Finished goods / sales','מוצרים מוגמרים ביחס למכירות'),
  inventory_amount:t('Inventory, dollars','מלאי בדולרים'), raw_amount:t('Raw materials, dollars','חומרי גלם בדולרים'),
  wip_amount:t('Work in process, dollars','מלאי בתהליך בדולרים'), finished_amount:t('Finished goods, dollars','מוצרים מוגמרים בדולרים'),
  receivables:t('Receivables / sales','לקוחות ביחס למכירות'), gross:t('Gross margin','שיעור רווח גולמי')
});
function noteCase(c) {
  const {values,refs:documents}=data.israel;
  const year=Number(c.origin.slice(-4));
  const mn=c[state.israelMethod];
  const badge=!valid(mn)?'ungraded':c.event?(mn?'tp':'fn'):(mn?'fp':'tn');
  const heading=`<span class="company"><bdi>${esc(c.issuer)}</bdi><small>${num(c.origin)} · ${t('Target year','שנת יעד')} ${year+1}</small></span>
    ${labelValue(t('Prediction','תחזית'),warning(mn))}
    ${labelValue(t('Actual change (pp)','שינוי בפועל (נ״א)'),pp(c.delta_pp))}
    <span class="badge ${badge}">${statuses()[badge]}</span>`;
  const n=values[c.notes_id], q=values[c.q3_id], result=values[c.result_id];
  const lines = {
    sales:t('Sales','מכירות'), oi:t('Operating income','רווח תפעולי'), gross:t('Gross profit','רווח גולמי'), receivables:t('Trade receivables','יתרת לקוחות'),
    inventory:t('Total inventory','סך המלאי'), raw:t('Raw materials and components','חומרי גלם ורכיבים'),
    wip:t('Work in process','מלאי בתהליך'), finished:t('Finished goods','מוצרים מוגמרים'), other:t('Other inventory','מלאי אחר')
  };
  const headingNote=t('Amounts in thousands of US dollars','סכומים באלפי דולרים');
  const cols=[headingNote,year-2,year-1,t('Earlier share of sales','שיעור מהמכירות קודם'),t('Latest share of sales','שיעור מהמכירות אחרון')];
  const rows=Object.entries(lines).map(([k,label])=>[label,num(count(n[k+'_p'])),num(count(n[k])),
    pct(rate(n[k+'_p'],n.sales_p)),pct(rate(n[k],n.sales))]);
  const source=(key,caption)=>link(documents[key].url,caption+' · '+documents[key].date);
  const tag = ' · '+c.issuer+' · '+c.origin;
  const actuals = table(t('Reported operating margins','שיעורי הרווח התפעולי שדווחו')+tag,[
    t('Period','תקופה'),lines.sales,lines.oi,t('Margin','שיעור רווח')
  ],[q,result].flatMap((x,i)=>['_p',''].map((suffix,j)=>[
    (i===0?t('Q3 ','רבעון שלישי '):'')+(year+i+j-1),
    num(count(x['sales'+suffix])),num(count(x['oi'+suffix])),pct(rate(x['oi'+suffix],x['sales'+suffix]))
  ])));
  const content=`<p><b>${noteFields()[state.israelMethod]}</b> · ${warning(mn)}</p>
    <h2>${t('Latest annual report available at the cutoff','הדוח השנתי האחרון שהיה זמין במועד התחזית')}</h2>
    ${table(headingNote+tag,cols,rows)}
    <h2>${t('Earlier third quarter and later annual outcome','הרבעון השלישי שהיה ידוע והתוצאה השנתית שפורסמה בהמשך')}</h2>
    <p class="meta">${headingNote}. ${t('Only the quarterly figures here were public on the forecast date.','מבין הנתונים בטבלה זו, רק הנתונים הרבעוניים היו ידועים במועד התחזית.')}</p>
    ${actuals}
    <p>${outcome(c.event)} · ${pp(c.delta_pp)} ${t('percentage points','נקודות אחוז')}. ${c.severe?t('Operating profit turned into a loss.','הרווח התפעולי הפך להפסד.'):''}</p>
    ${refs([source(c.notes_id,t('Annual notes','ביאורי הדוח השנתי')),source(c.q3_id,t('Third quarter','רבעון שלישי')),source(c.result_id,t('Later result','תוצאה מאוחרת'))])}`;
  return detail('israel-'+c.notes_id,heading,content,'record');
}
function israeliPanel() {
  const {notes,stats} = data.israel;
  const l=fieldNames();
  const companies = [...new Set(notes.map(x=>x.issuer))];
  const current = notes.filter(c=>state.israelCompany==='all'||c.issuer===state.israelCompany);
  const summary = Object.entries(stats).map(([key,m])=>[
    s(noteFields()[key]),frac(m.tp+m.tn,m.n),pct(100*m.accuracy),pct(100*m.balanced),pct(valid(m.precision)?100*m.precision:null),
    pct(100*m.recall),frac(m.fn,m.tp+m.fn),frac(m.fp,m.tn+m.fp),count(m.severe_misses)
  ]);
  return `<section>
    <h2>${t('Inside three Israeli companies’ notes','בתוך הביאורים של שלוש חברות ישראליות')}</h2>
    <p>${t(
      'A separate, deliberately selected study covers five December forecasts each for TAT Technologies, Kamada and SolarEdge. Three of four declines occurred at SolarEdge. With only three companies there is no reliable statistical ranking. These cases stay outside the main panel.',
      'במחקר נפרד נבחרו במכוון חמש תחזיות דצמבר לכל אחת משלוש החברות תאת טכנולוגיות, קמהדע וסולאראדג׳. שלוש מתוך ארבע הירידות היו בסולאראדג׳. שלוש חברות אינן בסיס לדירוג סטטיסטי מהימן. המקרים אינם נכללים במדגם העיקרי.'
    )}</p>
    <p>${t(
      'Use the prior annual report’s own comparative column. A rise in inventory or trade receivables relative to annual sales, a rise in inventory dollars or a fall in gross margin each triggers a separate warning. Q3 and annual operating margins use the same strict half-point threshold as the target.',
      'משתמשים בטור ההשוואה בדוח השנתי הקודם. עלייה ביחס המלאי או יתרת הלקוחות למכירות השנתיות, עלייה בשווי המלאי בדולרים וירידה בשיעור הרווח הגולמי מפעילות כל אחת התרעה נפרדת. שיעור הרווח התפעולי ברבעון השלישי ובשנה הקודמת נבדק באותו סף של ירידה ביותר מחצי נקודת אחוז.'
    )}</p>
    <p class="notice">${t(
      'Work in process relative to sales and the latest quarter both matched 9 of 15. The inventory test missed one decline instead of two and raised five false alarms instead of four. Higher total inventory dollars caught all four declines at the cost of eight false alarms.',
      'מלאי בתהליך ביחס למכירות והרבעון האחרון הניבו שניהם 9 הצלחות מתוך 15. בבדיקת המלאי בתהליך נרשמה החמצה אחת לעומת שתיים וחמש התרעות שווא לעומת ארבע. עלייה בסך המלאי בדולרים זיהתה את כל ארבע הירידות במחיר של שמונה התרעות שווא.'
    )}</p>
    ${detail('israel-metrics',t('All indicators on the same 15 cases','כל הסימנים באותם 15 מקרים'),
      table(t('Israeli annual note tests','בדיקות בביאורים בחברות ישראליות'),[t('Indicator','סימן'),t('Correct','נכונות'),l.accuracy,l.balanced,l.precision,l.recall,l.fn,l.fp,l.severe],summary,'wide-table'))}
    <p class="meta">${t(
      'Raw materials include components where grouped by the company. TAT regrouped spare parts with components in its 2023 accounts and their 2022 comparison. A rebound from deeply negative margins can still leave an operating loss, as at SolarEdge in 2025.',
      'חומרי גלם כוללים רכיבים כשהחברה הציגה אותם יחד. תאת צירפה חלקי חילוף לרכיבים בדוח 2023 ובמספרי ההשוואה ל־2022. גם התאוששות גדולה בשיעור הרווח עלולה להותיר הפסד תפעולי, כפי שקרה בסולאראדג׳ ב־2025.'
    )}</p>
    <div class="paired-filters">
      ${select('israelCompany',t('Company','חברה'),{all:t('All three companies','כל שלוש החברות'),...Object.fromEntries(companies.map(k=>[k,k]))})}
      ${select('israelMethod',t('Indicator','סימן אזהרה'),noteFields())}
    </div>
    <p class="meta" role="status">${t(`${current.length} cases · Open a row for amounts and dated sources.`,`${current.length} מקרים · לפתיחת סכומים ומקורות מתוארכים יש לבחור שורה.`)}</p>
    ${current.map(noteCase).join('')}
  </section>`;
}
