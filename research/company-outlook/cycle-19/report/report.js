'use strict';
// Load only the requested detail tables. No external scripts or requests.
const $ = s => document.querySelector(s);
const D = JSON.parse($('#data').textContent);
$('#data').remove();
for (const key of Object.keys(D.tables)) {
  Object.defineProperty(D,key,{configurable:true,get(){
    const [fields,...rows] = D.tables[key];
    const value = rows.map(r => Object.fromEntries(fields.map((k,i)=>[k,r[i]])));
    delete D.tables[key];
    Object.defineProperty(D,key,{value});
    return value;
  }});
}
const key = r => r.cik+'-'+r.year;
const index = rows => new Map(rows.map(r=>[key(r),r]));
const base = index(D.core);
const ledger = D.ledger.map(r=>({...base.get(key(r)),...r}));
const all = [...D.methods,...D.bench];
const url = new URL(location.href);
let he = url.searchParams.get('lang')==='he';
const t = (en,il)=>he?il:en;
const esc = x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const bdi = x=>`<bdi dir="ltr">${esc(x)}</bdi>`;
const date = d=>!d?'—':bdi(d.slice(0,10).split('-').reverse().join('/'));
const stamp = d=>!d?'—': date(d)+(d.includes('T')?' '+bdi(d.slice(11,19)+' UTC'):'');
const has = n=>n!=='' && n!=null && Number.isFinite(+n);
const number = (n,d=1,unit='')=>has(n)?bdi((+n).toLocaleString('en-US',{minimumFractionDigits:d, maximumFractionDigits:d})+unit):'—';
const pct = n=>number(n,1,'%');
const rate = (a,b)=> +b?pct(100*a/b):'—';
const range = (a,b)=>has(a)&&has(b)?bdi((+a).toFixed(1)+' … '+(+b).toFixed(1)):'—';
const link=(url,label)=> /^(https:\/\/|\.\.\/)/.test(url||'')?`<a target="_blank" rel="noopener noreferrer" href="${esc(url)}">${label} <span aria-hidden="true">↗</span></a>`:label;
const pill=(label,c='')=>`<span class="pill ${c}">${label}</span>`;
const button=(id,label,cls='')=>`<button class="${cls}" data-do="${id}" type="button">${label}</button>`;
const more=(label,body,open=false)=>`<details ${open?'open':''}><summary>${label}</summary>${body}</details>`;
const grid=(...items)=>`<div class="grid">${items.join('')}</div>`;
const box=(title,body,cls='')=>`<section class="box ${cls}"><h2>${title}</h2>${body}</section>`;
const note=x=>`<p class="note">${x}</p>`;
const intro=(title,body)=>`<h1>${title}</h1><p class="lead">${body}</p>`;
const cell = v=> v===''||v==null?'—':v;
const table=(label,head,rows)=>`<div class="scroll" role="group" tabindex="0" aria-label="${esc(label)}"><table>
<caption class="sr">${esc(label)}</caption><thead><tr>${head.map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead>
<tbody>${rows.map(row=>`<tr><th scope="row">${cell(row[0])}</th>${row.slice(1).map(c=>`<td>${cell(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
const tabs=()=>({
 summary:t('Findings','ממצאים'),compare:t('Comparisons','השוואות'),factors:t('Factors','גורמים'),
 explorer:t('Predictions','תחזיות'),cases:t('Investigations','תחקירים'),australia:t('Australia','אוסטרליה'),
 returns:t('Returns','תשואות'),growth:t('Quality & growth','איכות וצמיחה'),limits:t('Decisions','החלטות')
});
const names=()=>({
 v6:t('v6 · negative','v6 · שלילי'),v7:t('v7 · negative','v7 · שלילי'),
 early:t('Cycle 17','מחזור 17'),stream:t('Cycle 18','מחזור 18'),
 q3own:t('Latest quarter','רבעון אחרון'),nineown:t('Nine months','תשעה חודשים'),
 annual:t('Prior year','שנה קודמת'),frequency:t('Historical frequency','שכיחות היסטורית'),
 sectorcall:t('Sector median','חציון ענפי'),always:t('Always warn','התרעה תמיד'),
 never:t('Never warn','ללא התרעות'),both:t('Quarter or v6','רבעון או v6'),
 fixed:t('Fixed overhead','הוצאות קבועות'),q3:t('Q3','רבעון 3'),nine:t('Nine months','תשעה חודשים'),
 persistence:t('Persistence','המשכיות'),neutral:t('Neutral','ניטרלי'),flat:t('No change','ללא שינוי'),
 trend:t('Cycle 17 trend','מגמת מחזור 17'),op_last:t('Prior year','שנה קודמת'),op_both:t('Two years','שנתיים'),
 fcf_last:t('Prior year','שנה קודמת'),fcf_both:t('Two years','שנתיים')
});
const factor=k=>D.factors[k]?.[t('en','he')];
const name=k=>factor(k)?.name||names()[k]||k;
const choices=arr=>Object.fromEntries(arr.map(k=>[k,name(k)]));
const horizons=()=>({
 future:t('Next full year','השנה המלאה הבאה'),q1:t('Next Q1','הרבעון הראשון הבא'),
 current:t('Year in progress','השנה הנוכחית'),long:t('Second full year','השנה המלאה השנייה')
});
const periods=()=>({
 future:t('Next year vs the year in progress. Neither annual result was public at the decision.','השנה הבאה מול השנה הנוכחית. שתי התוצאות השנתיות טרם פורסמו במועד ההחלטה.'),
 q1:t('The first wholly future quarter vs Q1 a year earlier.','הרבעון הראשון שכולו בעתיד מול הרבעון המקביל אשתקד.'),
 current:t('Nine months already public. The separate Q4 test infers the remaining quarter from comparable annual and interim filings.','תשעה חודשים כבר פורסמו. בבדיקה נפרדת הרבעון הרביעי נגזר מהדוחות השנתיים ומדוחות הביניים בני ההשוואה.'),
 long:t('Second full year vs the first. This is a single annual change.','השנה המלאה השנייה מול הראשונה. השינוי מתייחס לשנה אחת.')
});
const resetFilters=()=>({eh:'future',em:'wrate',ey:'',es:'',eg:'',ec:'',eo:'',eb:'',escope:'',ef:'',query:'',epage:0});
const S={...resetFilters(),h:'future',m:'wrate',ref:'q3own',panel:'pair',fm:'wrate',fb:'both',fallback:'0',axis:'year',
 story:'severe',au:'direct',am:'write',scope:'all',decline:'all',gm:'wrate',gh:'future',gt:'opmargin',gp:'q3+annual+trend+flat'};
const select=(k,label,opts,cls='')=>`<label class="${cls}">${label}<span class="selectWrap"><select id="${k}">${Object.entries(opts).map(([value,text])=>`<option value="${esc(value)}" ${S[k]===value?'selected':''}>${esc(text)}</option>`).join('')}</select><span aria-hidden="true">${esc(opts[S[k]])}</span></span></label>`;
const controls=(...items)=>`<div class="controls">${items.join('')}</div>`;
const list=items=>`<ul>${items.map(x=>`<li>${x}</li>`).join('')}</ul>`;
const stat=(n,label)=>`<div><strong>${n}</strong><span>${label}</span></div>`;
const stats=(...items)=>`<div class="stats">${items.join('')}</div>`;
const title=()=>t('Company Outlook · Cycle 19','תחזית לחברה · מחזור 19');
const annual=ledger.filter(r=>r.horizon==='future');
const quiet=r=>r.q3own==='0' && r.v6==='0';
const warn=v=>v==='1'?pill(t('Warn','התרעה'),'red'):v==='0'?pill(t('Quiet','ללא התרעה'),'blue'):pill(t('Abstain','נמנע'));
const eventLabel=(event,severe)=>!event?pill(t('Unknown','לא ידוע')):severe==='1'?pill(t('Profit to loss','מעבר להפסד'),'red'):event==='1'?pill(t('Decline','שחיקה'),'amber'):pill(t('No event','אין אירוע'),'blue');
const actionLink=(page,text)=>`<a class="action" href="#${page}">${text}<span aria-hidden="true">${t('→','←')}</span></a>`;
const page=()=>Object.hasOwn(tabs(),location.hash.slice(1))?location.hash.slice(1):'summary';

function hitEvidence(){
 const rows=D.us_checks.filter(r=>r.decline==='1'&&r.net_pct);
 return more(t('Could the six additional declines be explained by credit costs?','האם עלויות האשראי מסבירות את שש השחיקות הנוספות?'),
 note(t('All six still declined after adding back both years’ provisions. The gap is extra operating profit in USD millions needed at actual sales to avoid crossing the threshold. This retrospective test cannot establish causation.','בכל ששת המקרים נותרה שחיקה גם לאחר הוספת ההפרשות בשתי השנים בחזרה לרווח. הפער הוא הרווח התפעולי הנוסף במיליוני דולר שנדרש במכירות בפועל כדי להימנע מחציית הסף. אין בבדיקה בדיעבד הוכחה לסיבתיות.'))+
 table(t('Credit costs','עלויות אשראי'),[t('Company','חברה'),t('Q3 filing','דוח רבעון 3'),t('Annual filing','דוח שנתי'),t('Gap · USD m','פער · מיליוני דולר'),t('Reported Δ points','שינוי מדווח בנק׳ אחוז'),t('Δ before provisions','שינוי לפני הפרשות')],rows.map(r=>[bdi(r.issuer),link(r.source,date(r.filed)),link(r.target,date(r.published)),number(r.shortfall_to_avoid_event_usd_m,3),number(r.actual_margin_change_pp,2),number(r.margin_change_before_both_provisions_pp,2)])));
}
function summary(){
 const a=annual.filter(r=>quiet(r)&&r.actual), severe=a.filter(r=>r.severe==='1').length;
 const declines=a.filter(r=>r.actual==='1').length, n=a.length;
 const tile=Array.from({length:n},(_,i)=>`<i class="${i<severe?'loss':i<declines?'fall':''}"></i>`).join('');
 const keyItem=(cls,q,label)=>`<li><i class="${cls}"></i><strong>${q}</strong> ${label}</li>`;
 return `<section class="hero"><div>
 <span class="verdict">${t('75% reliability goal unmet','יעד האמינות של 75% לא הושג')}</span>
 <h1>${t('Both signals missed 13 moves from profit to loss.','שני המדדים החמיצו 13 מעברים מרווח להפסד.')}</h1>
 <p>${t('Twelve had no usable write-off ratio. The only company with one, Beasley, showed no warning. Review earlier quarters and customer orders. Keep every new rule out of production.','ב־12 מקרים חסר יחס מחיקות למכירות שניתן לבדוק. רק בביזלי היה נתון זמין והוא לא התריע. בדקו רבעונים קודמים והזמנות לקוחות. אין לאמץ כלל חדש במערכת.')}</p>
 <div class="links">${actionLink('cases',t('Investigate the 13','לתחקירי 13 המקרים'))}${button('quiet',t('Inspect all 237','לכל 237 ההחלטות'),'ghost')}</div>
 </div><figure>
 <figcaption>${t('237 graded decisions with no warning from v6 or the latest quarter','237 החלטות עם תוצאה ידועה וללא התרעה מרבעון 3 או מ־v6')}</figcaption>
 <div class="matrix" aria-hidden="true">${tile}</div>
 <ul class="legend">${keyItem('loss',severe,t('Profit to loss','מעבר להפסד'))}${keyItem('fall',declines-severe,t('Other declines','שחיקות אחרות'))}${keyItem('',n-declines,t('No event','ללא אירוע'))}</ul>
 <small>${t('Each mark is one decision. Another 23 outcomes remain unknown.','כל סימן מציין החלטה אחת. התוצאה של 23 החלטות נוספות אינה ידועה.')}</small>
 </figure></section>
 <p class="definition">${t('A decline means next year’s consolidated operating margin fell by more than 0.5 percentage points. A severe case also went from positive operating profit to a loss.','שחיקה היא ירידה של יותר מחצי נקודת אחוז בשיעור הרווח התפעולי המאוחד בשנה הבאה. במקרה חמור החברה גם עברה מרווח תפעולי להפסד.')}</p>
 ${grid(box(t('What would another review find?','מה מגלה בדיקה נוספת?'),silentChart(['wrate','arload','absorption','salesdown','sectorcall'])+
 note(t('Among the same 237 decisions. The available evidence varies. Each row stands alone.','מתוך אותן 237 החלטות. זמינות המידע משתנה. כל שורה היא בדיקה נפרדת.'))+actionLink('factors',t('Test the trade-offs','לבדיקת המחיר והתועלת'))),
 box(t('Did rising write-offs help?','האם עלייה בשיעור המחיקות הועילה?'),stats(stat(bdi('6 / 10'),t('Declines with warning','שחיקות עם התרעה')),stat(bdi('6 / 10'),t('Declines without warning','שחיקות ללא התרעה')))+
 `<p>${t('Among the 237, only 20 had usable write-off ratios. The other 217 included 86 declines. A simple sector warning caught eight of the 13 severe cases but added 48 false alarms.','רק ב־20 מתוך 237 ההחלטות היו יחסי מחיקות זמינים. ב־217 הנותרות היו 86 שחיקות. המדד הענפי הפשוט זיהה שמונה מ־13 המקרים החמורים והוסיף 48 התרעות שווא.')}</p>`+
 hitEvidence()+actionLink('returns',t('Would cash have won?','האם מזומן היה עדיף?'))))}
 ${box(t('The same 665 US decisions','אותן 665 החלטות בארה״ב'),
 note(t('781 attempts in 2020–2024. Of 667 known outcomes, two lack a latest-quarter call. The remaining 665 include 262 declines and 53 severe cases. v6 supplies a negative peer classification only.','781 ניסיונות בשנים 2020–2024. מתוך 667 תוצאות ידועות, בשניים חסר חיווי מהרבעון האחרון. ב־665 הנותרים היו 262 שחיקות ו־53 מקרים חמורים. ב־v6 נשען המבחן על סיווג שלילי ביחס לעמיתים.'))+
 metrics(D.pairs.filter(r=>r.horizon==='future'&&r.reference==='q3own'&&['v6','q3own','always','never'].includes(r.method)))+
 `<div class="links">${actionLink('compare',t('Compare all methods','השוואת כל השיטות'))}${actionLink('limits',t('Evidence needed for Cycle 20','מה דרוש למחזור 20'))}</div>`)}
 `;
}

function silentChart(methods){
 const data=methods.map(k=>k==='sectorcall'?D.memory.find(r=>r.factor===k):D.overlay.find(r=>r.factor===k&&r.operation==='silent_only'));
 const max=Math.max(1,...data.map(r=>+r.tp + +r.fp));
 return `<div class="chart" role="group" aria-label="${t('Additional reviews by outcome','בדיקות נוספות לפי תוצאה')}">
 <div class="chartkey"><span>${t('Factor','גורם')}</span><span>${t('Caught','זוהו')}</span><span>${t('Severe¹','חמור¹')}</span><span>${t('False','שווא')}</span></div>
 ${data.map(r=>`<div class="barrow"><div>${name(r.factor)}</div><b>${r.tp}</b><b>${r.severe_gained}</b><b>${r.fp}</b><div class="track" aria-hidden="true"><i style="width:${100*r.tp/max}%"></i><i style="width:${100*r.fp/max}%"></i></div></div>`).join('')}
 <small>${t('¹ Included in catches. Solid bars show catches, stripes show false alarms.','¹ כלול במקרים שזוהו. מילוי אחיד מציין זיהוי ופסים מציינים התרעות שווא.')}</small></div>`;
}

const methodLabel=()=>t('Method','שיטה');
const graded=()=>t('Graded','נבדקו');
const correct=()=>t('Correct','נכונות');
const caught=()=>t('Caught','זוהו');
const missed=()=>t('Missed','הוחמצו');
const severeMiss=()=>t('Severe misses','החמצות חמורות');
const falseLabel=()=>t('False alarms','התרעות שווא');
const issued=()=>t('Issued','ניתנו');
const abl=()=>t('Abstained','נמנעו');
const unknown=()=>t('Unknown','לא ידוע');
const accuracy=()=>t('Accuracy','דיוק');
const events=()=>t('Declines','שחיקות');
const horizon=()=>t('Horizon','תקופה');
const benchmark=()=>t('Benchmark','מדד השוואה');
const ratio=(n,d)=>bdi(n+' / '+d);
const definitions=()=>note(t('Accuracy counts all correct decisions. Balanced accuracy averages the detection rate and the rate of correctly clearing non-events. Precision is the share of warnings that proved true. Recall is the share of events caught. A dash marks an unavailable value.','דיוק הוא שיעור ההחלטות הנכונות. דיוק מאוזן הוא ממוצע שיעור הזיהוי ושיעור הסיווג הנכון כשלא היה אירוע. אמינות התרעה היא שיעור ההתרעות שהתממשו. רגישות היא שיעור האירועים שזוהו. מקף מציין נתון חסר או לא מוגדר.'));
function metrics(rows,fn=r=>name(r.method),severe=true){
 const hdr=[methodLabel(),graded(),correct(),accuracy(),caught(),missed(),...(severe?[severeMiss()]:[]),falseLabel(),t('Correct quiet','שקט מוצדק'),t('Balanced','מאוזן'),t('Precision','אמינות התרעה'),t('Recall','רגישות')];
 return table(t('Classification results','תוצאות הסיווג'),hdr,rows.map(r=>[fn(r),r.n,...(+r.n?[r.correct,pct(r.accuracy),r.tp,r.fn,...(severe?[r.severe_misses]:[]),r.fp,r.tn,pct(r.balanced),pct(r.precision),pct(r.recall)]:Array(hdr.length-2).fill('—'))]));
}
function switches(rows,fn=r=>name(r.method),severe=true){
 return table(t('Changes against benchmark','שינויים מול מדד ההשוואה'),[methodLabel(),graded(),t('Reference correct','נכונות במדד'),t('Caught +','זוהו בנוסף'),t('Caught −','זיהויים שאבדו'),...(severe?[t('Severe +','חמורים שנוספו'),t('Severe −','חמורים שאבדו')]:[]),t('False +','שווא שנוספו'),t('False −','שווא שנחסכו'),t('Net correct','נכונות נטו'),t('Δ points','שינוי בנק׳ אחוז')],rows.map(r=>[fn(r),r.n,...(+r.n?[r.ref_correct,r.gained,r.lost,...(severe?[r.severe_gained,r.severe_lost]:[]),r.added,r.removed,r.net_correct,number(r.delta)]:Array(7+(severe?2:0)).fill('—'))]));
}
function uncertainty(rows,fn=r=>name(r.method)){
 return table(t('Uncertainty estimates','אומדני אי־ודאות'),[methodLabel(),t('Groups','קבוצות'),t('Years','שנים'),t('Wilson floor','סף וילסון'),t('Accuracy 95%','דיוק 95%'),t('Δ 95%','שינוי 95%'),t('Δ family','שינוי מתוקן'),t('Unresolved','לא הוכרעו'),t('Possible Δ','שינוי אפשרי')],
 rows.map(r=>[fn(r),r.groups,r.years,pct(r.wilson_low),range(r.lo,r.hi),range(r.delta_lo,r.delta_hi),['wrate','crate','wrtyrate'].includes(r.method||r.factor)?range(r.family_lo,r.family_hi):'—',r.unresolved,range(r.worst,r.best)]))+
 note(t('Descriptive intervals use 5,000 crossed resamples of linked groups and years. Changes in accuracy are percentage points. Family ranges adjust the three sales ratios for multiple tests. Possible change assigns unresolved disagreements either way. Wilson’s 95% lower limit assumes independent decisions. Reused issuers, few years and prior exposure limit every inference.','טווחים תיאוריים מבוססים על 5,000 דגימות חוזרות של קבוצות קשורות ושנים בהצלבה. השינוי בדיוק נמדד בנקודות אחוז. הטווח המתוקן מביא בחשבון שלוש בדיקות של יחסים למכירות. השינוי האפשרי מייחס את כל המחלוקות שלא הוכרעו לכל צד בתורו. הגבול התחתון של וילסון ברמת 95% מניח החלטות עצמאיות. חברות חוזרות, מיעוט שנים וחשיפה מוקדמת מגבילים כל מסקנה.'));
}
function prior(){
 return box(t('The original 69 decisions','69 ההחלטות המקוריות'),`<p>${t('Cycle 18 issued 87 calls in 781 attempts. The old matched group included 21 declines and eight moves to loss. Switching from the quarter to Cycle 18 gained three detections but lost ten, adding seven false alarms and removing 17. Against v6 it gained two detections and two net false alarms.','מחזור 18 הפיק 87 תחזיות ב־781 ניסיונות. בקבוצת ההשוואה הישנה היו 21 שחיקות ושמונה מעברים להפסד. המעבר מהרבעון למחזור 18 הוסיף שלושה זיהויים ואיבד עשרה. נוספו שבע התרעות שווא ונחסכו 17. מול v6 נוספו שני זיהויים ושתי התרעות שווא נטו.')}</p>`+
 table(t('Historical comparisons','השוואות היסטוריות'),[methodLabel(),correct(),caught(),t('Severe caught','חמורים שזוהו'),falseLabel(),t('C18 gains','נוספו ב־18'),t('C18 losses','אבדו ב־18'),t('False +','שווא שנוספו'),t('False −','שווא שנחסכו')],D.baseline.map(r=>[name(r.reference),ratio(r.correct,69),ratio(r.detected,21),ratio(r.turns_caught,8),r.false_alarms,r.c18_found,r.c18_lost,r.c18_added,r.c18_removed]))+note(t('The last four columns show the effect of switching to Cycle 18. This exposed set differs from the new panel, which adds the sector control.','ארבע העמודות האחרונות מציגות מעבר למחזור 18. קבוצה מוכרת זו שונה מקבוצת ההשוואה החדשה, הכוללת גם את המדד הענפי.'))+button('prior',t('Investigate the 69','בדיקת 69 ההחלטות')));
}
function comparison(){
 const {h,m,ref,panel}=S;
 const pair=panel==='pair', control=m==='controls';
 const rows=pair?D.pairs.filter(r=>r.horizon===h&&r.method===m&&r.reference!==m):D.common.filter(r=>r.horizon===h&&r.support===panel&&r.panel===m);
 const chosen=rows.find(r=>pair?r.reference===ref:r.method===(control?'v6':m));
 const label=r=>pair?name(r.reference):name(r.method);
 const highlighted=rows.map(r=>pair?{...r,method:r.method,caption:name(m)+' / '+name(r.reference)}:r);
 const subject=pair?r=>r.caption:label;
 const methods=pair?all:['controls',...D.methods];
 const refOptions=D.bench.filter(k=>k!==m);
 const text=pair?t('Each row compares the selected method against one benchmark on their own shared decisions. Row sizes vary.','כל שורה משווה את השיטה הנבחרת למדד אחד בהחלטות המשותפות לשניהם. גודל הקבוצה משתנה.'):t('All methods use exactly the same decisions. Changes are relative to the latest quarter. Adding a sparse factor can leave no eligible comparisons.','כל השיטות נבדקות באותן החלטות בדיוק. השינויים יחסיים לרבעון האחרון. הוספת גורם דל בנתונים עלולה להשאיר קבוצה ריקה.');
 const summary=chosen?stats(stat(chosen.n,graded()),stat(chosen.paired,t('Calls in common','חיוויים משותפים')),stat(chosen.unresolved,t('Outcome unknown','תוצאה חסרה')),stat(chosen.issuers,t('Companies graded','חברות שנבדקו'))):'';
 const referenceRow=r=>({...r,method:r.reference,tp:r.ref_tp,fp:r.ref_fp,correct:r.ref_correct,fn:+r.tp + +r.fn-r.ref_tp,tn:r.ref_correct-r.ref_tp,severe_misses:+r.severe_misses + +r.severe_gained - r.severe_lost,
 accuracy:+r.n?100*r.ref_correct/r.n:'',precision:+r.ref_tp + +r.ref_fp?100*r.ref_tp/(+r.ref_tp + +r.ref_fp):'',recall:+r.tp + +r.fn?100*r.ref_tp/(+r.tp + +r.fn):'',
 balanced:(+r.tp + +r.fn)*(+r.tn + +r.fp)?50*(r.ref_tp/(+r.tp + +r.fn)+(r.ref_correct-r.ref_tp)/(+r.tn + +r.fp)):''});
 const allPairs=pair?more(t('Every matched benchmark','כל מדדי ההשוואה בזוגות'),table(t('Paired totals','סיכום בזוגות'),[benchmark(),graded(),correct(),t('Reference correct','נכונות במדד'),caught(),t('Reference caught','זיהויים במדד'),falseLabel(),t('Reference false','שווא במדד')],rows.map(r=>[name(r.reference),r.n,r.correct,r.ref_correct,r.tp,r.ref_tp,r.fp,r.ref_fp]))):'';
 const roster=D.coverage.filter(r=>r.horizon===h&&r.state==='abstain');
 const scores=pair?[chosen,referenceRow(chosen)]:rows;
 const native=D.native.filter(r=>r.horizon===h);
 return intro(t('Which warnings improved the decision?','אילו התרעות שיפרו את ההחלטה?'),t('Use identical cases for each comparison. The original peer task, absolute margin decline and severe loss are distinct outcomes.','בכל השוואה נבדקים אותם מקרים. ביצוע יחסי לעמיתים, שחיקה מוחלטת בשיעור הרווח ומעבר חמור להפסד הם תוצאות נפרדות.'))+
 controls(select('h',horizon(),horizons()),select('panel',t('Sample','מדגם'),{pair:t('Matched pair','זוג תואם'),all:t('All benchmarks','כל המדדים'),without18:t('Common except Cycle 18','משותף ללא מחזור 18')}),
 select('m',pair?methodLabel():t('Additional factor','גורם נוסף'),{...(pair?{}:{controls:t('Benchmarks only','מדדי השוואה בלבד')}),...choices(methods.filter(k=>k!=='controls'))},'wide'),pair?select('ref',benchmark(),choices(refOptions)):'')+
 note(periods()[h]+' '+text)+
 box(pair?name(m)+' · '+name(ref):t('Shared sample','מדגם משותף'),summary+
 (+chosen.n?metrics(scores)+definitions()+button('matched',t('Inspect graded decisions','בדיקת ההחלטות שנמדדו')):note(t('No graded overlap. Choose another sample or factor.','אין חפיפה עם תוצאות ידועות. בחרו מדגם או גורם אחר.')))+
 allPairs+
 more(t('Gains, losses and false alarms','תוספות, החמצות והתרעות שווא'),switches(highlighted,subject),true)+
 more(t('How uncertain are these differences?','עד כמה ההבדלים ודאיים?'),uncertainty(highlighted,subject)))+
 box(t('Coverage and abstentions','כיסוי והימנעות'),note(t('Totals across all attempts for this horizon, before matching. Missing calls never clear a company.','סך הניסיונות בתקופה זו לפני התאמה. כשאין חיווי, מצבה של החברה נותר פתוח.'))+
 more(t('Full coverage table','טבלת כיסוי מלאה'),table(t('Coverage','כיסוי'),[methodLabel(),t('Attempts','ניסיונות'),issued(),t('Coverage','כיסוי'),abl(),t('Known among abstentions','תוצאה ידועה בהימנעות'),events(),t('Severe','חמורים')],roster.map(r=>[name(r.method),r.attempts,r.attempts-r.count,rate(r.attempts-r.count,r.attempts),r.count,r.known,r.events,r.turns])))+
 more(t('Original peer classification','הסיווג המקורי ביחס לעמיתים'),note(t('Three classes. Only negative v6 and v7 calls become warnings above. Production has no separate absolute warning here.','שלוש קטגוריות. רק הסיווגים השליליים של v6 ושל v7 הופכים להתרעות לעיל. אין כאן התרעה מוחלטת נפרדת במערכת.'))+
 table(t('Peer performance','ביצועים מול עמיתים'),[methodLabel(),graded(),correct(),accuracy(),t('Negative','שלילי')],native.map(r=>[r.model==='v6'||r.model==='v7'?r.model:name(r.model),r.graded,r.correct,rate(r.correct,r.graded),r.negative]))))+
 (h==='current'?box(t('Implied fourth quarter','רבעון רביעי מחושב'),note(t('Each row is matched to Q3. Only quarters with reconciling annual and nine-month figures are graded.','כל שורה מותאמת לרבעון השלישי. רק רבעונים עם התאמה בין הדוח השנתי לדוח תשעת החודשים נבדקו.'))+metrics(D.residual.filter(r=>[m,'q3own','early','v6','stream','annual','never'].includes(r.method)),undefined,false)): '')+prior();
}


function factors(){
 const {fm:k,fb:b,fallback,axis}=S;
 const f=factor(k);
 const q=D.overlay.filter(r=>r.factor===k&&r.reference===b&&r.fallback===fallback);
 const z=D.overlay.find(r=>r.factor===k&&r.operation==='silent_only');
 const solo=D.pairs.filter(r=>r.method===k&&r.horizon==='future'&&['q3own','v6'].includes(r.reference));
 const label=r=>r.operation==='add'?t('Add warning','הוספת התרעה'):t('Require both','דרישת הסכמה');
 const subgroup=D.slices.filter(r=>r.method===k&&r.axis===axis);
 const namesByAxis={year:t('Year','שנה'),sector:t('Industry · SIC','ענף · SIC'),cluster:t('Linked group','קבוצה קשורה'),macro:t('Higher June Fed target','עלייה בריבית הפד ביוני'),manufacturing:t('Manufacturing','תעשייה'),strict:t('Unchanged basis','בסיס זהה'),disjoint:t('Historically disjoint','קבוצה נפרדת בעבר')};
 let omits=[];
 for(const ref of ['q3own','both'])for(const a of ['year','cluster']){
   const rows=D.omit.filter(r=>r.method===k&&r.reference===ref&&r.exclude===a&&+r.n);
   const bounds=cb=>{const v=rows.map(cb);return v.length?range(Math.min(...v),Math.max(...v)):'—'};
   omits.push([ref==='q3own'?t('Alone vs Q3','לבד מול רבעון 3'):t('Add to either','תוספת לשני המדדים'),namesByAxis[a],rows.length,bounds(r=>r.gained-r.lost),bounds(r=>r.severe_gained-r.severe_lost),bounds(r=>r.added-r.removed),bounds(r=>+r.delta)]);
 }
 const callKeys=['wrate','crate','wrtyrate'];
 const source=D.scope.filter(r=>r.method==='wrate'&&r.reference==='q3own');
 const scopes={all:t('All notes','כל הביאורים'),separate:t('Separate or gross','בנפרד או ברוטו'),gross:t('Gross only','ברוטו בלבד'),net:t('Net','נטו'),uncertain:t('Uncertain','לא ודאי')};
 return intro(t('What does one extra disclosure buy?','מה התועלת בגילוי נוסף?'),t('Next full year only. Test one disclosure at a time. A useful clue must justify the cost of asking healthy businesses the same questions.','השנה המלאה הבאה בלבד. כל גילוי נבדק בנפרד. רמז מועיל צריך להצדיק גם את עלות הבדיקה הנוספת בחברות שלא נשחקו.'))+
 controls(select('fm',t('Disclosure','גילוי'),choices(D.methods),'wide'),select('fb',benchmark(),choices(['both','q3own','v6'])),select('fallback',t('Missing disclosure','גילוי חסר'),{'0':t('Require both calls','דורשים שני חיוויים'),'1':t('Keep benchmark','משאירים את המדד')}))+
 box(name(k),grid(`<p><strong>${t('Economic reason','הסבר כלכלי')}</strong><br>${esc(f?.why)}</p>`,`<p><strong>${t('Why it could mislead','מה עלול להטעות')}</strong><br>${esc(f?.false)}</p>`)+
 note(t('Among all 237 known outcomes without a Q3 or v6 warning','בקרב 237 התוצאות הידועות ללא התרעה מרבעון 3 או מ־v6'))+
 stats(stat(z.n,t('Usable calls','חיוויים זמינים')),stat(z.tp,caught()),stat(z.severe_gained,t('Of these, severe','מתוכם חמורים')),stat(z.fp,falseLabel()))+
 button('quiet',t('Inspect this group','בדיקת הקבוצה'))+
 more(t('Replace one benchmark','החלפת מדד אחד'),switches(solo,r=>name(k)+' / '+name(r.reference))+uncertainty(solo,r=>name(r.reference))))+
 box(t('Supplement or veto?','להוסיף התרעה או לבטל אותה?'),
 note(t('Add warns if either signal warns. Requiring both vetoes unconfirmed warnings. The combined benchmark needs a v6 and a quarter call, with one warning sufficient.','בהוספה די בהתרעה אחת. דרישת הסכמה מבטלת התרעות שלא קיבלו אישור. מדד ההשוואה המשולב דורש חיווי משני המקורות ומתריע אם אחד מהם מתריע.'))+
 metrics(q,label)+switches(q,label)+
 table(t('Review costs','עלויות בדיקה'),[methodLabel(),t('Fallbacks','שימור המדד'),t('Reviews per added catch','בדיקות לזיהוי נוסף'),t('Break-even cost ratio','יחס עלויות לאיזון')],q.map(r=>[label(r),r.retained,number(r.added_reviews_per_gain,2),number(r.alarm_cost_ratio,2)]))+
 note(t('Break-even is the net change in false alarms divided by the net change in detections, only where the costs oppose each other. No assumed loss weights.','יחס האיזון הוא השינוי נטו בהתרעות שווא חלקי השינוי נטו בזיהויים, רק כשקיים מחיר מול תועלת. לא נקבעו משקלים להפסדים.'))+
 more(t('Uncertainty','אי־ודאות'),uncertainty(q,label)))+
 box(t('Does the result depend on one year or group?','האם התוצאה תלויה בשנה או בקבוצה אחת?'),
 note(t('Ranges after omitting one year or linked group with data at a time. Net changes in counts and accuracy.','טווחים לאחר השמטה של שנה אחת או קבוצה קשורה אחת עם נתונים בכל פעם. השינויים בספירות ובדיוק הם נטו.'))+
 table(t('Omission checks','בדיקות השמטה'),[methodLabel(),t('Remove','השמטה'),t('Tests','בדיקות'),caught(),t('Severe','חמורים'),falseLabel(),t('Δ points','שינוי בנק׳ אחוז')],omits)+
 controls(select('axis',t('Standalone vs latest quarter by','בדיקה נפרדת מול הרבעון האחרון לפי'),namesByAxis,'wide'))+
 table(t('Subgroups','קבוצות משנה'),[namesByAxis[axis],graded(),caught(),missed(),severeMiss(),falseLabel(),accuracy(),t('Δ points','שינוי בנק׳ אחוז')],subgroup.map(r=>[['year','sector','cluster'].includes(axis)?r.value:r.value==='1'?t('Yes','כן'):r.value==='0'?t('No','לא'):unknown(),r.n,r.tp,r.fn,r.severe_misses,r.fp,pct(r.accuracy),number(r.delta)])))+
 box(t('The cost of selectivity','מחיר הבררנות'),
 note(t('Requiring both a rising amount and a rising ratio leaves most events outside review. No conclusion about undisclosed data is possible.','כשדורשים עלייה בסכום וגם ביחס, רוב האירועים נותרים מחוץ לבדיקה. אין מסקנה לגבי נתון שלא פורסם.'))+
 table(t('Selective review','בדיקה בררנית'),[methodLabel(),issued(),graded(),caught(),t('Excluded attempts','מחוץ לבדיקה'),t('Declines outside','שחיקות בחוץ'),t('Severe outside','חמורים בחוץ')],D.selective.filter(r=>r.rule==='rise_both').map(r=>[name(r.factor),r.issued,r.known,r.detections,r.lost,r.events_outside,r.severe_outside]))+
 more(t('Do the notes show gross write-offs?','האם הביאורים מציגים מחיקות ברוטו?'),note(t('Some rows include recoveries or mixed items. These overlapping checks compare the write-off ratio with Q3.','חלק מהשורות כוללות גבייה מאוחרת או סעיפים מעורבים. הבדיקות חופפות ומשוות את יחס המחיקות לרבעון השלישי.'))+metrics(source,r=>scopes[r.scope]))+
 more(t('All 25 disclosures when both benchmarks were quiet','כל 25 הגילויים כששני המדדים לא התריעו'),silentChart(D.methods)));
}

const tags=()=>({
 priorQ3:t('Prior Q3','רבעון 3 אשתקד'),priorFY:t('Prior year','שנה קודמת'),
 origQ1:t('Q1','רבעון 1'),origQ2:t('Q2','רבעון 2'),origQ3:t('Q3','רבעון 3'),
 q4:t('Implied Q4','רבעון 4 מחושב'),current:t('Full year','שנה מלאה'),
 nextQ1:t('Next Q1','רבעון 1 הבא'),nextQ2:t('Next Q2','רבעון 2 הבא'),nextQ3:t('Next Q3','רבעון 3 הבא'),
 targetFY:t('Next year','שנה הבאה')
});
const records={};
function getRow(tableName,r){
 if(!records[tableName])records[tableName]=index(D[tableName]);
 return records[tableName].get(key(r));
}
const yearFor=r=>+r.year+({q1:1,future:1,current:0,long:2,q4:0}[r.horizon]);
const timelineFor=r=>getRow('timeline',r);
const reason=(r,m)=>{
 const code=r.reasons.split(' ').find(pair=>pair.startsWith(m+'='))?.split('=')[1]||'';
 if(code.endsWith('_missing'))return t('Required amount missing','סכום נדרש חסר');
 if(code.endsWith('_conflict'))return t('Conflicting amounts','סכומים סותרים');
 if(code.endsWith('_domain'))return t('Ineligible sign or amount','סימן או סכום פסולים');
 return ({sales_basis:t('Unusable sales base','בסיס מכירות לא מתאים'),concept:t('Different sales concepts','הגדרות מכירות שונות'),recast:t('Prior figures do not reconcile','נתוני העבר אינם מתיישבים'),zero_gross:t('Zero gross balance','יתרת ברוטו אפס'),shared:t('Shared filing','דיווח משותף'),peers:t('Peer set incomplete','קבוצת עמיתים חסרה')})[code]||t('No eligible original call','אין חיווי מקורי כשיר');
};
function chronology(r){
 const row=timelineFor(r), severe=getRow('severe_timing',r);
 if(!row)return '';
 const z=severe||row;
 const fields=severe?Object.keys(tags()).slice(2):['priorQ3','priorFY','origQ1','origQ3','q4','current','nextQ1','nextQ3','targetFY'];
 const data=fields.map(k=>{
   const key=(!severe&&k==='nextQ3')?'laterQ3':k;
   const filed=z[key+'_date']||(k==='targetFY'?row.published:'');
   const href=z[key+'_url']||z[key+'_source']||(k==='targetFY'?row.outcome:'');
   const flag=z[key]??(k==='targetFY'?row.actual:'');
   return [tags()[k],link(href,date(filed)),!filed?'—':filed<=r.decision?t('Public','פורסם'):t('Later','בהמשך'),flag===''?unknown():flag==='1'?t('Decline','שחיקה'):t('No event','אין אירוע')];
 });
 return table(t('Operating margin timeline','ציר הזמן של שיעור הרווח התפעולי'),[t('Period','תקופה'),t('Filing','דוח'),t('At decision','בעת ההחלטה'),t('Margin vs prior year','שיעור רווח מול אשתקד')],data)+
 note((severe?t('Reviewed quarterly and annual filings. ','דוחות רבעוניים ושנתיים שנבדקו. '):t('Partial calendar. Q2 and some Q3 filings are outside this screen. ','כיסוי חלקי. הרבעון השני וחלק מדוחות הרבעון השלישי מחוץ לבדיקה. '))+
 t('The first later decline located after the decision','השחיקה הראשונה שאותרה לאחר ההחלטה')+' · '+date(z.first_later)+' · '+t('Next annual filing','הדוח השנתי לשנה הבאה')+' '+date(row.published)+'. '+t('These dates do not establish when the market first learned the news.','התאריכים אינם קובעים מתי נודע הדבר לשוק.'));
}
function revisit(row){
 return '<h3>'+t('Cycle 18 investigation','תחקיר מחזור 18')+'</h3>'+
 note(t('Revenue recognized from opening contract liabilities in nine months, USD','הכנסה שהוכרה בתשעה חודשים מהתחייבויות חוזה בתחילת השנה, בדולר')+' · '+number(row.prior_recognized,0)+' '+t('to','עד')+' '+number(row.recognized,0))+
 '<p>'+esc(he?row.check_he:row.check)+'</p>';
}
function detail(r){
 const q=getRow('inputs',r),prev=getRow('inputs',{cik:r.cik,year:r.year-1}),n=getRow('notes',r);
 const out=r.horizon==='q4';
 const prior=r.horizon==='future'?getRow('revisit',r):null;
 const fields={sales:t('Q3 sales','מכירות רבעון 3'),op:t('Q3 operating profit','רווח תפעולי רבעון 3'),gross:t('Gross profit','רווח גולמי'),sga:t('Selling and administration','מכירה והנהלה'),ytd_sales:t('Nine-month sales','מכירות תשעה חודשים'),baddebt:t('Write-offs','מחיקות'),recover:t('Recoveries','גבייה מאוחרת'),ytd_bad:t('Doubtful provision','הפרשה לחובות מסופקים'),drain:t('Receivables increase','גידול בחובות לקוחות'),ar:t('Net receivables','חובות לקוחות נטו'),allowance:t('Allowance','הפרשה'),assetcur:t('Current contract assets','נכסי חוזה שוטפים'),warranty:t('Warranty additions','תוספות לאחריות'),interest:t('Interest paid','ריבית ששולמה'),debt:t('Current portion of long debt','חלויות שוטפות'),funds:t('Cash and equivalents','מזומן ושווי מזומן'),lease:t('Current lease liability','חכירות שוטפות'),line:t('Reported line remaining','יתרת מסגרת מדווחת'),rpo:t('Remaining obligations','מחויבויות שנותרו'),unbilled:t('Unbilled','טרם חויב')};
 const score=out?r.q4:r.actual;
 const outcomeFields={sales:t('Sales','מכירות'),op:t('Operating profit','רווח תפעולי'),net:t('Net income','רווח נקי'),cfo:t('Operating cash flow','תזרים מפעילות שוטפת')};
 const src=(s,href,d,accepted)=>`<li><strong>${s}</strong> ${link(href,date(d))} ${accepted?' · '+t('Accepted','נקלט')+' '+stamp(accepted):''}</li>`;
 const basis={'net':t('Net of recoveries','נטו לאחר גבייה'),gross:t('Gross','ברוטו'),separate:t('Separate amount','סכום נפרד'),mixed:t('Mixed items','רכיבים מעורבים'),rounded:t('Rounded','מעוגל'),ambiguous:t('Ambiguous','לא ברור')};
 const tk=out?t('Q4','רבעון 4'):r.horizon==='q1'?t('Q1','רבעון 1'):t('FY','שנה');
 const missing={sales_basis:t('No comparable sales base','אין בסיס מכירות בר השוואה'),op_missing:t('Operating profit unavailable','אין נתון רווח תפעולי'),sales_conflict:t('Conflicting sales','נתוני מכירות סותרים')};
 const vals=Object.keys(fields).map(k=>[fields[k],q['prev_'+k]??prev?.[k],q[k]]).filter(([,p,c])=>has(p)||has(c));
 const trigger=yearFor(r);
 return `<div class="inside"><p>${bdi('CIK '+r.cik+' · SIC '+r.sector)} · ${t('Linked group','קבוצה קשורה')} ${bdi(r.cluster)}</p>
 <ul>${src(t('Q3 report','דוח רבעון 3'),r.url,r.filed,r.accepted)}
 ${src(t('Decision','החלטה'),'',r.decision)}
 ${src(t('Outcome filing','דוח התוצאה'),r.outcome,r.published,r.outcome_accepted)}</ul>
 ${prior?revisit(prior):''}
 ${!score?note(missing[r.missing]||t('No eligible outcome on this basis.','אין תוצאה כשירה בבסיס זה.')):''}
 ${!out&&score?table(t('Outcome amounts','סכומי התוצאה'),[t('USD · reported','דולר · מדווח'),tk+' '+(trigger-1),tk+' '+trigger],Object.keys(outcomeFields).map(k=>[outcomeFields[k],number(r['reported_prev_'+k],0),number(r['reported_'+k],0)])):''}
 ${n?note(t('Nine-month write-offs / sales, basis points','מחיקות בתשעה חודשים ביחס למכירות, נקודות בסיס')+' · '+number(n.prior_bps,2)+' '+t('to','עד')+' '+number(n.bps,2)+' · '+basis[n.scope]+' · '+t('Note line','שורת הביאור')+' '+n.reader_line):''}
 ${more(t('Amounts available at the decision','סכומים זמינים במועד ההחלטה'),note(t('USD. Flows use the Q3 filing’s comparative. Balance sheet stocks use the prior September original.','דולר. נתוני התזרים משתמשים בהשוואה מדוח רבעון 3. היתרות המאזניות נלקחו מהדוח המקורי לספטמבר אשתקד.'))+table(t('Published inputs','נתוני מקור'),[t('Input','נתון'),(+r.year-1),r.year],vals.map(([k,a,b])=>[k,number(a,0),number(b,0)]))+link(r.prev_url,r.prev_url?t('Previous Q3','רבעון 3 אשתקד'):''))}
 ${more(t('All signals and abstentions','כל החיוויים וההימנעויות'),table(t('Signals','חיוויים'),[methodLabel(),t('Call','חיווי'),t('Reason for abstention','סיבה להימנעות')],all.map(k=>[name(k),warn(r[k]),r[k]?'—':reason(r,k)])))}
 ${timelineFor(r)?more(t('Company timeline through next year','ציר זמן עד השנה הבאה'),chronology(r),true):''}
 </div>`;
}

function explorer(){
 const opts=x=>({'' :t('All','הכול'),...x});
 const lookup=k=>opts(Object.fromEntries([...new Set(ledger.map(r=>r[k]))].sort().map(v=>[v,v])));
 return intro(t('Follow an individual prediction','מעקב אחר תחזית יחידה'),
 t('Select a decision to inspect filings, amounts, all warnings and dates. The decision date was 12 December, with Q3 and nine months already public.','בחרו החלטה לעיון בדוחות, בסכומים, בהתרעות ובתאריכים. ההחלטה התקבלה ב־12 בדצמבר, לאחר פרסום הרבעון השלישי ותשעת החודשים.'))+
 controls(select('eh',horizon(),{...horizons(),q4:t('Implied Q4','רבעון 4 מחושב')}),select('em',methodLabel(),choices(all),'wide'),
 `<label class="wide">${t('Company or CIK','חברה או מזהה CIK')}<input id="query" type="search" dir="auto" value="${esc(S.query)}"></label>`,
 select('ey',t('Decision year','שנת החלטה'),lookup('year')),select('es',t('Industry · SIC','ענף · SIC'),lookup('sector')),
 select('ec',t('Call','חיווי'),opts({'1':t('Warn','התרעה'),'0':t('Quiet','ללא התרעה'),x:t('Abstain','הימנעות')})),
 select('eg',t('Grade','הערכה'),opts({tp:t('Caught','זיהוי'),fn:t('Miss','החמצה'),fp:t('False alarm','התרעת שווא'),tn:t('Correct quiet','שקט מוצדק'),graded:graded(),ungraded:t('Ungraded','ללא הערכה')})),
 select('eo',t('Outcome','תוצאה'),opts({event:t('Decline','שחיקה'),...(S.eh==='q4'?{}:{severe:t('Profit to loss','מעבר להפסד')}),no:t('No event','אין אירוע'),unknown:unknown()})),
 select('escope',t('Sample','מדגם'),opts({quiet:t('Both quiet, known outcome','שני המדדים שקטים, תוצאה ידועה'),...(S.eh==='future'?{old:t('Original 69','69 המקוריות')}:{}),pair:t('Paired calls','שני חיוויים'),all:t('All benchmarks','כל המדדים'),without18:t('Common except Cycle 18','משותף ללא מחזור 18')})),
 select('eb',benchmark(),{'':t('None','ללא'),...choices(D.bench)}),select('ef',t('Switch vs benchmark','שינוי מול המדד'),opts({diff:t('Any difference','כל הבדל'),gained:t('New detection','זיהוי חדש'),lost:t('Detection lost','זיהוי שאבד'),added:t('False alarm added','התרעת שווא נוספה'),removed:t('False alarm removed','התרעת שווא נחסכה')})),
 button('reset',t('Clear filters','ניקוי מסננים'),'ghost'))+
 note(S.eh==='q4'?t('Derived from the annual filing and nine months. Severe status and exact quarterly change are outside this residual test.','נגזר מהדוח השנתי ומתשעת החודשים. חומרת המקרה והשינוי הרבעוני המדויק אינם חלק מבדיקה זו.'):periods()[S.eh])+
 `<div id="results">${results()}</div>`;
}
function grade(r){
 const actual=S.eh==='q4'?r.q4:r.actual,call=r[S.em];
 const code=call&&actual?({'11':'tp','10':'fp','01':'fn','00':'tn'})[call+actual]:'';
 return {actual,call,code};
}
function filtered(){
 const {eh,em,ey,es,ec,eg,eo,eb,escope,ef,query}=S;
 return ledger.filter(r=>{
  if(r.horizon!==(eh==='q4'?'current':eh)||ey&&r.year!==ey||es&&r.sector!==es)return false;
  if(query&&!((r.name+' '+r.cik).toLowerCase().includes(query.trim().toLowerCase())))return false;
  const {actual,call,code}=grade(r);
  if(ec&&(call||'x')!==ec)return false;
  if(eg&&(eg==='graded'?!code:eg==='ungraded'?!!code:eg!==code))return false;
  if(eo&&(eo==='severe'?r.severe!=='1':actual!==({no:'0',unknown:'',event:'1'})[eo]))return false;
  if(escope==='quiet'&&(!quiet(r)||!actual)||escope==='old'&&timelineFor(r)?.in69!=='1')return false;
  if(escope==='pair'&&(!call||!r[eb]))return false;
  if(['all','without18'].includes(escope)&&(!call||!D.bench.every(k=>r[k]||k==='stream'&&escope==='without18')))return false;
  if(ef&&(!call||!r[eb]||call===r[eb]||(ef!=='diff'&&code!==({gained:'tp',lost:'fn',added:'fp',removed:'tn'})[ef])))return false;
  return true;
 });
}
function results(){
 const a=filtered(),n=a.length,per=12,start=S.epage*per;
 const byCode=k=>a.filter(r=>grade(r).code===k).length;
 const map={tp:t('Caught','זיהוי'),fp:t('False alarm','התרעת שווא'),fn:t('Miss','החמצה'),tn:t('Correct quiet','שקט מוצדק')};
 const b=S.eb;
 const gradeN=a.filter(r=>grade(r).code).length;
 const gradeText=r=>{const {code,call}=grade(r);return code?pill(map[code],['fn','fp'].includes(code)?'amber':'green'):pill(call?t('Ungraded','ללא הערכה'):t('Abstained','נמנע'))};
 const pages=`<div class="row"><strong role="status">${n?bdi((start+1)+'–'+Math.min(n,start+per)+' / '+n)+' '+t('decisions','החלטות'):t('No matches. Remove a filter or clear all filters.','לא נמצאו תוצאות. הסירו מסנן או נקו את כל המסננים.')}</strong>
 <div class="links">${start>0?button('prev',t('Previous','הקודם'),'ghost'):''}${start+per<n?button('next',t('Next','הבא'),'ghost'):''}</div></div>`;
 return `<section class="box"><h2 tabindex="-1" id="resultTitle">${name(S.em)}${b?' · '+t('vs','מול')+' '+name(b):''}</h2>${pages}${n?stats(stat(gradeN,graded()),stat(byCode('tp'),caught()),stat(byCode('fn'),missed()),stat(byCode('fp'),falseLabel()),stat(a.filter(r=>!r[S.em]).length,abl())):''}
 ${a.slice(start,start+per).map(r=>{
   const {actual,call}=grade(r);
   const q4=S.eh==='q4';
   return `<details class="decision"><summary><span class="rowline"><span class="identity"><bdi dir="ltr">${esc(r.name)}</bdi><small>${date(r.decision)} · ${t('Target','יעד')} ${yearFor(q4?{...r,horizon:'q4'}:r)}</small></span>
   <span>${warn(call)}${b?' / '+warn(r[b]):''}</span><span>${eventLabel(actual,q4?'':r.severe)} ${!q4&&actual?number(r.delta,2)+' '+t('pp','נק׳ אחוז'):''}</span><span>${gradeText(r)}</span></span></summary>${detail(q4?{...r,horizon:'q4'}:r)}</details>`;
 }).join('')}</section>`;
}
const storyOptions=()=>({severe:t('13 severe misses','13 החמצות חמורות'),israel:t('Israeli companies','חברות ישראליות'),investors:t('FIMI & Berkshire','פימי וברקשייר'),stations:t('TV and elections','טלוויזיה ובחירות')});
const median=rows=>rows.map(Number).sort((a,b)=>a-b)[Math.floor(rows.length/2)];
function elections(){
 const match=(sample,ref='q3own')=>D.station_check.find(r=>r.sample===sample&&r.reference===ref);
 const a=match('all'),repeat=match('three_repeat'),rest=match('outside_three');
 const scripps=D.stations.find(r=>r.cik==='0000832428'&&r.year==='2020');
 const title=t('What happens when political ads fall away?','מה קורה כשהפרסום הפוליטי יורד?');
 const q3=t('Q3 2024 scenario','תרחיש לרבעון השלישי של 2024');
 const body=stats(stat(ratio(a.correct,a.n),t('Calendar calls correct','תחזיות נכונות לפי לוח הבחירות')),stat(ratio(repeat.correct,repeat.n),t('Three recurring broadcasters','שלוש רשתות שחזרו במדגם')),stat(ratio(rest.correct,rest.n),t('Other broadcasters','רשתות אחרות')))+
 note(t('After seeing the outcomes, we tested a warning before odd-numbered target years on all 26 US television decisions (SIC 4833). It missed one non-severe decline and gave six false alarms. All eight issuers belonged to one linked group. This is an exploratory observation with no validation credit.','לאחר חשיפת התוצאות בדקנו התרעה לפני שנות יעד אי־זוגיות בכל 26 ההחלטות בענף הטלוויזיה האמריקאי (SIC 4833). הכלל החמיץ שחיקה אחת ללא מעבר להפסד והפיק שש התרעות שווא. שמונה החברות השתייכו לקבוצה קשורה אחת. התצפית מיועדת למחקר בלבד ואינה מקנה אימות.'))+
 table(t('Correct calls by sample','תחזיות נכונות לפי מדגם'),[t('Sample','מדגם'),graded(),t('Calendar','לוח בחירות'),name('q3own'),'v6',name('annual'),name('never')],[['all',t('All broadcasters','כל הרשתות')],['three_repeat','TEGNA, Gray, Nexstar'],['outside_three',t('Other broadcasters','רשתות אחרות')]].map(([sample,label])=>[label,match(sample).n,match(sample).correct,...['q3own','v6','annual','never'].map(k=>match(sample,k).ref_correct)]));
 const swings=note(t('USD millions. Reverse the rise in political ad revenue since Q3 2023, holding all else fixed. The threshold is the contribution margin on lost sales above which the quarter’s operating margin falls by more than half a percentage point. This scenario covers one quarter only.','מיליוני דולר. התרחיש מניח שכל התוספת לפרסום פוליטי מאז רבעון 3 של 2023 נעלמת, ושאר התנאים קבועים. הסף מציין את שיעור התרומה במכירות שנגרעו שמעליו שיעור הרווח התפעולי ברבעון נשחק ביותר מחצי נקודת אחוז. התרחיש חל על רבעון אחד בלבד.'))+
 table(q3,[t('Company','חברה'),t('Political 2023','פוליטי 2023'),t('Political 2024','פוליטי 2024'),t('Reversal','סכום שייגרע'),t('Other sales Δ','שינוי במכירות האחרות'),t('Threshold','סף תרומה'),t('Filing','דוח')],D.swings.map(r=>[bdi(r.name),link(r.prior,number(r.prev_political,3)),link(r.url,number(r.q3_political,3)),number(r.reversal,3),number(r.nonpolitical_change,3),number(r.contribution_threshold_pc,2,'%'),link(r.statement,date(r.filed))]))+
 '<p>'+t('Gray’s other sales were flat. A $147m reversal would cross the threshold at a contribution margin above approximately 29.05%. Scripps offers a counterexample. It acquired ION, and its annual margin rose 1.21 points in 2021 even as political revenue fell $243.99m.','בגריי יתר המכירות נותרו ללא שינוי. גריעה של 147 מיליון דולר הייתה חוצה את הסף בשיעור תרומה של יותר מכ־29.05%. סקריפס מספקת דוגמה נגדית. החברה רכשה את ION ושיעור הרווח השנתי עלה ב־1.21 נקודות אחוז ב־2021 אף שההכנסות מפרסום פוליטי ירדו ב־243.99 מיליון דולר.')+' '+link(scripps.outcome,t('Scripps annual report','הדוח השנתי של סקריפס'))+'</p>';
 const label=t('All 26 decisions and source filings','כל 26 ההחלטות ודוחות המקור');
 return box(title,body)+box(q3,swings+more(label,table(label,[t('Company','חברה'),t('Q3 filing','דוח רבעון 3'),t('Target','שנת יעד'),t('Calendar','לוח בחירות'),name('wrate'),t('Outcome','תוצאה'),t('Margin Δ points','שינוי בשיעור הרווח בנק׳ אחוז'),t('Annual filing','דוח שנתי')],D.stations.map(r=>[bdi(r.name),link(r.url,date(r.filed)),+r.year+1,warn(r.off_year),warn(r.wrate),eventLabel(r.actual,r.severe),number(r.delta,2),link(r.outcome,date(r.published))]))));
}
function investigation(){
 const group=S.story,rows=D.stories[group],severe=group==='severe';
 const explanation={
 stations:t('Gray’s write-off ratio warned before a margin improvement in 2024 and stayed quiet before a decline in 2025. These opposite errors prompted a closer look at the US election cycle.','יחס המחיקות של גריי התריע לפני שיפור בשיעור הרווח ב־2024 ונותר שקט לפני שחיקה ב־2025. שתי הטעויות ההפוכות הובילו לבחינת מחזור הבחירות בארה״ב.'),
 severe:t('In nine of the 13 cases, the first or second quarter had already signalled pressure before a quiet Q3. A follow-up check of Q1 alone found 30 additional declines, six severe, and 56 false alarms. This was suggested by the misses. Q2 coverage elsewhere is limited.','בתשעה מ־13 המקרים הופיע סימן לשחיקה ברבעון הראשון או השני לפני רבעון שלישי שקט. בדיקה בדיעבד של הרבעון הראשון בלבד הוסיפה 30 זיהויים, מהם שישה חמורים, ו־56 התרעות שווא. ההחמצות הובילו לבדיקה. הכיסוי של הרבעון השני בשאר המדגם מוגבל.'),
 israel:t('These three exposed cases test business drivers at 31/03/2024 for the year already underway. They carry no independent validation credit.','שלושת המקרים המוכרים בוחנים גורמים עסקיים ליום 31/03/2024 עבור השנה שכבר החלה. הם אינם מספקים אימות עצמאי.'),
 investors:t('What could a controlling investor change? What did the price already assume? Separate cash a minority owner could receive from improvements only a controller could impose.','מה יכול בעל שליטה לשנות ומה כבר מגולם במחיר? יש להפריד בין תזרים שבעל מניות מיעוט עשוי לקבל לשינויים שרק בעל שליטה יכול לכפות.')
 };
 const s=D.severe_timing;
 const timing=stats(stat(s.filter(r=>['origQ1','origQ2'].includes(r.first_warning_period)).length,t('Earlier quarterly signals','התרעות ברבעונים מוקדמים')),stat(median(s.map(r=>r.first_target_days)),t('Days to target-quarter signal','ימים לאיתות ברבעון בשנת היעד')),stat(median(D.causes.map(r=>r.days)),t('Days including releases','ימים כולל הודעות מוקדמות')),stat(median(s.map(r=>r.filing_days)),t('Days to annual report','ימים לדוח השנתי')))+
 note(t('Median days from the Q3 filing to the first warning found in target-year quarterly filings and to the annual filing. An earlier public announcement or market response is possible.','מספר הימים החציוני מדוח רבעון 3 ועד ההתרעה הראשונה שאותרה בדוחות הרבעוניים של שנת היעד ועד לדוח השנתי. ייתכן שפורסמה הודעה או שהשוק הגיב קודם.'))+
 more(t('First warnings in the reviewed filings','התרעות ראשונות בדוחות שנבדקו'),table(t('Quarterly timing','תזמון רבעוני'),[t('Company','חברה'),t('Q3 filed','פרסום רבעון 3'),t('First signal','התרעה ראשונה'),t('Target-year signal','התרעה בשנת היעד'),t('Earnings release','הודעת תוצאות'),t('Annual report','דוח שנתי')],s.map(r=>[bdi(r.name),link(r.origQ3_url,date(r.filed)),link(r.first_warning_url,tags()[r.first_warning_period]+' · '+date(r.first_warning)),link(r.first_target_url,date(r.first_target)),link(getRow('causes',r).exhibit,date(getRow('causes',r).release)),link(r.targetFY_url,date(r.targetFY_date))])));
 return intro(t('What did the filings actually say?','מה באמת נאמר בדוחות?'),explanation[group])+
 controls(select('story',t('Case collection','קבוצת מקרים'),storyOptions(),'wide'))+
 (group==='stations'?elections():(severe?box(t('Timing of the missed turns','תזמון המפנים שהוחמצו'),timing):'')+
 box(storyOptions()[group],rows.map((r,i)=>{
   const z=r[t('en','he')],lead=getRow('severe_timing',r);
   const sourceLabels=r.links.map(([label,url])=>{
     const heLabel={'IR':'הודעת חברה','Q1':'רבעון 1','Q2':'רבעון 2','Q3':'רבעון 3','FY':'דוח שנתי','Q1 +1':'רבעון 1 הבא','Q2 +1':'רבעון 2 הבא','Q3 +1':'רבעון 3 הבא','FY +1':'השנה הבאה'}[label];
     return link(url,he&&heLabel?heLabel:bdi(label));
   }).join(' · ');
   const section=(heading,body)=>`<h3>${heading}</h3><p>${esc(body)}</p>`;
   const text=section(t('Evidence at the time','המידע בזמן אמת'),z.signal)+section(t('What followed','מה קרה בהמשך'),z.then)+section(t('Investor check','מה לבדוק כמשקיע'),z.action);
   return more(`<bdi>${esc(r.name)}</bdi> <small>${bdi(r.date)}</small>`,`<div class="story">${text}
   <p class="sources">${sourceLabels}</p>${lead?button('case-'+key(r),t('Inspect the original decision','בדיקת ההחלטה המקורית')):''}</div>`,i===0);
 }).join('')+(group==='israel'?israel():'')));
}
function israel(){
 return `<h3>${t('Forecast vs reported, 2024','תחזית מול דיווח, 2024')}</h3>`+
 note(t('Each cell shows the estimate, then the reported figure. Millions in local reporting currency, except margin and diluted earnings per share.','בכל תא מוצגת תחזית ואחריה התוצאה. הסכומים במיליוני מטבע הדיווח, למעט שיעור הרווח והרווח המדולל למניה.'))+
 table(t('Israeli scenarios','תרחישים בישראל'),[t('Company','חברה'),t('Sales','מכירות'),t('Operating profit','רווח תפעולי'),t('Operating margin','שיעור רווח תפעולי'),t('Net profit','רווח נקי'),t('Diluted EPS','רווח מדולל למניה')],D.il_predictions.map((r,i)=>{
   const out=D.il_outcomes.find(x=>x.key===r.key),m=D.il_results.find(x=>x.key===r.key);
   return [bdi(D.stories.israel[i].name+' · '+r.units.split(' ')[0]),...['sales','op','margin_pp','net','dil_eps'].map(k=>bdi([r[k],k==='margin_pp'?m.margin24_pp:out[k]].map(v=>(+v).toFixed(2)+(k==='margin_pp'?'%':'')).join(' / ')))];
 }));
}

function australia(){
 const {au,am}=S;
 const methods={write:t('Write-offs','מחיקות'),asset:t('Contract work','עבודות חוזה'),overdue:t('Overdue balances','יתרות בפיגור'),warranty:t('Warranty additions','תוספות לאחריות')};
 const names={...methods,annual:t('Annual warning','התרעה שנתית'),union:t('Either warns','אחת מספיקה'),agree:t('Both warn','שתיהן מתריעות')};
 const sample=D.au_metrics.filter(r=>r.basis===au&&r.target==='event'&&Object.hasOwn(methods,r.method));
 const paired=D.au_paired.filter(r=>r.basis===au&&r.target==='event'&&r.reference==='annual'&&r.signal===am);
 const data=D.au_graded;
 return intro(t('A separate Australian test','בדיקה נפרדת באוסטרליה'),t('The independent reviewer froze 38 attempts for 19 issuers using 2008 and 2009 annual statements. The target is the second following fiscal year against the first. Annual amounts differ from US nine-month ratios. Keep these histories separate.','הבודק העצמאי קיבע 38 ניסיונות עבור 19 חברות מדוחות 2008 ו־2009. היעד הוא השנה השנייה לאחר הדוח מול השנה הראשונה. סכומים שנתיים שונים מיחסי תשעה חודשים בארה״ב. יש לשמור על ההפרדה.'))+
 controls(select('au',t('Operating profit basis','בסיס הרווח התפעולי'),{direct:t('Direct only','דיווח ישיר בלבד'),wider:t('Include reconstructed EBIT','כולל רווח תפעולי משוחזר')},'wide'),select('am',t('Signal','חיווי'),methods))+
 box(t('How much evidence survived?','כמה ראיות נותרו?'),note(t('Direct operating results yield 15 known outcomes. Allowing earnings before interest and tax reconstructed from pretax profit and financing items raises that to 30. Issuers repeat and two adjacent years share shocks.','בדיווח ישיר ידועות 15 תוצאות. הכללת רווח לפני ריבית ומס ששוחזר מרווח לפני מס ומסעיפי מימון מעלה את המספר ל־30. חברות חוזרות ושנים סמוכות חולקות זעזועים.'))+
 table(t('Australian factor results','תוצאות באוסטרליה'),[methodLabel(),issued(),graded(),correct(),caught(),missed(),falseLabel(),severeMiss(),t('Wilson floor','סף וילסון')],sample.map(r=>[methods[r.method],ratio(r.issued,38),r.n,r.correct,r.tp,r.fn,r.fp,r.severe_misses,pct(r.wilson_lower)]))+
 `<h3>${t('Matched to the annual warning','השוואה להתרעה שנתית באותם מקרים')}</h3>`+
 (paired.length?metrics(paired,r=>names[r.rule]):note(t('No matched calls.','אין חיוויים תואמים.')))+
 note(t('The broader overdue-balance signal gained three detections against the annual warning in 14 pairs. Excluding Downer and NRW erased all three gains. Two directly reported write-off outcomes gave zero correct calls. Reject adoption.','במדגם הרחב חובות בפיגור הוסיפו שלושה זיהויים לעומת ההתרעה השנתית ב־14 זוגות. ללא דאונר ו־NRW נעלמו כל שלושת הזיהויים. בשני המקרים עם דיווח ישיר ומידע על מחיקות, שתי ההחלטות היו שגויות. אין לאמץ את השיטות.')))+
 grid(box(t('Hills · missed loss','הילס · הפסד שהוחמץ'),`<p>${t('Write-offs fell from AUD 1.754m to 1.435m. The annual margin already warned. Impairments and closures accompanied a 12.47-point decline into loss.','המחיקות ירדו מ־1.754 ל־1.435 מיליון דולר אוסטרלי. השיעור השנתי כבר התריע. ירידות ערך וסגירות ליוו שחיקה של 12.47 נקודות אחוז ומעבר להפסד.')}</p>`),
 box(t('Brambles · false alarm','ברמבלס · התרעת שווא'),`<p>${t('Write-offs rose from USD 4.7m to 4.8m. The note separated previously combined movements. The later operating margin fell only 0.15 points.','המחיקות גדלו מ־4.7 ל־4.8 מיליון דולר אמריקאי. הביאור הפריד תנועות שהוצגו קודם יחד. בהמשך שיעור הרווח התפעולי ירד רק ב־0.15 נקודת אחוז.')}</p>`))+
 box(t('All 38 attempts','כל 38 הניסיונות'),table(t('Australian filings','דוחות אוסטרליים'),[t('Company','חברה'),t('Cutoff','מועד החלטה'),t('Input','מקור'),methods[am],t('Target end','סוף תקופת היעד'),t('Filing','פרסום'),t('Outcome','תוצאה'),t('Δ points','שינוי בנק׳ אחוז')],data.map(r=>{
  const ok=au==='wider'||r.proxy==='0';
  return [bdi(r.company),date(r.cutoff),link(r.url,date(r.announced)),warn(r[am]),date(r.target_end),link(r.result_url,date(r.result_published)),ok?eventLabel(r.event,r.severe):unknown(),ok?number(r.delta,2):'—'];
 })));
}

function returns(){
 const {scope,decline}=S;
 const labels={all:t('All warnings','כל ההתרעות'),dual:t('Two price histories','שתי סדרות מחירים'),separate:t('Separate or gross write-offs','מחיקות נפרדות או ברוטו'),silent:t('Both benchmarks quiet','שני המדדים שקטים'),dual_silent:t('Both quiet, two histories','שניהם שקטים ושתי סדרות')};
 const z=D.return_summary.find(r=>r.scope===scope&&r.decline===decline);
 const rows=D.returns.filter(r=>(scope==='all'||scope==='dual'&&r.two_quotes==='1'||scope==='silent'&&r.both_silent==='1'||scope==='dual_silent'&&r.both_silent==='1'&&r.two_quotes==='1'||scope==='separate'&&['gross','separate'].includes(r.scope))&&(decline==='all'||r.actual===decline));
 const heading=t('Common shares, split-adjusted USD','מניות רגילות, דולר מתואם לפיצולים');
 const cls=r=>({A:t('Class A','סוג A'),'NYSE common':'NYSE','common (GTN)':'GTN'}[r.share]||'');
 return intro(t('Cash won 11 times out of 23.','המזומן ניצח ב־11 מתוך 23 מקרים.'),
 t('Across all write-off ratio warnings, buying the shares earned a mean 15.93% after assumed costs. Avoiding every flagged share would have given up gains. This historical illustration cannot establish alpha.','בכל ההתרעות על עלייה ביחס המחיקות, קניית המניות הניבה בממוצע 15.93% לאחר עלויות משוערות. הימנעות מכל המניות שסומנו הייתה מוותרת על רווחים. הדוגמה ההיסטורית אינה מוכיחה תשואה עודפת.'))+
 controls(select('scope',t('Price and disclosure checks','בדיקות מחיר וגילוי'),labels,'wide'),select('decline',t('Later outcome','תוצאה מאוחרת'),{all:t('All outcomes','כל התוצאות'),'1':t('Decline','שחיקה'),'0':t('No event','אין אירוע')}))+
 box(labels[scope],stats(stat(ratio(z.cash_wins,z.n),t('Cash wins','ניצחונות למזומן')),stat(z.issuers,t('Issuers','חברות')),stat(number(z.mean_gross,2,'%'),t('Mean gross','ממוצע ברוטו')),stat(number(z.mean_net,2,'%'),t('Mean net','ממוצע נטו')),stat(number(z.median_net,2,'%'),t('Median net','חציון נטו')))+
 note(t('Each decision puts one dollar in the share at the next regular opening after the Q3 filing date or keeps it in cash at 0%. Sell at the final close of the following year. Include gross dividends without reinvestment. Net assumes 0.10% on each trade before tax.','בכל החלטה מושקע דולר במניה בפתיחת יום המסחר הבא אחרי דוח רבעון 3, או נשמר במזומן בריבית אפס. המכירה בנעילה האחרונה של השנה הבאה. דיבידנדים ברוטו נכללים ללא השקעה מחדש. נטו מניח עלות של 0.10% בכל צד, לפני מס.'))+
 `<h3>${heading}</h3>`+
 table(heading,[t('Security','נייר ערך'),t('Filing','דיווח'),t('Buy','קנייה'),t('Open','פתיחה'),t('Sell','מכירה'),t('Close','נעילה'),t('Dividends','דיבידנד'),t('Net','נטו'),t('Outcome','תוצאה'),t('Price','מחיר')],rows.map(r=>[
 `<bdi>${esc(r.entry_symbol+(r.entry_symbol===r.exit_symbol?'':' → '+r.exit_symbol))}</bdi> ${cls(r)}<small>${bdi(r.name)}</small>`,
 link(r.input_url,date(r.filed)),date(r.entry),number(r.open_split,3),date(r.exit),number(r.close_split,3),number(r.dividends,3),number(r.net_pct,2,'%'),link(r.outcome_url,eventLabel(r.actual,r.severe)),link(r.price_link,t('Series','סדרה'))]))+
 note(t('Only 12 of 23 have two price histories. The observations overlap. The trade clock begins after the filing, earlier than the December benchmark decision. Filtering by later decline uses hindsight. No execution or risk adjustment is implied.','רק ב־12 מתוך 23 יש שתי סדרות מחירים. התצפיות חופפות. המסחר מתחיל לאחר הדוח, מוקדם מהחלטת דצמבר. סינון לפי שחיקה מאוחרת נעשה בדיעבד. אין כאן הנחת ביצוע בפועל או תיקון לסיכון.')));
}
function growth(){
 const {gh,gm,gt,gp}=S;
 const risk={turn:t('Profit to loss','רווח להפסד'),cashflip:t('Operating cash turns negative','תזרים תפעולי הופך לשלילי'),stress2:t('Cash decline ≥ 2%','ירידת תזרים ≥ 2%'),stress5:t('Cash decline ≥ 5%','ירידת תזרים ≥ 5%'),stress10:t('Cash decline ≥ 10%','ירידת תזרים ≥ 10%'),lower_net:t('Lower net income','ירידה ברווח הנקי'),lower_op:t('Lower operating profit','ירידה ברווח התפעולי'),shortfall:t('Current asset shortfall','מחסור בנכסים שוטפים'),insolvent:t('8-K item 1.03','דיווח 8-K סעיף 1.03'),trigger:t('8-K item 2.04','דיווח 8-K סעיף 2.04')};
 const measures={sales:t('Sales growth · %','צמיחה במכירות · %'),opmargin:t('Operating margin · points','שיעור רווח תפעולי · נק׳ אחוז'),netmargin:t('Net margin · points','שיעור רווח נקי · נק׳ אחוז'),op:t('Operating profit · USD m','רווח תפעולי · מיליוני דולר'),net:t('Net income · USD m','רווח נקי · מיליוני דולר'),eps:t('Diluted EPS · USD','רווח מדולל למניה · דולר')};
 const panels={'q3+annual+trend+flat':t('With Cycle 17 trend','כולל מגמת מחזור 17'),'q3+annual+flat':t('Without trend','ללא מגמה'),...(gt==='opmargin'?{'fixed+q3+flat':t('Fixed overhead test','בדיקת הוצאות קבועות')}:{})};
 const errors=D.errors.filter(r=>r.horizon===gh&&r.metric===gt&&r.panel===gp);
 const unit=v=>number(has(v)?v/(['op','net'].includes(gt)?1e6:1):'',2);
 const quality=k=>metrics(D.quality.filter(r=>r.panel===gm&&r.target===k),undefined,false);
 return intro(t('Keep three questions separate','שלוש שאלות נפרדות'),t('A margin warning does not forecast sustainable cash generation or the size of a company’s growth. Use different outcomes and compare only matching observations.','התרעה על שחיקת שיעור הרווח אינה תחזית לתזרים בר־קיימא או לעוצמת הצמיחה. לכל שאלה תוצאה משלה, וההשוואות נעשות באותן תצפיות.'))+
 controls(select('gm',methodLabel(),choices(all),'wide'))+
 box(t('Other risks in the next full year','סיכונים נוספים בשנה המלאה הבאה'),
 note(t('Each row compares this signal with Q3. Cash declines are scaled by prior sales. A movement from profit to loss here requires only the sign change. An 8-K item measures a filing. Actual refinancing capacity and distress may remain unknown.','כל שורה משווה את החיווי לרבעון השלישי. הירידה בתזרים נמדדת ביחס למכירות אשתקד. מעבר להפסד נבדק כאן רק לפי שינוי הסימן. סעיף בדיווח 8-K מודד פרסום דיווח. יכולת המימון מחדש ומצוקה בפועל עשויות להישאר לא ידועות.'))+
 metrics(D.secondary.filter(r=>r.method===gm&&r.reference==='q3own'),r=>risk[r.target],false))+
 box(t('Can the company sustain positive results?','האם החברה יכולה להתמיד בתוצאות חיוביות?'),
 note(t('Failure means a nonpositive result in at least one of the next two years. Subtracting all cash investment in property and equipment is a stress measure. Sustainable owner earnings need maintenance costs, recurring capital needs, pricing power and evidence of returns on new investment.','כישלון הוא תוצאה שאינה חיובית באחת משתי השנים הבאות לפחות. ניכוי מלוא ההשקעה במזומן ברכוש קבוע הוא מבחן עומס. אומדן רווח לבעלים דורש עלויות תחזוקה, צורכי הון שוטפים, כוח תמחור וראיות לתשואה על השקעה חדשה.'))+
 more(t('Operating profit','רווח תפעולי'),quality('op_failure'),true)+more(t('Operating cash less capital spending','תזרים תפעולי בניכוי השקעות הוניות'),quality('fcf_failure')))+
 box(t('How large were the forecast errors?','מה היה גודל טעויות התחזית?'),
 controls(select('gh',horizon(),horizons()),select('gt',t('Reported change','שינוי מדווח'),measures,'wide'),select('gp',t('Matched methods','שיטות מותאמות'),panels))+
 note(periods()[gh])+
 table(measures[gt],[methodLabel(),graded(),t('Mean absolute error','טעות מוחלטת ממוצעת'),t('Median absolute error','טעות מוחלטת חציונית'),t('Mean bias','הטיה ממוצעת'),t('Direction correct','כיוון נכון')],errors.map(r=>[name(r.method),r.n,unit(r.mae),unit(r.median),unit(r.bias),r.directions]))+
 note(t('Bias is forecast minus actual. Extreme changes remain in the mean. Applying fixed overhead to repeated Q3 sales growth duplicates the revenue forecast exactly. Reported sales cannot establish organic growth without a comparable business perimeter.','הטיה היא תחזית פחות ביצוע בפועל. הממוצע כולל שינויי קיצון. הנחת עלויות קבועות וחזרה על צמיחת מכירות רבעון 3 משכפלת בדיוק את תחזית ההכנסות. ללא בסיס פעילות בר השוואה אי אפשר להסיק מהדיווח על צמיחה אורגנית.'))+
 button('israel',t('See the Israeli business forecasts','לתחזיות העסקיות בישראל')));
}
function limits(){
 const files=[
 ['stations.csv','TV sector','ענף הטלוויזיה'],['swings.csv','Advertising scenarios','תרחישי פרסום'],['revisit.csv','The original 69','69 המקוריות'],['memory.csv','Earlier-quarter checks','בדיקת רבעונים קודמים'],['finance/review.md','Financial review','בדיקה פיננסית'],['protocol.md','Historical protocol','פרוטוקול היסטורי'],['roster.csv','Roster','אוכלוסיית המחקר'],['predictions.csv','Frozen calls','תחזיות שקובעו'],['ledger.csv','Full graded ledger','יומן תוצאות מלא'],['inputs.csv','Original inputs','נתוני מקור'],['notes.csv','Note readings','קריאת ביאורים'],['common.csv','Common comparisons','מדגם משותף'],['pairs.csv','Matched pairs','זוגות תואמים'],['overlay.csv','Added warnings','תוספת התרעות'],['slices.csv','Subgroups','קבוצות משנה'],['omit.csv','Omissions','השמטות'],['severe_timing.csv','Severe timelines','צירי זמן חמורים'],['causes.csv','Release chronology','לוח הודעות'],['returns.csv','Return calculations','חישובי תשואה'],['finance/design_growth.md','Israeli scenarios','תרחישים בישראל'],['investors/README.md','Investor investigations','תחקירי משקיעים'],['qa/challenge/protocol.md','Independent protocol','פרוטוקול עצמאי'],['qa/challenge/paired.csv','Australian pairs','זוגות באוסטרליה']
 ];
 return intro(t('Keep v6. Reject every new trading rule.','משאירים את v6 ודוחים כל כלל מסחר חדש.'),
 t('No test establishes 75% reliable accuracy. No production, forecast or validation commitment changes. The 2,111 pending calls remain untouched.','אף מבחן אינו מבסס דיוק אמין של 75%. המערכת, התחזיות וכללי האימות נשארים ללא שינוי. 2,111 התחזיות הממתינות נותרו ללא שינוי.'))+
 grid(box(t('Use in due diligence','לבדיקת נאותות'),list([
 t('Reconcile old reserves with gross write-offs, recoveries and invoices still unpaid. Only an additional unreserved loss consumes future profit.','התאימו בין הפרשה קיימת, מחיקות ברוטו, גבייה וחובות שטרם שולמו. רק הפסד נוסף שלא הופרש פוגע ברווח עתידי.'),
 t('Test order cancellations, fixed-price work, guarantees and price resets against remaining cost and available credit.','בדקו ביטולי הזמנות, עבודות במחיר קבוע, ערבויות ועדכוני מחיר מול עלויות שנותרו ואשראי זמין.'),
 t('Look back at earlier quarters before treating a recovery as durable. Verify its funding.','בדקו רבעונים קודמים לפני שמניחים שהתאוששות תימשך. ודאו שיש לה מימון.')
 ])),box(t('Reject automatic use','לדחות שימוש אוטומטי'),list([
 t('Reject all 25 single-factor replacements, supplements and vetoes. Coverage is selective, results vary with samples and severe misses remain.','דחו את כל 25 הגורמים כתחליף, כתוספת או כמסנן אוטומטי. הכיסוי בררני, התוצאות משתנות לפי המדגם ונותרו החמצות חמורות.'),
 t('Keep v7, Cycles 17 and 18 experimental. The sector and history controls and fixed-cost projections are research comparisons only.','השאירו את v7 ואת מחזורים 17 ו־18 ניסיוניים. מדדי הענף והעבר ותחזית העלויות הקבועות מיועדים להשוואה מחקרית בלבד.'),
 t('Avoid fitted models on this small, repeatedly inspected history. The highest accuracy can come from never warning.','הימנעו מאימון מודלים על היסטוריה קצרה שנבדקה שוב ושוב. הדיוק הגבוה ביותר עשוי להתקבל דווקא ללא התרעות.')
 ])))+
 box(t('Evidence that could change the decision in Cycle 20','ראיות שעשויות לשנות את ההחלטה במחזור 20'),list([
 t('Freeze a test of earlier-quarter pressure followed by a quiet Q3. Include every recovery and healthy counterexample. Separate impairment exposure from customer cash risk.','קבעו מראש בדיקה של לחץ ברבעונים קודמים לפני רבעון שלישי שקט. כללו התאוששויות ודוגמאות נגדיות. הפרידו סיכון לירידת ערך מסיכון לגביית חוב.'),
 t('Use genuinely unseen groups and years with independent custody. Set acceptable false-alarm costs and severe-miss limits in advance. Test trading decisions separately using verifiable market terms.','השתמשו בקבוצות ובשנים שטרם נבדקו במשמורת עצמאית. הגדירו מראש עלות התרעות שווא ומגבלה על החמצות חמורות. בדקו בנפרד פעולות השקעה בתנאי מסחר הניתנים לאימות.'),
 t('Preserve at least 30 distinct eligible observations, at least 75% accuracy and a Wilson lower bound of at least 75%, plus every study-specific safeguard. This historical study earns no validation credit.','שמרו על 30 תצפיות כשירות נפרדות לפחות, דיוק של 75% לפחות וגבול וילסון תחתון של 75% לפחות, לצד כל דרישות המחקר הקיימות. המחקר ההיסטורי אינו מזכה באימות.')
 ]))+
 box(t('Audit files','קובצי ביקורת'),note(t('The report runs offline. Local research files require the complete study folder. Original filing and price links need internet access.','הדוח פועל ללא חיבור. קובצי המחקר דורשים את תיקיית המחקר המלאה. קישורים לדיווחים ולמחירים דורשים חיבור לאינטרנט.'))+
 `<div class="files">${files.map(([file,en,il])=>link('../'+file,t(en,il))).join('')}</div>`);
}

const pages={summary,compare:comparison,factors,explorer,cases:investigation,australia,returns,growth,limits};
function render(){
 document.documentElement.lang=t('en','he');
 document.documentElement.dir=t('ltr','rtl');
 document.title=title();
 $('#skip').textContent=t('Skip to report','דילוג לדוח');
 $('header').innerHTML=`<div class="mast wrap"><a class="brand" href="#summary">
 <svg aria-hidden="true" viewBox="0 0 34 34" width="34" height="34"><path d="M2 9h7v22H2zm11 8h7v14h-7zm11 6h7v8h-7z" fill="#89e0d6"/><path d="M3 3l14 8 13 4" fill="none" stroke="#ffb87f" stroke-width="3"/></svg>${title()}</a>
 <time datetime="2026-12-15" dir="ltr">15/12/2026</time><button id="lang" lang="${t('he','en')}">${t('עברית','English')}</button></div>
 <nav class="wrap" aria-label="${t('Report sections','פרקי הדוח')}">${Object.entries(tabs()).map(([k,v])=>`<a href="#${k}" ${page()===k?'aria-current="page"':''}>${v}</a>`).join('')}</nav>`;
 $('#main').innerHTML=pages[page()]();
 $('footer').innerHTML=`<div class="wrap row"><span>${t('Historical research · No live forecasts or trades','מחקר היסטורי · ללא תחזיות או מסחר בזמן אמת')}</span><a href="#summary">${tabs().summary}</a></div>`;
}
function openExplorer(options){
 Object.assign(S,resetFilters(),options);
 if(page()==='explorer'){render();$('#main').focus();window.scrollTo(0,0)}
 else location.hash='explorer';
}
function redrawResults(move=false){
 $('#results').innerHTML=results();
 if(move){$('#resultTitle').focus({preventScroll:true});$('#resultTitle').scrollIntoView({block:'start'})}
}
document.addEventListener('click',event=>{
 if(event.target.closest('.hero a[href="#cases"]'))S.story='severe';
 const btn=event.target.closest('button');
 if(!btn)return;
 const act=btn.dataset.do;
 if(btn.id==='lang'){
   const expanded=[...document.querySelectorAll('details')].map(d=>d.open);
   he=!he;
   render();
   document.querySelectorAll('details').forEach((d,i)=>{if(i<expanded.length)d.open=expanded[i]});
   $('#lang').focus({preventScroll:true});return;
 }
 if(act==='prior')openExplorer({em:'stream',eb:'q3own',escope:'old'});
 if(act==='quiet')openExplorer({em:page()==='factors'?S.fm:'wrate',escope:'quiet'});
 if(act==='matched')openExplorer({em:S.m==='controls'?'v6':S.m,eh:S.h,eg:'graded',eb:S.panel==='pair'?S.ref:'q3own',escope:S.panel});
 if(act==='reset')openExplorer({});
 if(act==='prev'||act==='next'){S.epage+=act==='next'?1:-1;redrawResults(true)}
 if(act==='israel'){S.story='israel';location.hash='cases'}
 if(act?.startsWith('case-')){
   const [,cik,ey]=act.split('-');
   openExplorer({em:'q3own',eb:'v6',query:cik,ey,eo:'severe'});
 }
});
document.addEventListener('input',event=>{
 if(event.target.id==='query'){S.query=event.target.value;S.epage=0;redrawResults()}
});
document.addEventListener('change',event=>{
 const el=event.target;
 if(el.tagName!=='SELECT')return;
 const k=el.id;
 S[k]=el.value;
 if(k.startsWith('e')){
   S.epage=0;
   if(k==='eh'){
     if(S.eh!=='future'&&S.escope==='old')S.escope='';
     if(S.eh==='q4'&&S.eo==='severe')S.eo='';
   }
   if(k==='eb'&&!S.eb){S.ef='';if(S.escope==='pair')S.escope=''}
   if((S.escope==='pair'||S.ef)&&!S.eb)S.eb=S.em==='q3own'?'v6':'q3own';
 }
 if(k==='panel'&&S.panel==='pair'&&S.m==='controls')S.m='v6';
 if(S.panel!=='pair'&&D.bench.includes(S.m))S.m='controls';
 if(S.m===S.ref)S.ref=S.m==='q3own'?'v6':'q3own';
 if(k==='gt'&&S.gt!=='opmargin'&&S.gp.startsWith('fixed'))S.gp='q3+annual+trend+flat';
 const top=el.getBoundingClientRect().top;
 $('#main').innerHTML=pages[page()]();
 const replacement=document.getElementById(k);
 replacement.focus({preventScroll:true});
 window.scrollBy(0,replacement.getBoundingClientRect().top-top);
});
window.addEventListener('hashchange',()=>{
 render();$('#main').focus({preventScroll:true});window.scrollTo(0,0);
});
render();
