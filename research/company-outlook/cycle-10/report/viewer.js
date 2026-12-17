"use strict";
const el = id => document.getElementById(id);
const study = JSON.parse(el("data").textContent);
const state = {he: new URLSearchParams(location.search).get("lang") === "he",
  sample:"final", candidate:"accel", year:"all", sic:"all", evidence:"all", kind:"all", index:0,
  panel:"forward", filter:"all", page:0, group:"final", guide:"MU", test:"accel", reference:"third", compareTo:"third"};
const t = (en, he) => state.he ? he : en;
const safe = value => String(value).replaceAll("&","&amp;").replaceAll("<","&lt;")
  .replaceAll(">","&gt;").replaceAll('"',"&quot;");
const b = x => `<bdi>${safe(x)}</bdi>`;
const set = (id, text) => {el(id).textContent = text};
const html = (id, text) => {el(id).innerHTML = text};
const fmt = (v, places = 2) => v.toLocaleString("en-US", {minimumFractionDigits:places, maximumFractionDigits:places});
const pct = v => Number.isFinite(v) ? b(fmt(100 * v) + "%") : missing();
const sign = v => (v < 0 ? "−" : v > 0 ? "+" : "") + fmt(Math.abs(v));
const external = (url, title) => `<a href="${safe(url)}" target="_blank" rel="noreferrer">${title} ↗</a>`;
const table = (label, head, rows) => `<table aria-label="${safe(label)}"><thead><tr>${
  head.map(s => `<th scope="col">${s}</th>`).join("")}</tr></thead><tbody>${rows.join("")}</tbody></table>`;
const row = (label, value) => `<div class="row"><span>${label}</span><span>${value}</span></div>`;
const cell = (label, value, cls = "") => `<td class="${cls}" data-label="${safe(label)}">${value}</td>`;
const pageSize = 7;
const methods = ["v6","third","growth","margin","both","nine","persistence","neutral"];
function previous(){
  return {
    v6:t("Annual v6","גרסה 6 השנתית"),third:t("Q3 alone","רבעון שלישי בלבד"),
    growth:t("v6 + Q3 sales growth","גרסה 6 וצמיחת מכירות רבעונית"),
    margin:t("v6 + Q3 net margin","גרסה 6 ושיעור רווח נקי רבעוני"),
    both:t("v6 + both signals","גרסה 6 ושני המדדים"),nine:t("First nine months","תשעת החודשים הראשונים"),
    persistence:t("Repeat prior year","חזרה על השנה הקודמת"),neutral:t("Always neutral","תמיד ניטרלי"),
    annualMargin:t("v6 with net margin check","גרסה 6 ובדיקת שיעור הרווח הנקי"),
    operating:t("v6 with operating margin check","גרסה 6 ובדיקת שיעור הרווח התפעולי"),
    cash:t("v6 with cash flow check","גרסה 6 ובדיקת תזרים"),
    repeatCash:t("Repeat with cash flow check","חזרה עם בדיקת תזרים"),
    repeatMargin:t("Repeat with margin change check","חזרה עם בדיקת השינוי בשיעור הרווח"),
    other_peers:t("v6 with peers ordered by issuer ID","גרסה 6 בהשוואה לפי מזהה מנפיק"),
    sales:t("Sales growth check","בדיקת צמיחה במכירות"),
    earnings:t("Earnings growth check","בדיקת צמיחה ברווח"),
    leverage:t("Debt to sales check","בדיקת יחס חוב למכירות"),
    liquidity:t("Liquidity check","בדיקת נזילות"),
    change:t("Net margin change check","בדיקת שינוי בשיעור הרווח הנקי"),
    service:t("Interest coverage check","בדיקת כיסוי ריבית"),
    sector:t("Cash check by industry","בדיקת תזרים לפי ענף"),
    cycle:t("Cash check by unemployment","בדיקת תזרים לפי רמת האבטלה")
  };
}
function direction(v){
  const text = {positive:t("Positive","חיובי"),neutral:t("Neutral","ניטרלי"),
    negative:t("Negative","שלילי"),up:t("Up","עלייה"),down:t("Down","ירידה"),flat:t("Flat","יציב")};
  return v ? `<b class="${v}">${text[v]}</b>` : t("Unavailable","לא זמין");
}
function options(id, values){
  html(id, (Array.isArray(values)?values:Object.entries(values)).map(([key, title]) =>
    `<option value="${key}">${safe(title)}</option>`).join(""));
  el(id).value = state[id];
}
function panels(){
  return {
    ...newGroups(),
    software:t("Sales · Software","מכירות · תוכנה"),
    holiday:t("Sales · Holiday quarter","מכירות · עונת החגים"),
    "q1-original":t("Q1 2027 · Original","רבעון 1 בשנת 2027 · מקור"),
    "q1-screened":t("Q1 2027 · Screened","רבעון 1 בשנת 2027 · סינון"),
    "q2-original":t("Q2 2027 · Original","רבעון 2 בשנת 2027 · מקור"),
    "q2-screened":t("Q2 2027 · Screened","רבעון 2 בשנת 2027 · סינון"),
    "annual-original":t("FY2026 · Original","שנת 2026 · מקור"),
    "annual-screened":t("FY2026 · Screened","שנת 2026 · סינון")
  };
}

const missing = () => t("Unavailable","לא זמין");
const baseline = study.bases;
const variants = study.tests;
const classes = ["positive","neutral","negative"];
const latest = study.rows.filter(r=>r.sample.startsWith("forward"));
const archive = study.rows.filter(r=>!r.sample.startsWith("forward"));
const count = n => b(fmt(n,0));
const hits = (rows,m) => rows.filter(r=>r.actual&&r.calls[m]===r.actual).length;
const graded = (r,m) => Boolean(r.actual&&r.calls[m]);
const severe = (r,m) => graded(r,m)&&r.calls[m]!==r.actual&&r.actual!=="neutral"&&r.calls[m]!=="neutral";
const dataRow = (title,headers,fields,cls="") =>
  `<tr class="${cls}"><th scope="row">${title}</th>${fields.map((v,i)=>cell(headers[i+1],v)).join("")}</tr>`;
function labels(){
  return {...previous(),
    growth:t("v6 + Q3 growth","גרסה 6 וצמיחה ברבעון 3"),
    margin:t("v6 + Q3 net margin","גרסה 6 ורווחיות ברבעון 3"),
    accel:t("Sales acceleration","האצה בצמיחת המכירות"),
    net:t("Net margin trend","מגמת שיעור הרווח הנקי"),
    operating:t("Operating margin trend","מגמת שיעור הרווח התפעולי"),
    cash:t("Cash and earnings","תזרים ורווח"),
    stability:t("Current ratio","יחס שוטף"),debt:t("Interest coverage","כיסוי ריבית"),
    industry:t("Industry growth","צמיחת הענף"),
    scope:t("Comparable reports","דוחות בני השוואה"),
    abstain:t("Q3 and nine months agree","הסכמה עם תשעה חודשים")};
}
function samples(){
  const values = {final:t("Q1 · Final","רבעון 1 · סופי"),early:t("Q1 · Early","רבעון 1 · מוקדם"),
    q3final:t("Q3 · Final","רבעון 3 · סופי"),q3early:t("Q3 · Early","רבעון 3 · מוקדם"),
    known:t("Q1 · Known in cycle 8","רבעון 1 · ידוע מסבב 8")};
  return Object.fromEntries(Object.entries(values).filter(([key])=>archive.some(r=>r.sample===key)));
}
function newGroups(){
  const groups={forward:t("Q1 · New US","רבעון 1 · ארה״ב"),
    forwardMix:t("Q1 · New, mixed","רבעון 1 · קבוצה מעורבת"),
    forwardExt:t("Q1 · Quarterly only","רבעון 1 · רבעוני בלבד")};
  return Object.fromEntries(Object.entries(groups).filter(([key])=>latest.some(r=>r.sample===key)));
}
function describe(model){
  return {
    accel:t("Move Q3’s sales growth gap by half its change since Q2. Keep Q3 net margin.",
      "מוסיפים לפער בצמיחת המכירות ברבעון השלישי מחצית מהשינוי בו מאז הרבעון השני. שיעור הרווח הנקי נשאר קבוע."),
    net:t("Add half the change in the net margin gap since Q2 to the Q3 net margin gap. Keep Q3 growth.",
      "מוסיפים לפער בשיעור הרווח הנקי ברבעון השלישי מחצית מהשינוי בו מאז הרבעון השני. הצמיחה נשארת קבועה."),
    operating:t("Add half the change in the operating margin gap since Q2 to the Q3 net margin gap. Keep Q3 growth.",
      "מוסיפים לפער בשיעור הרווח הנקי ברבעון השלישי מחצית מהשינוי בפער בשיעור הרווח התפעולי מאז הרבעון השני. הצמיחה נשארת קבועה."),
    cash:t("Use neutral when the nine-month gap in cash flow less profit, as a share of sales, points against Q3.",
      "עוברים לניטרלי כשהפער בתזרים מפעילות שוטפת בניכוי רווח, ביחס למכירות בתשעת החודשים, מנוגד לכיוון הרבעון השלישי."),
    debt:t("Use neutral when the gap in operating profit per unit of interest expense points against Q3.",
      "עוברים לניטרלי כשהפער ביחס שבין רווח תפעולי להוצאות ריבית מנוגד לכיוון הרבעון השלישי."),
    stability:t("Use neutral when the current ratio gap points against Q3.",
      "עוברים לניטרלי כשהפער ביחס השוטף מנוגד לכיוון הרבעון השלישי."),
    industry:t("Use neutral when median peer sales growth points against Q3.",
      "עוברים לניטרלי כשחציון צמיחת המכירות של חברות ההשוואה מנוגד לכיוון הרבעון השלישי."),
    scope:t("Withhold Q3 when a transaction, discontinued earnings or missing or inconsistent sales evidence raises a comparability concern.",
      "נמנעים מתחזית כשעסקה, רווח מפעילות שהופסקה או נתוני מכירות חסרים או סותרים מעלים ספק לגבי ההשוואה."),
    abstain:t("Forecast only when Q3 and the first nine months give the same direction.",
      "נותנים תחזית רק כשהרבעון השלישי ותשעת החודשים הראשונים מצביעים על אותו כיוון.")
  }[model];
}
function measure(rows,m){
  const n=rows.length, correct=hits(rows,m), reversals=rows.filter(r=>severe(r,m)).length;
  const errors=classes.map(label=>{
    const matched=rows.filter(r=>r.actual===label);
    const tp=hits(matched,m), fp=rows.filter(r=>r.calls[m]===label&&r.actual!==label).length;
    const fn=matched.length-tp;
    return {label,total:matched.length,tp,fp,fn,recall:tp/matched.length,f1:2*tp/(2*tp+fp+fn)};
  });
  return {n,correct,reversals,accuracy:correct/n,errors,
    balanced:errors.reduce((s,x)=>s+x.recall,0)/3,
    f1:errors.reduce((s,x)=>s+x.f1,0)/3};
}
function bar(v, text=pct(v)){
  return Number.isFinite(v)?`<div class="bar"><span class="rail" aria-hidden="true"><i style="width:${100*v}%"></i></span>${text}</div>`:missing();
}
function comparison(rows){
  const m=state.candidate, names=labels();
  const gradedRows=rows.filter(r=>r.actual), avail=rows.filter(r=>r.calls[m]);
  const matched=avail.filter(r=>r.actual), n=matched.length, total=rows.length;
  const known=state.sample==="known", q3=state.sample.startsWith("q3");
  const exposed=rows.filter(r=>r.actual&&r.flags.includes("exposed")).length;
  displayEffects(rows);
  const sampleNote=known?t("All these Q1 outcomes were already studied in cycle 8.","כל התוצאות האלה לרבעון הראשון כבר נחקרו בסבב 8."):
    t(`These historical forecasts target the following Q${q3?3:1}. Earlier records contain explicit figures for ${exposed} of the ${gradedRows.length} reported cases.`,
      `התחזיות ההיסטוריות מתייחסות לרבעון ${q3?3:1} בשנה הבאה. ב־${exposed} מתוך ${gradedRows.length} המקרים עם תוצאה נמצאו נתונים מפורשים במחקרים קודמים.`);
  const annual=(!known&&!q3)?t(" These companies lack complete annual v6 inputs."," לחברות האלה חסרים נתונים לחישוב גרסה 6 השנתית."):"";
  const strict=gradedRows.filter(r=>r.strict).length;
  const skipped=gradedRows.filter(r=>r.calls.third&&!r.calls[m]);
  const cost=skipped.length?t(` Q3 alone matched ${hits(skipped,"third")} and reversed ${skipped.filter(r=>severe(r,"third")).length} of the ${skipped.length} graded cases omitted by this method.`,
    ` מתוך ${skipped.length} תוצאות שעבורן לא ניתנה תחזית בשיטה זו, לפי הרבעון השלישי לבדו היו ${hits(skipped,"third")} הצלחות ו־${skipped.filter(r=>severe(r,"third")).length} היפוכי כיוון.`):"";
  const evidence=known?"":t(` The strict check of stored extracts also excludes related aggregates, amounts recoverable by subtraction, reused filings and overlapping inputs. It retains ${strict} of the ${gradedRows.length} graded cases in this selection.`,
    ` הסינון המחמיר בקבצים השמורים מסיר גם נתונים מצטברים, סכומים שאפשר לשחזר בחיסור, דוחות שכבר היו בשימוש ונתוני קלט חופפים. הוא משאיר ${strict} מתוך ${gradedRows.length} המקרים עם תוצאה בבחירה הנוכחית.`);
  const coverage=t(`${avail.length} forecasts for ${total} cases. Results available for ${n} forecasts.`,
    `ניתנו ${avail.length} תחזיות ב־${total} מקרים. ל־${n} תחזיות יש תוצאה מתאימה לבדיקה.`);
  html("insight",`<div class="recap"><div><strong>${names[m]}.</strong> ${describe(m)}</div><div><strong>${coverage}</strong> ${sampleNote}${annual}</div></div>`);
  const summary=measure(matched,m);
  const titles=[t("Method","שיטה"),t("Hits / graded","נכונות / נבדקו"),t("Accuracy","דיוק"),t("Balanced","דיוק מאוזן"),t("Macro F1","ממוצע F1"),t("Reversals","היפוכים")];
  const unavailableBaselines=baseline.filter(k=>!rows.some(r=>r.calls[k]));
  const shown=[m,...baseline.filter(k=>!unavailableBaselines.includes(k))];
  const rendered=shown.map(k=>{
    const subset=matched.filter(r=>r.calls[k]);
    if(!subset.length) return `<tr><th scope="row">${names[k]}</th><td colspan="5" class="none">${t("No matched results","אין תוצאות משותפות")}</td></tr>`;
    const stat=k===m?summary:measure(subset,k);
    return `<tr data-model="${k}" class="${k===m?"chosen":""}"><th scope="row">${names[k]}</th>
      ${cell(titles[1],b(`${stat.correct} / ${stat.n}`))}${cell(titles[2],bar(stat.accuracy),"barcell")}
      ${cell(titles[3],pct(stat.balanced))}${cell(titles[4],pct(stat.f1))}${cell(titles[5],count(stat.reversals))}</tr>`;
  });
  html("plot",n?table(t("Matched historical outcomes","תוצאות היסטוריות משותפות"),titles,rendered):
    `<p class="warn">${t("No forecasts with results for this selection. Try a different method or earlier evidence filter.","אין תחזיות עם תוצאות בבחירה זו. אפשר לשנות שיטה או את הסינון לפי נתונים קודמים.")}</p>`);
  set("key",t("Each reference uses only outcomes shared with the selected method. Bars run from 0 to 100%. A reversal is a positive forecast with a negative outcome or vice versa.",
    "כל שיטת השוואה נבדקת רק בתוצאות המשותפות לה ולשיטה שנבחרה. העמודות נעות בין 0 ל־100 אחוז. היפוך הוא תחזית חיובית ותוצאה שלילית או להפך."));
  if(unavailableBaselines.length&&total)el("key").textContent+=" "+t("Unavailable here · ","לא זמין כאן · ")+
    unavailableBaselines.map(k=>names[k]).join(", ")+". "+t("For a comparison with annual v6, choose the Q3 or known Q1 sample.",
    "להשוואה עם גרסה 6 השנתית בוחרים במדגם של רבעון 3 או במדגם המוכר של רבעון 1.");
  el("key").textContent+=cost+evidence;
  el("matrix").hidden=!n;
  el("matrix").querySelector("summary").textContent=t("Errors by direction and method","טעויות לפי כיוון ושיטה");
  const header=[t("Method","שיטה"),t("Actual","בפועל"),t("Correct","נכונות"),t("False positives","זיהוי שגוי"),t("False negatives","החמצות")];
  html("classes",`<p>${t("A false positive assigns the class incorrectly. A false negative misses an actual case of that class. Balanced accuracy averages recall across the three classes. Macro F1 averages their F1 scores. Undefined averages stay unavailable.",
    "זיהוי שגוי משייך תוצאה לכיוון הזה בטעות. החמצה היא תוצאה בכיוון הזה שהתחזית פספסה. דיוק מאוזן הוא ממוצע שיעורי הזיהוי בכל שלושת הכיוונים. ציון F1 מחושב לכל כיוון בנפרד ואז ממוצע. ממוצע שאינו מוגדר אינו מוצג.")}</p>`+
    classes.map((label,index)=>`<h3>${direction(label)}</h3>`+table(labelText(label),header,
      shown.flatMap(k=>{
        const subset=matched.filter(r=>r.calls[k]);
        if(!subset.length) return [];
        const s=measure(subset,k).errors[index];
        return [dataRow(names[k],header,[s.total,s.tp,s.fp,s.fn].map(count),k===m?"chosen":"")];
      }))).join(""));
}
const labelText = key => ({positive:t("Positive","חיובי"),neutral:t("Neutral","ניטרלי"),negative:t("Negative","שלילי")})[key];

function fill(id,title,values){
  el(id).previousElementSibling.textContent=title;
  if(values) options(id,values);
}
function page(list, pageNumber, id, ledger, status, total, entryFn, preserve){
  const opened=new Set(preserve?[...el(ledger).querySelectorAll("details[open]")].map(d=>d.dataset.id):[]);
  const subset=list.slice(pageNumber*pageSize,(pageNumber+1)*pageSize);
  const pages=Math.ceil(list.length/pageSize);
  const pager=el(id), [prev,next]=pager.querySelectorAll("button");
  pager.hidden=pages<=1;
  prev.textContent=t("Previous","הקודם");
  next.textContent=t("Next","הבא");
  prev.disabled=pageNumber===0;
  next.disabled=pageNumber>=pages-1;
  const progress=t(`Page ${pageNumber+1} of ${pages}`,`עמוד ${pageNumber+1} מתוך ${pages}`);
  pager.querySelector("span").textContent=progress;
  set(status,t(`${list.length} of ${total} records. Open a row for details and filings.`,
    `${list.length} מתוך ${total} רשומות. אפשר לפתוח שורה לפרטים ולדוחות המקוריים.`)+(pages>1?" "+progress:""));
  html(ledger,subset.length?subset.map(r=>entryFn(r,opened)).join(""):
    `<p class="warn">${t("No matches. Clear the filters or choose another group.","אין תוצאות מתאימות. אפשר לנקות את המסננים או לבחור קבוצה אחרת.")}</p>`);
}
function modelInput(r,model){
  const i=r.inputs;
  const shift=(g,prior)=>Number.isFinite(g)&&Number.isFinite(prior) ? 0.5*(g-prior) : null;
  const pp=n=>Number.isFinite(n)?b(sign(n)):missing();
  const adjusted=(initial,delta)=>Number.isFinite(initial)&&Number.isFinite(delta)?pp(initial+delta):missing();
  const text={
    accel:()=>t("Growth gap after adjustment","פער צמיחת המכירות אחרי ההתאמה")+" "+adjusted(i.g3,shift(i.g3,i.g2)),
    net:()=>t("Net margin gap after adjustment","פער שיעור הרווח הנקי אחרי ההתאמה")+" "+adjusted(i.m3,shift(i.m3,i.m2)),
    operating:()=>t("Net margin gap after adjustment","פער שיעור הרווח הנקי אחרי ההתאמה")+" "+adjusted(i.m3,shift(i.o3,i.o2)),
    cash:()=>t("Cash less profit gap","פער התזרים בניכוי רווח")+" "+pp(i.cash),
    debt:()=>t("Interest coverage gap, times","פער ביחס כיסוי הריבית, במכפלות")+" "+pp(i.debt),
    stability:()=>t("Current ratio gap, times","פער ביחס השוטף, במכפלות")+" "+pp(i.stability),
    industry:()=>t("Peer growth, %","צמיחת חברות ההשוואה באחוזים")+" "+pp(i.industry),
    scope:()=>r.calls.scope?t("No exclusion triggered.","לא הופעל כלל פסילה."):t("Withheld for comparability review.","התחזית לא ניתנה בגלל ספק לגבי ההשוואה."),
    abstain:()=>t("Nine months","תשעה חודשים")+" "+direction(r.calls.nine)
  };
  return text[model]();
}
function withhold(r,k){
  return !r.calls[k]&&(k==="scope"||k==="abstain");
}
function forecast(r,k){
  return withhold(r,k)?t("Withheld","ללא תחזית"):direction(r.calls[k]);
}
function original(cik,name,links){
  const names={annual:t("Annual","שנתי"),q2:t("Q2","רבעון 2"),q3:t("Q3","רבעון 3"),outcome:t("Outcome","תוצאה")};
  const papers=Object.entries(links||{}).filter(([k,url])=>url&&names[k]);
  return `<div class="issuer"><div><div class="name" dir="ltr">${safe(name||cik)}</div>
    ${name?`<small>${t("Issuer ID","מזהה מנפיק")} ${b(cik)}</small>`:""}</div>
    <div>${papers.map(([k,url])=>external(url,names[k])).join("")}</div></div>`;
}
function caseEntry(r,opened,model=state.candidate){
  const pending=r.sample.startsWith("forward"), q3=r.sample.startsWith("q3");
  const period=(q3?t("Q3","רבעון 3"):t("Q1","רבעון 1"))+" "+(+r.year+1);
  const id=r.sample+"-"+r.year+"-"+r.cik;
  const names=labels(), i=r.inputs, unavailable=t("Ungraded","ללא תוצאה");
  const small=[b(r.as_of||r.year),safe(period),t("SIC","ענף")+" "+b(r.sic)].join(" · ");
  const cols=quick(t("Q3","רבעון 3"),direction(r.calls.third))+
    quick(pending?t("Acceleration","האצה"):t("Test","שיטה נבדקת"),forecast(r,model))+
    (pending?quick(t("v6","גרסה 6"),direction(r.calls.v6)):
     quick(t("Outcome","תוצאה"),r.actual?direction(r.actual):unavailable));
  const gap=(label,key,suffix="")=>row(label,Number.isFinite(i[key])?b(sign(i[key])+suffix):missing());
  const metrics=gap(t("Sales growth · Q2","צמיחת מכירות · רבעון 2"),"g2")+
    gap(t("Sales growth · Q3","צמיחת מכירות · רבעון 3"),"g3")+
    gap(t("Net margin · Q2","שיעור רווח נקי · רבעון 2"),"m2")+
    gap(t("Net margin · Q3","שיעור רווח נקי · רבעון 3"),"m3")+
    gap(t("Growth · nine months","צמיחה · תשעה חודשים"),"gn")+
    gap(t("Net margin · nine months","שיעור רווח נקי · תשעה חודשים"),"mn")+
    gap(t("Operating margin · Q2","שיעור רווח תפעולי · רבעון 2"),"o2")+
    gap(t("Operating margin · Q3","שיעור רווח תפעולי · רבעון 3"),"o3")+
    gap(t("Cash less profit / sales","תזרים בניכוי רווח ביחס למכירות"),"cash")+
    gap(t("Interest coverage · times","כיסוי ריבית · במכפלות"),"debt","×")+
    gap(t("Current ratio · times","יחס שוטף · במכפלות"),"stability","×")+
    gap(t("Peer sales growth · median","צמיחת מכירות בחברות ההשוואה · חציון"),"industry","%")+
    (!pending?gap(t("Reported growth gap","פער הצמיחה בפועל"),"actual_g")+gap(t("Reported margin gap","פער הרווחיות בפועל"),"actual_m"):"");
  const val=t("Percentage points from the peer median unless marked. Display values are rounded. The full figures determine direction.",
    "הפערים מוצגים בנקודות אחוז מחציון חברות ההשוואה, אלא אם צוין אחרת. הערכים מעוגלים לתצוגה. הכיוון נקבע לפי הנתונים המלאים.");
  const title=t("Report date cutoff","מועד חיתוך המידע")+" "+b(r.as_of||r.year)+" · "+t("Forecast for ","תחזית ל־")+period+". ";
  const open=t("Pending. Check the first original filing for every company.","ממתינים לתוצאה. יש לבדוק את הדוח המקורי הראשון של כל חברה.");
  const result=pending?open:!r.actual?t("A missing or incompatible result for a member prevents grading.",
    "תוצאה חסרה או בלתי מתאימה אצל אחת החברות מונעת בדיקה."):
    !r.calls[model]?t("The method made no call. This result is excluded from its accuracy.","השיטה לא נתנה תחזית. תוצאה זו לא נכללת בחישוב הדיוק שלה."):
    severe(r,model)?t("The actual direction was the opposite.","הכיוון בפועל היה הפוך."):
    r.calls[model]===r.actual?t("The forecast matched the actual direction.","התחזית התאימה לכיוון בפועל."):
    t("The call missed. One direction was neutral.","התחזית החטיאה. אחד הכיוונים היה ניטרלי.");
  const reasons={missing_half:t("missing or inconsistent half-year data","נתוני מחצית חסרים או סותרים"),
    discontinued:t("reported income or loss from discontinued operations","רווח או הפסד מפעילות שהופסקה"),
    deal:t("acquisition or sale above the screen threshold","רכישה או מכירה מעל הסף שנקבע"),
    sales_bridge:t("sales do not reconcile","פער במכירות המדווחות")};
  const reason=r.flags.filter(k=>Object.hasOwn(reasons,k)).map(k=>reasons[k]).join(", ");
  const whyMissing={no_original:t("no eligible original filing","אין דוח מקורי מתאים"),
    missing_or_conflicting_sales:t("sales missing or conflicting","נתוני מכירות חסרים או סותרים"),
    missing_or_conflicting_income:t("net income missing or conflicting","נתוני רווח נקי חסרים או סותרים"),
    sales_basis:t("inconsistent sales basis","בסיס מכירות לא אחיד"),
    wrong_period:t("wrong reporting period","תקופת דיווח שונה"),
    report_date:t("report date mismatch","תאריך הדוח אינו מתאים")};
  const omitted=(study.gaps[id]||[]).map(([cik,key])=>
    `<p class="flag">${t("Issuer","מנפיק")} ${b(cik)} · ${whyMissing[key]}</p>`).join("");
  const event=r.flags.includes("event")?`<p class="flag">${t("Check comparability in the filings. The screen cannot measure the financial impact.",
    "יש לבדוק את בסיס ההשוואה בדיווחים. הבדיקה אינה מודדת את היקף ההשפעה הכספית.")} ${reason}</p>`:"";
  const limited=!pending&&r.sample!=="known"&&!r.flags.includes("exposed")?(r.strict?
    (r.isolated?t("Retained after both the stored data check and the additional recruitment exclusion. This is historical evidence.",
       "המקרה נותר אחרי בדיקת הקבצים ואחרי הסינון הנוסף של חברות שנבדקו לצירוף למחקר. זוהי תוצאה היסטורית."):
       t("The stored data check passed. The broader review also considers interim figures examined during recruitment.",
       "המקרה עבר את בדיקת הקבצים השמורים. בבדיקה המורחבת מביאים בחשבון גם נתוני ביניים שנבדקו בעת בחירת חברות.")):
    t("No explicit quarter amount in earlier extracts. The stricter check found related data.","לא נמצא סכום רבעוני מפורש במחקר קודם. מידע חופף מנע עמידה בסינון המחמיר.")):"";
  const known=!pending&&(r.flags.includes("exposed")||r.sample==="known")?`<p class="flag">${t("Earlier research already contained evidence about this outcome.",
    "מחקר קודם כבר כלל מידע על התוצאה.")}</p>`:"";
  const record=[model,...baseline,...variants.filter(k=>k!==model)].map(k=>row(names[k],forecast(r,k))).join("");
  const members=original(r.cik,r.name,r.links)+`<h3>${t("Fixed peers","חברות ההשוואה שנקבעו מראש")}</h3>`+
    r.peers.map((cik,j)=>original(cik,r.peerNames?.[j],r.peerLinks?.[j])).join("");
  return `<details class="entry" data-id="${safe(id)}" ${opened.has(id)?"open":""}>
    <summary><span class="name" dir="ltr">${safe(r.name)}<small dir="auto">${small}</small></span><span class="quick">${cols}</span></summary>
    <div class="detail"><p class="why">${title}<strong>${names[model]}</strong> · ${modelInput(r,model)} · ${result}</p>
    <div><h3>${t("Forecasts","תחזיות")}</h3>${record}
    ${Number.isFinite(i.v6)?row(t("Annual v6 score out of 100","ציון גרסה 6 השנתי מתוך 100"),b(fmt(i.v6,1))):""}
    <h3>${t("Original SEC filings","דיווחים מקוריים לרשות האמריקאית")}</h3>${members}</div>
    <div><h3>${t("Gaps against peers","פערים מול חברות ההשוואה")}</h3><p class="note">${val}</p>${metrics}${omitted}${pending?comparability(r):""}${event}${known}${limited?`<p class="note">${limited}</p>`:""}
    <p class="note">${describe(model)}</p></div></div></details>`;
}
function searchMatch(r,query){
  return [r.name,r.cik,...r.peers,...(r.peerNames||[])].some(s=>s&&s.toLowerCase().includes(query));
}
function companies(rows,preserve=false){
  const m=state.candidate, query=el("find").value.trim().toLowerCase();
  const filter={all:()=>true,severe:r=>severe(r,m),miss:r=>graded(r,m)&&r.actual!==r.calls[m],
    disagreement:r=>r.calls[m]&&r.calls[m]!==r.calls.third,noCall:r=>!r.calls[m],missing:r=>!r.actual,
    clear:r=>!r.flags.includes("exposed")&&r.sample!=="known",event:r=>r.flags.includes("event")};
  const records=rows.filter(r=>searchMatch(r,query)&&filter[state.kind](r));
  page(records,state.index,"pages","cases","status",rows.length,caseEntry,preserve);
}
function prior(r){
  if(state.evidence==="isolated")return r.isolated;
  return state.evidence==="all"||(state.evidence==="strict"?r.strict:!r.flags.includes("exposed"));
}
function cohort(){
  return archive.filter(r=>r.sample===state.sample&&prior(r)&&(state.year==="all"||state.year===String(r.year))&&
    (state.sic==="all"||state.sic===r.sic));
}
function results(preserve=false){
  el("exposureBox").hidden=state.sample==="known";
  fill("evidence",t("Earlier evidence","נתונים קודמים"),{
    all:t("All cases","כל המקרים"),clear:t("No direct figures","ללא נתונים מפורשים"),strict:t("Strict · stored data","מחמיר בקבצים"),
    ...(state.sample==="final"?{isolated:t("Plus interim checks","כולל בדיקות הביניים")}:{})});
  const full=archive.filter(r=>r.sample===state.sample&&prior(r));
  const choices=(key,rows)=>[...new Set(rows.map(r=>String(r[key])))].sort().map(n=>[n,n]);
  fill("sample",t("Historical sample","מדגם היסטורי"),samples());
  fill("candidate",t("Quarterly method","שיטה רבעונית"),variants.map(m=>[m,labels()[m]]));
  fill("year",t("Forecast year","שנת התחזית"),[["all",t("All years","כל השנים")],...choices("year",full)]);
  if(el("year").selectedIndex<0)el("year").value=state.year="all";
  const byYear=full.filter(r=>state.year==="all"||String(r.year)===state.year);
  fill("sic",t("Industry · SIC","ענף · קוד סיווג"),[["all",t("All industries","כל הענפים")],...choices("sic",byYear)]);
  if(el("sic").selectedIndex<0)el("sic").value=state.sic="all";
  fill("find",t("Find a company or peer","חיפוש חברה או חברה להשוואה"));
  el("find").placeholder=t("Name or SEC identifier","שם או מזהה מנפיק");
  fill("kind",t("Show records","הצגת רשומות"),{
    all:t("All records","כל הרשומות"),severe:t("Severe reversals","היפוכים חמורים"),miss:t("All misses","כל ההחטאות"),
    disagreement:t("Different from Q3","כיוון שונה מרבעון 3"),noCall:t("No forecast","ללא תחזית"),
    missing:t("No result","ללא תוצאה"),event:t("Comparability flags","סומנו לבדיקת ההשוואה"),
    ...(state.sample==="known"?{}:{clear:t("No explicit prior figures","ללא נתונים מפורשים בעבר")})});
  set("clear",t("Clear filters","ניקוי מסננים"));
  const rows=cohort();
  comparison(rows);
  set("companiesTitle",t("Company records","נתוני החברות")+" · "+labels()[state.candidate]);
  companies(rows,preserve);
}

function displayEffects(rows){
  const names=labels();
  const title=t("Compare all nine tests with one reference","השוואה של כל תשע הבדיקות לשיטה אחת");
  el("effects").querySelector("summary").textContent=title;
  const valid=baseline.filter(k=>rows.some(r=>graded(r,k)));
  el("effects").hidden=!valid.length;
  if(!valid.length)return;
  if(!valid.includes(state.compareTo))state.compareTo=valid[0];
  const ref=state.compareTo;
  fill("compareTo",t("Reference","שיטת השוואה"),valid.map(m=>[m,names[m]]));
  const known=rows.filter(r=>graded(r,ref));
  set("effectIntro",t(`Each row uses its own paired subset of the ${known.length} graded reference cases. Gains compare accuracy in percentage points. A negative reversal difference means fewer opposite calls. Skipped cases include both missing inputs and explicit abstentions.`,
    `בכל שורה משווים את אותם מקרים בשתי השיטות מתוך ${known.length} התוצאות הזמינות לשיטת ההשוואה. השינוי בדיוק נמדד בנקודות אחוז. הפרש שלילי במספר ההיפוכים פירושו פחות תחזיות בכיוון הפוך. המקרים שדולגו כוללים נתונים חסרים והימנעות מכוונת מתחזית.`));
  const header=[t("Quarterly method","שיטה רבעונית"),t("Paired","זוגות"),t("Skipped","דילוגים"),t("Corrected","תיקונים"),t("Lost hits","אובדן הצלחות"),
    t("Accuracy gain","שינוי בדיוק"),t("Reversal change","שינוי בהיפוכים")];
  const lines=variants.map(m=>{
    const pair=known.filter(r=>r.calls[m]);
    const wins=pair.filter(r=>r.calls[m]===r.actual&&r.calls[ref]!==r.actual).length;
    const losses=pair.filter(r=>r.calls[m]!==r.actual&&r.calls[ref]===r.actual).length;
    const delta=pair.filter(r=>severe(r,m)).length-pair.filter(r=>severe(r,ref)).length;
    const rates=pair.length?[count(wins),count(losses),b(sign(100*(wins-losses)/pair.length)),b(delta>0?"+"+delta:delta)]:Array(4).fill(missing());
    return dataRow(names[m],header,[count(pair.length),count(known.length-pair.length),...rates],m===state.candidate?"chosen":"");
  });
  html("effectRows",table(title,header,lines));
}
