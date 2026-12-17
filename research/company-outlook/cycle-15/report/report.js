const byId = id => document.getElementById(id);
let he = new URLSearchParams(location.search).get('lang') === 'he';
let current;
const t = (en,il) => he ? il : en;
const esc = value => String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const b = value => '<bdi dir="ltr">' + esc(value) + '</bdi>';
const count = n => Number(n).toLocaleString('en-US');
const n = value => b(count(value));
const p = (s,cl='') => '<p class="'+cl+'">'+s+'</p>';
const note = s => p(s,'note');
const title = (heading,lead) => '<h1>'+heading+'</h1>'+p(lead,'lead');
const verdict = s => '<aside class="verdict">'+p(s)+'</aside>';
const link = (page,text) => '<a href="#'+page+'">'+text+'</a>';
const list = arr => '<ol>'+arr.map(x=>'<li>'+x+'</li>').join('')+'</ol>';
const heading = (label,short) => '<span class="long">'+label+'</span><span class="short" aria-hidden="true">'+short+'</span>';
const helper = s=>'<div class="short" aria-hidden="true">'+note(s)+'</div>';
const openSections = new Map();
function disclosure(id,label,body,show=false) {
  return '<details id="'+id+'" '+((openSections.get(id) ?? show) ? 'open' : '')+'><summary>'+label+
    '</summary><div class="copy">'+body+'</div></details>';
}
function table(label,columns,rows,cl=''){
  return '<div class="table" role="region" tabindex="0" aria-label="'+esc(label)+'"><table class="'+cl+
    '" aria-label="'+esc(label)+'"><thead><tr>'+columns.map(c=>'<th scope="col">'+c+'</th>').join('')+
    '</tr></thead><tbody>'+rows.map(([first,...rest])=>'<tr><th scope="row">'+first+
      '</th>'+rest.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
}
const track = (value,max) => '<div class="track" aria-hidden="true"><i style="width:'+(100*value/max)+'%"></i></div>';
const metric = (value,caption) => '<div class="metric"><bdi dir="ltr" class="score">'+esc(value)+'</bdi>'+caption+'</div>';
const originals = (i,a,c) => '<div class="refs">'+[a,c].map((s,j)=>
  '<a target="_blank" rel="noopener noreferrer" href="'+esc(data.refs[i+j])+'">'+s+'</a>').join('')+'</div>';

function caseFigures(item,key){
  const millions = x => b((x/1000).toFixed(3).replace('-','−'));
  const percent = x => b(Number(x).toFixed(2)+'%');
  const us = t('USD millions','מיליוני דולר');
  const metricLabel = t('Measure','נתון');
  const check = t('Check the figures','בדיקת המספרים');
  const body = item.en.title+' '+item.en.finding;
  if (/Ham[–‑ -]?Let/i.test(body)) {
    const company=data.israel['Ham-Let'];
    if (/IFRS 16/.test(body)) {
      const d=company[2019];
      return disclosure(key,check+' · '+t('leases','חכירות'),
        note(t('USD millions in 2019, with and without the lease accounting change.',
          'במיליוני דולר לשנת 2019, עם השינוי החשבונאי בחכירות ובלעדיו.'))+
        table(t('Ham-Let lease sensitivity','השפעת תקן החכירות בהמ־לט'),
          [metricLabel,t('Reported','מדווח'),t('Without IFRS 16','ללא תקן החכירות')],[
            [t('Operating cash flow','תזרים שוטף'),millions(d.op_cash),millions(d.op_cash_no_ifrs16)],
            [t('Operating profit','רווח תפעולי'),millions(d.op_profit),millions(d.op_profit_no_ifrs16)]
          ])+
        p(t('The company still shows higher operating cash flow and lower operating profit than in 2018 under either treatment.',
          'בשתי שיטות הדיווח התזרים מפעילות שוטפת גדל והרווח התפעולי ירד לעומת 2018.')));
    }
    const years=[2018,2019];
    const metrics=[
      ['sales',t('Sales','מכירות'),millions],
      ['finished',t('Finished goods','תוצרת גמורה'),millions],
      ['finished_days',t('Finished goods days','ימי תוצרת גמורה'),n],
      ['op_profit',t('Operating profit','רווח תפעולי'),millions],
      ['op_profit_to_annual_sales',t('Operating margin','שיעור רווח תפעולי'),percent],
      ['finance_expense',t('Finance expense','הוצאות מימון'),millions],
      ['op_cash',t('Operating cash flow','מזומן מפעילות שוטפת'),millions]
    ];
    return disclosure(key,check+' · '+t('Ham-Let','המ־לט'),
      note(t('USD millions, except days and margins.','במיליוני דולר, למעט ימים ושיעורי רווח.'))+
      table(t('Ham-Let annual comparison','השוואה שנתית בהמ־לט'),[metricLabel,...years],
        metrics.map(([field,label,fmt])=>[label,...years.map(y=>fmt(company[y][field]))]))+
      p(t('Rising cash flow calls for a separate check of collection timing and receivables sold. It cannot by itself resolve the fall in margins.',
        'עלייה בתזרים המזומנים מצריכה בדיקה נפרדת של מועדי הגבייה ומכירת חובות לקוחות. לבדה היא אינה מסבירה את הירידה בשיעורי הרווח.')));
  }
  if (/Gilat/i.test(body)) {
    const d=data.israel.Gilat[2015];
    return disclosure(key,check+' · '+t('Gilat','גילת'),
      table(t('Gilat operating result in 2015','התוצאה התפעולית של גילת ב־2015'),['2015',us],[
        [t('Operating loss','הפסד תפעולי'),millions(d.op_profit)],
        [t('Add back restructuring','הוספת הוצאות ארגון מחדש'),millions(d.restructuring)],
        [t('Result before this expense','תוצאה לפני הוצאה זו'),b(Number(d.op_profit_before_restructuring_only).toFixed(3).replace('-','−'))]
      ])+
      p(t('Removing this expense alone still leaves a loss. Other costs and the timing of project income require separate checks.',
        'גם אחרי נטרול הוצאה זו בלבד נותר הפסד. את יתר העלויות ואת מועד ההכרה בהכנסה מהפרויקטים יש לבחון בנפרד.')));
  }
  if (/Ormat/i.test(body)) {
    const d=data.israel['Ormat Technologies'];
    return disclosure(key,check+' · '+t('Ormat','אורמת'),
      table(t('Ormat gross margins','שיעורי רווח גולמי באורמת'),[t('Gross margin','שיעור רווח גולמי'),'2016','2017'],
        [['electricity_gp',t('Electricity','חשמל')],['product_gp',t('Products','מוצרים')],['group_gp',t('Group','קבוצה')]]
          .map(([field,label])=>[label,...[2016,2017].map(y=>percent(d[y][field]))]))+
      p(t('The group figure combines segments with different sales weights. The electricity and product margins moved in opposite directions.',
        'שיעור הרווח של הקבוצה משקלל מגזרים שונים לפי חלקם במכירות. שיעורי הרווח בחשמל ובמוצרים נעו בכיוונים מנוגדים.')));
  }
  if (/\bISCAR\b/i.test(body)) {
    const d=data.israel['ISCAR group']['05/07/2006'];
    return disclosure(key,check+' · '+t('ISCAR','ישקר'),
      table(t('Implied ISCAR equity','שווי ההון המשתמע של ישקר'),[t('Transaction','עסקה'),b('05/07/2006')],[
        [t('Purchased stake','חלק שנרכש'),b(d.stake+'%')],
        [t('Cost in USD billions','עלות במיליארדי דולר'),n(d.cost)],
        [t('Implied total in USD billions','שווי משתמע במיליארדי דולר'),n(d.implied_equity_at_same_terms)]
      ])+
      p(t('The implied equity value assumes the same price per share for every share. The remaining shares could have different terms.',
        'שווי ההון המשתמע מניח שכל המניות נמכרות במחיר זהה למניה. התנאים ליתרה עשויים להיות שונים.')));
  }
  return '';
}

function owner(id,name,firm){
  const lang=t('en','he');
  const evidence=data.owners.filter(r=>r.owner===id).map((r,i)=>{
    const {title,finding,test,limit}=r[lang];
    const citations=r.sources.map(x=>'<a target="_blank" rel="noopener noreferrer" href="'+esc(x.url)+'">'+esc(x[lang])+'</a>').join('');
    return disclosure(id+i,esc(title),
      p(esc(finding))+
      '<dl><dt>'+t('What to test','מה כדאי לבדוק')+'</dt><dd>'+esc(test)+'</dd><dt>'+
      t('What remains uncertain','מה עדיין לא ידוע')+'</dt><dd>'+esc(limit)+'</dd></dl>'+
      caseFigures(r,id+'-figures-'+i)+'<div class="refs">'+citations+'</div>',i===0);
  }).join('');
  return '<section class="column owner"><h2>'+name+'</h2>'+p(firm,'firm')+evidence+'</section>';
}

function investors(){
  return title(t('Can the company sustain its profits?','האם החברה יכולה לשמור על רווחיה?'),
    t('A controlling owner like Ishay Davidi can change how a plant operates. Warren Buffett asks how much the business must reinvest. How far can an outside investor use public filings to anticipate the payoff?',
      'בעל שליטה כמו ישי דוידי יכול לשנות את אופן הפעולה של מפעל. וורן באפט בוחן כמה נדרש להשקיע בחזרה בעסק. באיזו מידה משקיע מבחוץ יכול לחזות את התמורה מתוך דוחות פומביים?'))+
    verdict(t('<strong>Keep the annual model at v6.</strong> The '+link('planning','sample review')+' found too few independent companies to test a new rule reliably. All 2,111 pending forecasts stay unchanged.',
      '<strong>ממשיכים עם המודל השנתי '+b('v6')+'.</strong> ב'+link('planning','בדיקת המדגם')+' לא נמצאו די חברות בלתי תלויות כדי לבחון כלל חדש באמינות. כל 2,111 התחזיות הממתינות נשמרו ללא שינוי.'))+
    '<div class="columns">'+
    owner('Davidi',t('Ishay Davidi','ישי דוידי'),t('FIMI · Israel','קרן פימי · ישראל'))+
    owner('Buffett',t('Warren Buffett','וורן באפט'),t('Berkshire Hathaway','ברקשייר האת׳וויי'))+
    '</div>'+
    disclosure('apply',t('Use these questions for another company','איך ליישם את השאלות בחברה אחרת'),
      p(t('For a direct analysis in Codex, replace the company name and date in this request.',
        'לניתוח ישיר בצ׳אט, החליפו את שם החברה והתאריך בבקשה הבאה.'))+
      p(t('Use $buffett-davidi-analysis to review [company] as of [date] for a minority shareholder. What cash can the business keep after maintaining output? What can its controlling owner improve, at what cost and by when? Compare unchanged operations, successful execution and a setback. Cite dated filings and show what would change your conclusion.',
        'השתמש ב־'+b('$buffett-davidi-analysis')+' כדי לבחון את [שם החברה] נכון ל־[תאריך] מנקודת המבט של בעל מניות מיעוט. כמה מזומן נשאר אחרי ההשקעה הדרושה לשימור התפוקה? מה יכול בעל השליטה לשפר, באיזו עלות ועד מתי? השווה בין המשך הפעילות הקיימת, ביצוע מוצלח ועיכוב בתוכנית. הפנה לדוחות מתוארכים והסבר מה ישנה את המסקנה.')))+
    note(t('We developed the tests independently of the investors. Each source link opens online in a new tab.',
      'פיתחנו את הבדיקות באופן עצמאי. אין בהצגתן משום המלצה מצד המשקיעים. קישורי המקורות נפתחים באינטרנט בלשונית חדשה.'));
}

function evidence(){
  const {eps,stock:{all,manufacturing:mfg}}=data;
  return title(t('What could we tell before results arrived?','מה אפשר היה לדעת לפני פרסום התוצאות?'),
    t('We revisited earlier filings to see when an adjustment could change a forecast and whether order disclosures could explain an inventory increase. All cases were already known.',
      'חזרנו לדוחות קודמים כדי לברר מתי התאמה לרווח עשויה לשנות תחזית והאם דיווח על הזמנות יכול להסביר גידול במלאי. כל המקרים כבר היו מוכרים.'))+
    '<div class="columns"><section class="box column"><h2>'+t('A small change in direction','שינוי בכיוון התחזית')+'</h2>'+
    metric(eps.changed_direction+' / '+eps.supported,t('forecasts changed direction. Restoring recurring restructuring and productivity costs changed all '+n(eps.touched)+' earnings estimates for three beverage companies over 2020–24. Only one predicted a decline.',
      'תחזיות שינו כיוון. החזרת ההוצאות החוזרות על ארגון מחדש והתייעלות שינתה את כל '+n(eps.touched)+' אומדני הרווח בשלוש חברות משקאות בשנים 2020–2024. רק אחת מהתחזיות הצביעה על ירידה.'))+
    p(t('For fiscal 2021, Keurig Dr Pepper earned 150 US cents per diluted share and reported 160 adjusted. Two adjustments for restructuring, integration and productivity totaled 20 cents after 18 the year before.',
      'בשנת הכספים 2021 הרוויחה קיוריג ד״ר פפר 150 סנט אמריקאי למניה בדילול מלא ודיווחה על רווח מתואם של 160 סנט. ההתאמות בגין ארגון מחדש, שילוב פעילויות והתייעלות הסתכמו ב־20 סנט אחרי 18 בשנה הקודמת.'))+
    p(t('Repeating 160 suggests an increase. Restoring the costs gives '+b('160 − 20 = 140')+' cents, below 150. That switches the forecast to a decline. The other change was to a flat forecast.',
      'חזרה על 160 משמעה עלייה. החזרת העלויות נותנת '+b('160 − 20 = 140')+' סנט, פחות מ־150. לכן הכיוון מתחלף לירידה. המקרה הנוסף שבו השתנה הכיוון עבר לתחזית יציבה.'))+
    originals(0,t('2020 reconciliation','התאמות 2020'),t('2021 reconciliation','התאמות 2021'))+
    '</section><section class="box column"><h2>'+t('Which goods have buyers?','לאיזו סחורה יש קונים?')+'</h2>'+
    metric(all.stock_op_rpo+' / '+all.stock_op,t('cases with comparable inventory and Q3 margins also reported tagged remaining performance obligations for both September dates. The '+n(all.stock_op_rpo)+' cases came from '+n(all.stock_op_rpo_issuers)+' issuer identifiers.',
      'מקרים בעלי נתוני מלאי ורווחיות לרבעון השלישי כללו גם דיווח מתויג על יתרת מחויבויות ביצוע בשני מועדי ספטמבר. '+n(all.stock_op_rpo)+' המקרים הגיעו מ־'+n(all.stock_op_rpo_issuers)+' מזהי חברות.'))+
    p(t('None of those notes established how much of the finished stock was committed for delivery in the following Q1. The amount remains unknown. Customers may still have placed orders.',
      'אף ביאור לא הראה כמה מהתוצרת הגמורה כבר הובטח לאספקה ברבעון הראשון העוקב. הכמות אינה ידועה. ייתכן שלקוחות כבר הזמינו את הסחורה.'))+
    p(t('Enphase finished goods rose from $104.326 million in September 2022 to $145.617 million a year later. Of $480.063 million in remaining obligations, $112.125 million related to the whole of 2024. This does not identify buyers for those units in Q1.',
      'מלאי התוצרת הגמורה של אנפייז עלה מ־104.326 מיליון דולר בספטמבר 2022 ל־145.617 מיליון דולר כעבור שנה. מתוך יתרת מחויבויות ביצוע של 480.063 מיליון דולר, 112.125 מיליון יוחסו לשנת 2024 כולה. הנתון אינו מזהה קונים למלאי הזה ברבעון הראשון.'))+
    originals(2,t('Enphase Q3 2022','אנפייז, רבעון שלישי 2022'),t('Enphase Q3 2023','אנפייז, רבעון שלישי 2023'))+
    disclosure('coverage',t('How we counted the filings','כיצד ספרנו את הדוחות'),
      p(t('Among '+n(all.attempts)+' company years in 2020–24, '+n(all.stock)+' had usable finished goods inputs. Of these, '+n(all.stock_op)+' also had the Q3 operating margin comparison. In manufacturing, '+n(mfg.stock_op_rpo)+' of '+n(mfg.stock_op)+' such cases had both September tags, across '+n(mfg.stock_op_rpo_issuers)+' issuers.',
        'מתוך '+n(all.attempts)+' שנות חברה בשנים 2020–2024 נמצאו נתוני תוצרת גמורה מתאימים ב־'+n(all.stock)+' מקרים. ב־'+n(all.stock_op)+' מהם הייתה גם השוואה לשיעור הרווח התפעולי ברבעון השלישי. בתעשייה קיימים שני התיוגים בספטמבר ב־'+n(mfg.stock_op_rpo)+' מתוך '+n(mfg.stock_op)+' מקרים כאלה, אצל '+n(mfg.stock_op_rpo_issuers)+' חברות.'))+
      p(t('The extra field is optional. A missing tag leaves this check open. These counts describe available inputs and carry no new grades.',
        'השדה הנוסף אינו תנאי לתחזית. היעדר תיוג משאיר את השאלה פתוחה. הספירה מודדת זמינות נתונים בלבד, ללא תוצאות חדשות.')))+
    '</section></div>'+
    '<h2 class="break">'+t('What Cycle 14 found','מה מצאנו בסבב 14')+'</h2>'+
    '<div class="columns"><section class="box column"><h2>'+t('Recurring costs','הוצאות חוזרות')+'</h2>'+
    p(t('Three beverage companies supplied 15 comparisons. We used the first annual release to estimate the next year’s reported diluted earnings per share. That year had already begun.',
      'שלוש חברות משקאות סיפקו 15 השוואות. לפי הפרסום השנתי הראשון אמדנו את הרווח המדולל למניה שידווח בשנה העוקבת. שנה זו כבר החלה בעת הפרסום.'))+
    '<figure><h3>'+t('Mean absolute error','ממוצע הטעות המוחלטת')+'</h3>'+
    '<div class="chart">'+[
      [t('Repeat adjusted earnings','חזרה על הרווח המתואם'),40.2],
      [t('Restore restructuring and productivity items','החזרת סעיפי ארגון מחדש והתייעלות'),33.8],
      [t('Restore all recurring adjustments','החזרת כל ההתאמות החוזרות'),46.0],
    ].map(([name,value])=>'<div class="bar"><span>'+name+'</span>'+b(value.toFixed(1)+'¢')+track(value,50)+'</div>').join('')+
    '</div><figcaption>'+t('US cents per diluted share, on a scale from 0 to 50. Smaller errors are better.',
      'בסנטים אמריקאיים למניה בדילול מלא, בסולם שבין 0 ל־50. טעות קטנה עדיפה.')+'</figcaption></figure>'+
    metric('4 / 5',t('declines missed by the narrower rule. It predicted a rise in three cases and no change in one.',
      'ירידות שהבדיקה המצומצמת החמיצה. בשלושה מקרים היא חזתה עלייה ובאחד יציבות.'))+
    p(t('For the next study, subtract the latest signed restructuring and productivity adjustment from adjusted earnings only if it has the same nonzero sign in two consecutive annual releases. Keep gains as well as costs. Require matching tax, share and reporting bases.',
      'במחקר הבא נפחית מהרווח המתואם את ההתאמה האחרונה בגין ארגון מחדש והתייעלות, לפי סימנה, רק אם בשני פרסומים שנתיים רצופים היה לה אותו סימן וערכה היה שונה מאפס. נכלול גם רווחים וגם עלויות ונדרוש בסיס אחיד למיסוי, למניות ולדיווח.'))+
    '</section><section class="box column"><h2>'+t('Finished goods','מלאי תוצרת גמורה')+'</h2>'+
    p(t('Could a decline in finished goods relative to sales predict a rise in the company’s operating margin? Count correct directions on the same cases for each period.',
      'האם ירידה ביחס בין מלאי תוצרת גמורה למכירות מסייעת לחזות עלייה בשיעור הרווח התפעולי של החברה? בכל תקופה משווים תחזיות נכונות על אותם מקרים.'))+
    table(t('Correct directions by period','תחזיות כיוון נכונות לפי תקופה'),
      [t('Period','תקופה'),t('Inventory','מלאי'),t('Comparison','ייחוס')],
      [[t('Following Q1','רבעון ראשון עוקב'),b('99 / 201'),b('106 / 201')],
       [t('Following full year','שנה עוקבת מלאה'),b('86 / 165'),b('75 / 165')]])+
    note(t('Compare Q1 with a repeat of the Q3 change and the full year with a repeat of the last annual change. Only 165 of the 509 annual cases with controls and an outcome also had the inventory signal.',
      'ברבעון הראשון משווים לחזרה על השינוי ברבעון השלישי. בשנה מלאה משווים לחזרה על השינוי השנתי האחרון. רק ל־165 מתוך 509 המקרים השנתיים שהיו בהם נתוני ייחוס ותוצאה היה גם נתון מלאי מתאים.'))+
    metric('13 / 35',t('correct with inventory for the 2021 group, against 17 for the annual comparison. Manufacturing accounted for all 11 extra hits across the annual sample.',
      'תחזיות נכונות לפי המלאי בקבוצת 2021, לעומת 17 לפי הייחוס השנתי. כל 11 ההצלחות הנוספות במדגם השנתי הגיעו מענפי התעשייה.'))+
    p(t('Check whether customers have committed to taking delivery, when they can cancel and who owns the stock. Separate changes in prices, quantities, acquisitions and write-downs. Keep the annual and quarterly questions separate.',
      'יש לבדוק אילו לקוחות התחייבו לקבל את המשלוח, מתי יוכלו לבטל ולמי שייך המלאי. חשוב להפריד בין השפעת המחיר, הכמות, הרכישות וירידות הערך. את התחזית השנתית והרבעונית נבדוק בנפרד.'))+
    '</section></div>'+
    verdict(t('Both studies concern the company’s own results. The annual v6 model compares sales growth and net margins against peers. Neither of these two studies qualifies as a test of that model.',
      'שתי הבדיקות עוסקות בביצועי החברה עצמה. המודל השנתי '+b('v6')+' משווה את הצמיחה במכירות ואת שיעור הרווח הנקי מול חברות דומות. הבדיקות האלו אינן יכולות לאמת את המודל.'));
}

function choices(id,label,options,current){
  return '<label for="'+id+'">'+esc(label)+'<select id="'+id+'">'+options.map(([k,v])=>
    '<option value="'+esc(k)+'" '+(String(k)===String(current)?'selected':'')+'>'+esc(v)+'</option>'
  ).join('')+'</select></label>';
}

const plan = { method:'q1', q1:81/201*100, eps:20 };
function methods(){
  return [
    ['q1',t('Q1 margin direction','כיוון הרווחיות ברבעון הראשון')],
    ['eps',t('Earnings per share','רווח למניה')]
  ];
}
const available = () => data.power.filter(r=>r.method===plan.method);
const reference = spread => Math.abs(spread-81/201*100)<.0001;
function spreadSelect(){
  const eps=plan.method==='eps';
  const spreads=[...new Set(available().map(r=>Number(r.spread)))].sort((a,b)=>a-b);
  const values=spreads.map(x=>[x,eps ? x+'¢' : reference(x) ? '40.30% (81 / 201)' : x+'%']);
  return choices('spread',eps ? t('Standard deviation of error differences','סטיית תקן של הפרשי הטעויות') :
    t('Cases with one method correct','מקרים שבהם רק שיטה אחת צדקה'),values,
    spreads.find(x=>Math.abs(x-plan[plan.method])<.0001));
}
function results(){
  const eps=plan.method==='eps';
  const spread=plan[plan.method];
  const rows=available().filter(r=>Math.abs(spread-r.spread)<.0001).sort((a,b)=>a.effect-b.effect);
  const max=Math.max(...rows.map(r=>Number(r.pairs)));
  const unit=eps ? t('Reduction in error (¢)','ירידה בטעות (סנט)') : t('Accuracy gain (points)','שיפור בדיוק (נקודות אחוז)');
  const first=eps ? t('US cents per diluted share. The spread describes variation in the paired differences in absolute error. None of these reductions has been established as economically meaningful.',
    'בסנטים אמריקאיים למניה בדילול מלא. סטיית התקן מתייחסת להפרשים בין הטעויות המוחלטות בכל זוג. טרם נקבע לאיזו ירידה יש משמעות כלכלית.') :
    t('Each gain is in percentage points. A two-point gain falls short of the three-point research minimum. When both methods are wrong, the pair adds no difference even if the forecasts disagree.',
    'השיפור נמדד בנקודות אחוז. שתי נקודות נמוכות מסף המחקר של שלוש נקודות. אם שתי השיטות שגו, ההפרש ביניהן הוא אפס גם אם תחזיותיהן שונות.');
  return '<div role="status" class="visually-hidden">'+
    t('Required pairs per review, from smallest to largest gain. ','מספר הזוגות הדרוש בכל בדיקה, מהשיפור הקטן לגדול. ')+
    rows.map(r=>count(r.pairs)).join(' · ')+'</div>'+
    helper(t('The last two columns count attempts for one review and for both. Each review needs the number of pairs shown.',
      'שתי העמודות האחרונות מציגות את מספר הניסיונות לבדיקה אחת ולשתיהן. מספר הזוגות נדרש לכל בדיקה בנפרד.'))+
    table(t('Hypothetical sample requirements','גודל מדגם בתרחישים משוערים'),
      [heading(unit,eps?t('Gain (¢)','שיפור (סנט)'):t('Gain (pts)','שיפור (נק׳)')),
       heading(t('Pairs per review','זוגות לבדיקה אחת'),t('Pairs','זוגות')),
       heading(t('Attempts per review','ניסיונות לבדיקה אחת'),t('One review','בדיקה אחת')),
       heading(t('Attempts for both reviews','ניסיונות לשתי הבדיקות'),t('Both reviews','שתי בדיקות'))],
      rows.map(r=>[n(r.effect),n(r.pairs)+track(r.pairs,max),n(r.attempts80),n(r.both80)]),'plan')+
    note(t('Bars start at zero and show required pairs within the selected scenario. The longest bar represents ',
      'העמודות מתחילות באפס ומציגות את מספר הזוגות הדרוש בתרחיש שנבחר. העמודה הארוכה מייצגת ')+n(max)+t(' pairs.',' זוגות.'))+
    p(first)+
    (eps ? '' : note(t('In the 201 earlier cases, inventory alone was correct 37 times and Q3 alone was correct 44 times. This supplies the 40.30% illustration. It does not establish the rate in a new sample.',
      'מתוך 201 מקרים קודמים, רק המלאי צדק 37 פעמים ורק הרבעון השלישי צדק 44 פעמים. מכאן נלקח התרחיש של 40.30%. שיעור זה במדגם חדש אינו ידוע.')));
}

function capacity(){
  const us={
    q3:t('Third quarter','רבעון שלישי'),
    q3_repeat:t('Third quarter in consecutive years','רבעון שלישי בשנים רצופות'),
    fy:t('Annual report','דוח שנתי'),
    fy_repeat:t('Consecutive annual reports','דוחות שנתיים רצופים'),
    q3_fy:t('Third quarter and prior annual report','רבעון שלישי ודוח שנתי קודם')
  };
  const il={
    il_inc:t('Incorporated in Israel','התאגדות בישראל'),
    il_address:t('Business address in Israel','כתובת עסקית בישראל'),
    il_repeat:t('Incorporated in Israel, consecutive years','התאגדות בישראל, שנים רצופות')
  };
  const comparison = (label,group) => table(label,[
    heading(t('Filing pattern','סוג הדיווח'),t('Filings','דוחות')),
    heading(t('Initial issuers','חברות לפני סינון'),t('Start','לפני')),
    heading(t('Remaining issuers','חברות שנותרו'),t('Left','אחרי')),
    heading(t('Of which manufacturing','מהן בתעשייה'),t('Mfg.','ייצור')),
    heading(t('Remaining company years','שנות חברה שנותרו'),t('Years','שנים'))
  ],Object.entries(group).map(([stage,name])=>{
    const {raw,protected:r}=data.screens[stage];
    return [name,n(raw.issuers),n(r.issuers),n(r.manufacturers),n(r.rows)];
  }),'screen');
  return '<h2 class="break">'+t('How many issuers remain after exclusions?','כמה חברות נותרו אחרי הסינון?')+'</h2>'+
    p(t('In the 2012–25 historical SEC archive, we counted distinct issuer identifiers that met the form, timing and industry rules. Then we excluded earlier studies, previously screened companies, reserved names and identified case studies. Even a previous check of the filing index alone could exclude a company.',
      'בארכיון הדיווחים ההיסטורי של הרשות האמריקאית לניירות ערך ספרנו את מזהי החברות שעמדו בתנאי הטופס, המועד והענף בשנים 2012–2025. אחר כך הסרנו חברות ממחקרים ומסינונים קודמים, מהמאגר השמור וממקרי המבחן המזוהים. גם בדיקה קודמת של אינדקס הדיווחים בלבד יכלה לפסול חברה.'))+
    note(t('A company can contribute several years. Each row counts its issuer identifier once. Rows overlap. The archive begins in Q3 2011. Consecutive Q3 pairs start in 2012 and consecutive annual pairs in 2013.',
      'חברה אחת יכולה לתרום כמה שנים. בכל שורה סופרים את המזהה שלה פעם אחת. קיימת חפיפה בין השורות. הארכיון מתחיל ברבעון השלישי של 2011. זוגות של רבעונים שלישיים מתחילים ב־2012 וזוגות של דוחות שנתיים ב־2013.'))+
    '<h3 class="break">'+t('Israel · Annual filings on Form 20-F','ישראל · דיווח שנתי בטופס '+b('20-F'))+'</h3>'+
    p(t('For December year ends filed by the following 30 June, 107 Israeli-incorporated issuers had consecutive reports. Ten remained after exclusions, eight in manufacturing. These records do not cover every company listed in Tel Aviv.',
      'מבין החברות שהתאגדו בישראל, 107 הגישו דוחות רצופים לשנים שהסתיימו בדצמבר עד סוף יוני בשנה העוקבת. אחרי הסינון נותרו עשר חברות, מהן שמונה בתעשייה. הנתונים אינם מכסים את כלל החברות הנסחרות בתל אביב.'))+
    helper(t('Both tables show initial and remaining issuers, manufacturers among those left, and remaining company years.',
      'שתי הטבלאות מציגות חברות לפני הסינון ואחריו, חברות תעשייה מתוך אלה שנותרו ושנות חברה שנותרו.'))+
    comparison(t('Israeli companies filing with the SEC','חברות ישראליות המדווחות בארה״ב'),il)+
    note(t('An Israeli business address and Israeli incorporation describe different groups. These annual reports alone establish neither quarterly coverage nor comparable accounting.',
      'כתובת עסקית בישראל והתאגדות בישראל מגדירות קבוצות שונות. דוחות שנתיים אלה לבדם אינם מבססים כיסוי רבעוני או התאמה חשבונאית.'))+
    '<h3 class="break">'+t('US forms · 10-Q and 10-K','טפסים אמריקאיים · '+b('10-Q')+' ו־'+b('10-K'))+'</h3>'+
    p(t('We required a 30 September quarter filed by 12 December or a prior 31 December year end filed by 30 June. We checked both filings separately for consecutive years.',
      'דרשנו דוח לרבעון שהסתיים בסוף ספטמבר והוגש עד 12 בדצמבר או דוח לשנה שהסתיימה בדצמבר הקודם והוגש עד סוף יוני. בשנים רצופות בדקנו כל דוח בנפרד.'))+
    comparison(t('US annual and quarterly reports','דוחות שנתיים ורבעוניים בארה״ב'),us)+
    note(t('The manufacturing count uses the industry code at the later date. Common ownership can reduce independence. Annual filings do not establish that the first earnings release reconciled adjusted profits, and a Q3 filing may omit comparable finished goods. This screen applies only to this archive.',
      'סיווג התעשייה נשען על קוד הענף במועד המאוחר. שליטה משותפת עשויה להקטין את מספר העסקים העצמאיים. קיום דוח שנתי אינו מבטיח שהפרסום הראשון פירט את ההתאמות לרווח. גם דוח לרבעון השלישי עשוי שלא לכלול נתוני תוצרת גמורה בני השוואה. הסינון מתייחס רק לארכיון הזה.'));
}

function planning(){
  return title(t('How large a study would we need?','מה גודל המדגם הדרוש?'),
    t('Each pair compares two methods on the same business and period. Explore how the required number of independent pairs changes with the assumptions. The figures below are planning estimates.',
      'כל זוג משווה שתי שיטות עבור אותה חברה ואותה תקופה. שינוי ההנחות משפיע על מספר הזוגות הבלתי תלויים הדרוש. הנתונים הבאים הם אומדנים לתכנון המחקר.'))+
    '<section class="box"><h2>'+t('Sample size scenarios','תרחישים לגודל המדגם')+'</h2>'+
    p(t('We assume 80% power to detect a difference from zero at a two-sided 2.5% significance level. Separately, we assume 80% of attempts yield a usable pair. The second review requires a different set of companies.',
      'החישוב מניח עוצמה סטטיסטית של 80% לזיהוי הבדל מאפס במבחן דו־צדדי ברמת מובהקות של 2.5%. בהנחה נפרדת, 80% מהניסיונות יניבו זוג שימושי. הבדיקה השנייה מחייבת קבוצת חברות אחרת.'))+
    '<div class="tools">'+choices('method',t('Study','מחקר'),methods(),plan.method)+'<div id="variation">'+spreadSelect()+'</div></div>'+
    '<div id="results">'+results()+'</div></section>'+
    verdict(t('Power to detect a difference is only one condition. Shared industry and year effects can weaken the evidence. Meeting the minimum gain and all other checks is harder.',
      'עוצמה סטטיסטית לזיהוי הבדל היא רק תנאי אחד. השפעות משותפות לשנה או לענף עלולות להחליש את הממצאים. קשה יותר לעמוד בשיפור המזערי ובכל יתר הבדיקות.'))+
    disclosure('warnings',t('How many declines would we need?','כמה מקרי ירידה נצטרך?'),
      p(t('Suppose only one method catches the decline in 25% of declining cases. Testing a five-point gain in detection would take about '+n(data.decline.independent_declines)+' independent declines per review. If 20% of usable cases decline and 80% of attempts are usable, this means '+n(data.decline.attempted80)+' attempts per review. Both rates are illustrative.',
        'נניח שברבע ממקרי הירידה רק שיטה אחת מזהה את הירידה. כדי לבדוק שיפור של חמש נקודות אחוז בזיהוי נצטרך כ־'+n(data.decline.independent_declines)+' מקרי ירידה בלתי תלויים בכל בדיקה. אם ב־20% מהמקרים השימושיים יש ירידה ו־80% מהניסיונות שימושיים, נצטרך '+n(data.decline.attempted80)+' ניסיונות בכל בדיקה. שני השיעורים להמחשה בלבד.')))+
    capacity();
}

function protocol(){
  return title(t('What would justify another study?','מה יצדיק מחקר נוסף?'),
    t('First establish whether enough comparable businesses exist and who can keep the results independent. Keep the existing forecasts separate from any new comparison.',
      'ראשית יש לברר אם קיימות די חברות בנות השוואה ומי יכול לשמור על עצמאות הבדיקה. יש להפריד את התחזיות הקיימות מכל השוואה חדשה.'))+
    '<section class="box"><h2>'+t('How to protect the evidence','איך לשמור על אמינות הנתונים')+'</h2>'+
    list([
      t('Choose company groups before seeing outcomes. Include acquisitions, failures, delistings and missing filings. Record every attempt. Separate companies with common ownership and links to earlier samples.',
        'בוחרים קבוצות של חברות לפני חשיפת התוצאות. מתעדים כל ניסיון, לרבות רכישות, כישלונות, מחיקות ממסחר ודוחות חסרים. בודקים קשרי שליטה וחפיפה למדגמים קודמים.'),
      t('Set a meaningful reduction in earnings error in advance. Estimate variability without exposing which method won. Record the error, missed declines, false warnings and forecasts in the opposite direction.',
        'קובעים מראש מהי ירידה משמעותית בטעות בחיזוי הרווח. אומדים את השונות בלי לחשוף איזו שיטה הובילה. מתעדים את הטעות, הירידות שהוחמצו, התרעות שווא ותחזיות בכיוון הפוך.'),
      t('Have an independent custodian sign and hold the dated methods, sources and forecasts. A separate reviewer checks the original statements without seeing predictions. Resolve conflicts or leave cases ungraded.',
        'גורם בלתי תלוי יחתום על השיטות, המקורות והתחזיות בצירוף תאריך וישמור אותם. גורם נפרד יבדוק את הדוחות המקוריים בלי לראות את התחזיות. אם לא ניתן ליישב סתירה משאירים את המקרה ללא ציון.'),
      t('After the fixed window closes, an independent grader joins the results. Check coverage, industries, years and severe errors. Repeat the study on independent groups over several periods.',
        'רק לאחר סיום חלון הזמן שנקבע מראש, בודק עצמאי יתאים את התוצאות לתחזיות. בודקים את הכיסוי, הענפים, השנים והטעויות החמורות. חוזרים על המחקר בקבוצות עצמאיות לאורך כמה תקופות.')
    ])+'</section>'+
    '<h2 class="break">'+t('What stays in place','מה נשאר ללא שינוי')+'</h2>'+
    p(t('The 409 earlier forecasts and 1,702 later ones retain their original rules. For the groups whose annual evidence window opens on '+b('01/01/2027')+', preserve the first fiscal 2026 originals. The Q1 2027 window runs from '+b('01/04/2027')+' through '+b('30/06/2027')+'.',
      'כללי הבדיקה של 409 התחזיות המוקדמות ושל 1,702 התחזיות הנוספות נשמרו. עבור הקבוצות שחלון הדיווח השנתי שלהן נפתח ב־'+b('01/01/2027')+' יש לשמור את הדוחות המקוריים הראשונים לשנת הכספים 2026. חלון הרבעון הראשון של 2027 הוא מ־'+b('01/04/2027')+' ועד '+b('30/06/2027')+'.'))+
    p(t('Annual v6 still requires at least 30 eligible outcomes, at least 75% correct and a lower 95% Wilson confidence bound of at least 75%. Simulations, case studies and company-only tests add no eligible outcomes.',
      'לצורך אימות המודל השנתי '+b('v6')+' נדרשות לפחות 30 תוצאות כשירות, שיעור הצלחה של 75% לפחות וגבול תחתון של 75% לפחות ברווח סמך של 95% לפי וילסון. הדמיות, מקרי מבחן ובדיקות של חברה בפני עצמה אינם מוסיפים תוצאות כשירות.'))+
    verdict(t('No new forecasts, monitoring or automatic adjustments were activated. Changing the model would require credible independent results and approval.',
      'לא הופעלו תחזיות חדשות, מעקב או התאמות אוטומטיות. שינוי המודל ידרוש תוצאות עצמאיות אמינות ואישור.'));
}

const pages = {investors,evidence,planning,protocol};
function labels(){
  return {
    investors:t('Investors','משקיעים'),
    evidence:t('Company tests','בדיקות בחברות'),
    planning:t('Sample size','גודל המדגם'),
    protocol:t('Next steps','הצעדים הבאים')
  };
}
function render(){
  document.querySelectorAll('details').forEach(x=>openSections.set(x.id,x.open));
  const page=Object.hasOwn(pages,location.hash.slice(1))?location.hash.slice(1):'investors';
  const next=Object.keys(pages);
  const index=next.indexOf(page),names=labels();
  document.documentElement.lang=t('en','he');
  document.documentElement.dir=t('ltr','rtl');
  byId('brand').textContent=t('Company Outlook · Cycle 15','תחזית לחברה · סבב 15');
  byId('stamp').innerHTML=b('15/12/2026')+' · '+t('Research review','סקירת מחקר');
  byId('language').textContent=t('עברית','English');
  byId('language').lang=t('he','en');
  document.title=byId('brand').textContent+' · '+names[page];
  byId('nav').setAttribute('aria-label',t('Report sections','פרקי הדוח'));
  byId('nav').innerHTML=next.map(k=>'<a href="#'+k+'" '+(k===page?'aria-current="page"':'')+'>'+names[k]+'</a>').join('');
  const prev=next[index-1],following=next[index+1];
  const links='<div class="next">'+(prev?link(prev,names[prev]):'<span></span>')+
    (following?link(following,names[following]):link(next[0],names[next[0]]))+'</div>';
  byId('content').innerHTML=pages[page]()+links;
  byId('content').dataset.view=page;
  byId('foot').innerHTML=p(t('Local research · F-011 and F-012 · The report works offline. Source links require an internet connection.',
    'מחקר מקומי · '+b('F-011')+' ו־'+b('F-012')+' · אפשר לקרוא את הדוח ללא חיבור לאינטרנט. פתיחת המקורות דורשת חיבור.'));
  if(page!==current) {
    window.scrollTo(0,0);
    if(current)byId('content').focus({preventScroll:true});
  }
  current=page;
}

byId('language').addEventListener('click',()=>{
  he=!he;
  const url=new URL(location.href);
  url.searchParams.set('lang',t('en','he'));
  try { history.replaceState(null,'',url); } catch { /* Some browsers restrict file URLs. */ }
  render();
});
byId('content').addEventListener('change',e=>{
  if(e.target.id==='method'){
    plan.method=e.target.value;
    byId('variation').innerHTML=spreadSelect();
  } else if(e.target.id==='spread'){
    plan[plan.method]=Number(e.target.value);
  } else return;
  byId('results').innerHTML=results();
});
window.addEventListener('hashchange',render);
window.addEventListener('beforeprint',()=>{
  document.querySelectorAll('details').forEach(x=>{openSections.set(x.id,x.open); x.open=true;});
});
window.addEventListener('afterprint',()=>{
  document.querySelectorAll('details').forEach(x=>x.open=openSections.get(x.id));
});
render();
