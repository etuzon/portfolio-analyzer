"use strict";
const el = id => document.getElementById(id);
const study = JSON.parse(el("data").textContent);
const state = {he: new URLSearchParams(location.search).get("lang") === "he",
  panel:"software", filter:"all", page:0, horizon:"q1", scope:"all", display:"scores", candidate:"both"};
const t = (en, he) => state.he ? he : en;
const safe = value => String(value).replaceAll("&","&amp;").replaceAll("<","&lt;")
  .replaceAll(">","&gt;").replaceAll('"',"&quot;");
const b = x => `<bdi>${safe(x)}</bdi>`;
const set = (id, text) => {el(id).textContent = text};
const html = (id, text) => {el(id).innerHTML = text};
const fmt = (v, places = 2) => v.toLocaleString("en-US", {minimumFractionDigits:places, maximumFractionDigits:places});
const pct = v => b(fmt(100 * v) + "%");
const sign = v => (v < 0 ? "−" : v > 0 ? "+" : "") + fmt(Math.abs(v));
const external = (url, title) => `<a href="${safe(url)}" target="_blank" rel="noreferrer">${title} ↗</a>`;
const table = (label, head, rows) => `<table aria-label="${safe(label)}"><thead><tr>${
  head.map(s => `<th scope="col">${s}</th>`).join("")}</tr></thead><tbody>${rows.join("")}</tbody></table>`;
const row = (label, value) => `<div class="row"><span>${label}</span><span>${value}</span></div>`;
const cell = (label, value, cls = "") => `<td class="${cls}" data-label="${safe(label)}">${value}</td>`;
const pageSize = 7;
const methods = ["v6","third","growth","margin","both","nine","persistence","neutral"];
function labels(){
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
  html(id, Object.entries(values).map(([key, title]) =>
    `<option value="${key}">${safe(title)}</option>`).join(""));
  el(id).value = state[id];
}
function panels(){
  return {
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
function schedule(){
  set("decision",t("Keep v6 for annual comparisons","להשאיר את גרסה 6 להשוואות השנתיות"));
  set("intro",t("No new results qualified. The SEC check covered 149 issuers. Keep testing Q3 alone for future quarters. Keep nine months as the benchmark for the year in progress and management’s midpoint as the benchmark for sales.",
    "בבדיקת דיווחים של 149 מנפיקים לרשות ניירות הערך האמריקאית לא נמצאו תוצאות חדשות שעומדות בתנאים. כדאי להמשיך לבדוק את הרבעון השלישי לבדו לחיזוי רבעונים עתידיים. בסיס ההשוואה לאומדן השנה הנוכחית יישאר תשעת החודשים הראשונים, ולתחזית המכירות אמצע טווח ההנהלה."));
  set("settled",t("forecasts graded","תחזיות שנבדקו מול תוצאה"));
  const open = (panel, label) => `<button data-panel="${panel}" aria-label="${label} · ${study.panels[panel].length} — ${safe(panels()[panel])}">${label} · ${study.panels[panel].length}</button>`;
  const list = [
    [t("Sales guidance","תחזיות מכירות"), t("First results by ","פרסום ראשון עד ")+b("31/03/2027")+
      t(", filing by ",", דוח עד ")+b("30/04/2027"), "software","holiday",t("Software","תוכנה"),t("Holiday","חגים")],
    [t("Q1 2027","רבעון 1 בשנת 2027"),b("01/04/2027 – 30/06/2027"),"q1-original","q1-screened"],
    [t("Q2 2027","רבעון 2 בשנת 2027"),b("01/07/2027 – 30/09/2027"),"q2-original","q2-screened"],
    [t("Full year 2026","שנת 2026"),t("As filed through ","עם פרסום הדוחות עד ")+b("06/03/2028"),"annual-original","annual-screened"]
  ];
  const heads = [t("Forecast","תחזית"),t("Evidence window","מועדי איסוף הדוחות"),
    t("Explore separate groups","עיון בקבוצות הנפרדות"),t("Graded","נבדקו מול תוצאה")];
  html("schedule",table(t("Prospective checks","מעקב אחר התחזיות"),heads,list.map(
    ([name,period,one,two,left=t("Original","מקור"),right=t("Screened","סינון")])=>
    `<tr><th scope="row">${name}</th><td class="period">${period}</td><td class="actions"><div>${open(one,left)}${open(two,right)}</div></td><td>${b("0 / "+(study.panels[one].length+study.panels[two].length))}</td></tr>`)));
  set("availability",t("All 271 forecasts are pending. Some cover the same companies. Each group is assessed separately. Accuracy, errors and confidence intervals are unavailable until there are verified outcomes.",
    "כל 271 התחזיות ממתינות לתוצאות. יש חברות שמופיעות יותר מפעם אחת. כל קבוצה נבדקת בנפרד. עדיין אין תוצאות מאומתות לחישוב דיוק, שגיאות ורווחי סמך."));
  set("ledgerTitle",t("Frozen forecasts","התחזיות שנקבעו מראש"));
  set("panelLabel",t("Group","קבוצה"));
  set("searchLabel",t("Search this group","חיפוש בקבוצה זו"));
  set("filterLabel",t("Show forecasts","הצגת תחזיות"));
  set("reset",t("Clear filters","ניקוי מסננים"));
  set("next",t("Next","הבא"));
  set("prev",t("Previous","הקודם"));
  options("panel",panels());
}
const salesNames = {ADBE:"Adobe",DOCU:"DocuSign",ZM:"Zoom",AMZN:"Amazon",EBAY:"eBay",META:"Meta"};
function quick(name, value){
  return `<span>${name} ${value}</span>`;
}
function entry(id, name, quickStats, body, opened){
  return `<details class="entry" data-id="${id}" ${opened.has(id)?"open":""}><summary><span class="name" dir="ltr">${safe(name)}</span><span class="quick">${quickStats}</span></summary><div class="detail">${body}</div></details>`;
}
function sales(r, opened){
  const mid = t("Midpoint","אמצע הטווח"), adjusted=t("Adjusted","לאחר תיקון"), tie=t("Break-even","נקודת שוויון");
  const columns = quick(mid,b(fmt(r.amounts.raw)))+quick(adjusted,b(fmt(r.amounts.adjusted)))+quick(tie,b(fmt(r.tie)));
  const methods = {raw:mid,adjusted,growth:t("Repeat growth","חזרה על שיעור הצמיחה"),last:t("Repeat last quarter","חזרה על הרבעון האחרון"),
    year:t("Repeat year-ago quarter","חזרה על הרבעון המקביל"),always_up:t("Always up","תמיד עלייה")};
  const details = `<div><h3>${t("Sales in USD millions","מכירות במיליוני דולרים")}</h3>${
    Object.entries(methods).map(([key,name])=>row(name,(key==="always_up"?"":b(fmt(r.amounts[key])))+direction(r.directions[key]))).join("")
  }<p class="note">${t("Up or down requires a change beyond ±1% year over year.","עלייה או ירידה מחייבות שינוי של יותר מאחוז לעומת הרבעון המקביל.")}</p></div>
  <div><h3>${t("Management guidance","תחזית ההנהלה")}</h3>
  ${row(t("Published range","הטווח שפורסם"),b(fmt(r.low)+" – "+fmt(r.high)))}
  ${row(t("Fiscal quarter","רבעון כספי"),r.end ? b(r.start+" – "+r.end) : t("Q1 FY2027","רבעון 1 של שנת הכספים 2027"))}
  ${row(t("Issuer ID","מזהה המנפיק"),b(r.cik))}
  ${row(t("Published","מועד הפרסום"),external(r.url,b(r.issued)))}
  <p class="note">${({
    ADBE:t("The extra week is already in guidance. The exact fiscal end awaits confirmation.","התחזית כבר כוללת שבוע נוסף. מועד סיום הרבעון המדויק דורש אימות."),
    EBAY:t("The guidance already includes Depop. The prior quarter included only part of its sales.","התחזית כבר כוללת את דיפופ. הרבעון הקודם כלל רק חלק ממכירותיה."),
    AMZN:t("The range includes a currency headwind. Prime Day timing affects the growth benchmark.","הטווח כולל השפעה שלילית של שערי החליפין. מועד פריים דיי משפיע על בסיס ההשוואה לצמיחה."),
    META:t("The range already includes an expected currency headwind.","הטווח כבר כולל את ההשפעה השלילית הצפויה של שערי החליפין.")
  })[r.symbol]||t("Verify fourth-quarter sales against the original annual report.","יש לאמת את מכירות הרבעון הרביעי מול הדוח השנתי המקורי.")}</p></div>`;
  return entry(r.cik,salesNames[r.symbol]+" · "+r.symbol,columns,details,opened);
}
function issuer(cik, withQ3){
  const i=study.issuers[cik];
  const annual="https://www.sec.gov/Archives/edgar/data/"+Number(cik)+"/"+i.accession.replaceAll("-","")+"/"+i.accession+"-index.htm";
  return `<div class="issuer"><div><div class="name" dir="ltr">${safe(i.name)}</div><small>${t("Issuer ID","מזהה המנפיק")} ${b(cik)} · ${t("Latest filing","דיווח אחרון")} ${b(i.latest)}</small></div>
  <div>${external(annual,t("Annual","שנתי"))}${withQ3?external(i.q3,t("Q3","רבעון 3")):""}</div></div>`;
}
function financial(cik, annual, opened){
  const i=study.issuers[cik], q=i.quarter, names=labels();
  const short = q ? quick(t("v6","גרסה 6"),direction(q.v6))+quick(t("Q3","רבעון 3"),direction(q.third))+quick(t("Both","שניהם"),direction(q.both))
    : quick(t("v6","גרסה 6"),direction(i.annual.v6))+quick(t("Repeat","חזרה"),direction(i.annual.persistence))+quick(t("Q3","רבעון 3"),direction(""));
  const rows = q ? methods : ["v6","persistence","neutral"];
  let calls=rows.map(m=>{
    const value=q ? q[m+"_score"] : (m==="v6" ? i.score : "");
    return row(names[m],(value ? b(value) : "")+direction(q ? q[m] : i.annual[m]));
  }).join("");
  if(annual){
    calls+=`<h3>${t("Other annual checks","בדיקות שנתיות נוספות")}</h3>`;
    calls+=Object.entries(i.annual).filter(([m])=>!rows.includes(m)).map(([m,d])=>row(names[m],direction(d))).join("");
  }
  const flag=i.control.length?`<p class="flag">${t("Check changes of control or reporting status in the filing text. Flagged issuer IDs are ",
    "יש לבדוק בדיווח עצמו שינויים בשליטה או בחובת הדיווח. מזהי המנפיקים שסומנו הם ")}${i.control.map(b).join(", ")}.</p>`:"";
  const notices = {
    asset_event:t("Check the reported acquisition or disposal","יש לבדוק דיווח על רכישה או מכירה"),
    annual_sales_flag:t("Reconcile different annual sales amounts","יש ליישב פערים בנתוני המכירות השנתיים"),
    q3_recast:t("Check differences in prior Q3 sales, including rounding","יש לבדוק פערים במכירות הרבעון השלישי המקביל, כולל עיגול")
  };
  const alerts = Object.entries(i.alerts).filter(([k])=>annual || k!=="annual_sales_flag").map(
    ([key,ids])=>`<p class="flag">${notices[key]} · ${ids.map(b).join(", ")}</p>`).join("");
  const gap=q?`<h3>${t("Q3 gaps vs peer medians","פערים מחציון העמיתות ברבעון השלישי")}</h3>
    ${row(t("Sales growth","צמיחת מכירות"),b(sign(Number(q.third_growth))))}
    ${row(t("Net margin","שיעור רווח נקי"),b(sign(Number(q.third_margin))))}
    <p class="note">${t("Percentage points, July–September 2026.","בנקודות אחוז, יולי עד ספטמבר 2026.")}</p>`:
    `<p class="flag">${t("This fixed group did not qualify for the quarterly additions. The annual calls remain pending.",
      "הקבוצה המקורית לא עמדה בתנאים להוספת המדדים הרבעוניים. התחזיות השנתיות עדיין ממתינות לתוצאות.")}</p>`;
  const content=`<div><h3>${t("Direction and available scores","כיוון וציונים זמינים")}</h3>
    <p class="note">${t("Scores compare financial strength on a 0–100 scale. They do not estimate probabilities.",
      "הציונים משווים חוסן פיננסי בסולם של 0 עד 100. הם אינם אומדן הסתברות.")}</p>${calls}</div>
    <div><h3>${t("Company filings","דיווחי החברה")}</h3>${issuer(cik,q)}
    <h3>${t("Original peers","חברות ההשוואה המקוריות")}</h3>${i.peers.map(k=>issuer(k,q)).join("")}
    ${flag}${alerts}${gap}</div>`;
  return entry(cik,i.name,short,content,opened);
}
function filtered(id){
  const i=study.issuers[id], q=i.quarter;
  switch(state.filter){
    case "eligible": return !!q;
    case "both": return q && q.both!==q.third;
    case "bothV6": return q && q.both!==q.v6;
    case "third": return q && q.third!==q.nine;
    case "watch": return i.control.length || i.alerts.asset_event || i.alerts.q3_recast ||
      (state.panel.startsWith("annual") && i.alerts.annual_sales_flag);
    default: return true;
  }
}
function explorer(keep=false){
  const opened=new Set(keep?[...el("list").querySelectorAll("details[open]")].map(d=>d.dataset.id):[]);
  const key=state.panel, source=study.panels[key];
  const annual=key.startsWith("annual"), salesPanel=!key.includes("-");
  const q1=key.startsWith("q1"), screened=key.endsWith("screened");
  const search=el("search").value.trim().toLowerCase();
  el("search").placeholder=salesPanel?t("Name or ticker","שם או סמל"):t("Company or issuer ID","חברה או מזהה מנפיק");
  el("filterBox").hidden=salesPanel;
  const filters={all:t("All forecasts","כל התחזיות")};
  if(annual) filters.eligible=t("With quarterly inputs","עם נתונים רבעוניים");
  Object.assign(filters,{
    both:t("Both ≠ Q3 alone","שני המדדים ≠ רבעון 3"),
    bothV6:t("Both ≠ v6","שני המדדים ≠ גרסה 6"),
    third:t("Q3 ≠ nine months","רבעון 3 ≠ תשעה חודשים"),
    watch:t("With review flags","עם סימון לבדיקה")
  });
  options("filter",filters);
  const list=source.filter(item=>{
    const text=salesPanel?[salesNames[item.symbol],item.symbol,item.cik]:[study.issuers[item].name,item];
    return text.some(s=>s.toLowerCase().includes(search)) && (salesPanel || filtered(item));
  });
  const n=source.length, pages=Math.ceil(list.length/pageSize);
  const current=list.slice(state.page*pageSize,(state.page+1)*pageSize);
  let basis;
  if(salesPanel){
    basis=t("All six quarters are still open. In each case the adjusted estimate beats the midpoint on absolute error only above the break-even amount. Sales in USD millions, rounded for display.",
      "ששת הרבעונים עדיין לא הסתיימו. בכל תחזית התיקון מקטין את השגיאה המוחלטת לעומת אמצע הטווח רק כשהמכירות עולות על נקודת השוויון. הסכומים במיליוני דולרים, בעיגול לתצוגה.");
  }else{
    const origin=screened?t("The screened group requires unambiguous sales in both annual periods.",
      "בקבוצה המסוננת נדרשים נתוני מכירות חד־משמעיים בשתי השנים."):
      t("The original group keeps the initial sales rules.","בקבוצת המקור נשמרו הכללים הראשונים לזיהוי מכירות.");
    const paired=source.filter(id=>study.issuers[id].quarter);
    const differing=paired.filter(id=>{
      const q=study.issuers[id].quarter;
      return q1?q.both!==q.third:q.third!==q.nine;
    }).length;
    const text=annual?
      t(`Only ${paired.length} of ${n} forecasts have both quarterly inputs for all members. Those comparisons reuse the annual outcomes.`,
        `רק ב־${paired.length} מתוך ${n} תחזיות זמינים שני המדדים הרבעוניים לכל החברות. ההשוואות משתמשות באותן תוצאות שנתיות.`)
      :q1?t(`The combined rule differs from Q3 alone on ${differing} of ${n} calls. Compare with the first original report for January–March 2027.`,
        `השילוב שונה מהרבעון השלישי לבדו ב־${differing} מתוך ${n} תחזיות. הבדיקה תיעשה מול הדוח המקורי הראשון לינואר–מרץ 2027.`)
      :t(`Q3 alone differs from nine months on ${differing} of ${n} calls. Use the separate April–June quarter in the original report.`,
        `התוצאה לפי הרבעון השלישי שונה מזו של תשעת החודשים ב־${differing} מתוך ${n} תחזיות. יש להשתמש בנתוני אפריל–יוני בנפרד בדוח המקורי.`);
    const sensitivity=q1?t("With full coverage, the combination must win at least four of its six disagreements with v6 and lose none for the confidence checks to pass. Concentrated wins can still fall short.",
      "אם כל התוצאות יתקבלו, השילוב צריך לנצח לפחות בארבע מתוך שש המחלוקות עם גרסה 6 ללא הפסד כדי לעבור את בדיקות הסמך. גם זה עלול לא להספיק אם ההצלחות מרוכזות בקבוצות קשורות."):
      !annual && screened?t("If all 31 are graded, even one tie in these four cases prevents a strictly positive lower bound by issuer.",
        "אם כל ה־31 ייבדקו מול תוצאות, אפילו תיקו אחד בארבעת המקרים ימנע גבול תחתון חיובי לפי מנפיק."):"";
    basis=[origin,text,sensitivity].join(" ");
  }
  set("basis",basis);
  const where=pages>1?t(` · Page ${state.page+1} of ${pages}`,` · עמוד ${state.page+1} מתוך ${pages}`):"";
  set("match",t(`Showing ${list.length} of ${n} forecasts${where} · Open a row for details and sources.`,
    `מוצגות ${list.length} מתוך ${n} תחזיות${where} · אפשר לפתוח שורה לפרטים ולמקורות.`));
  html("list",current.length?current.map(item=>salesPanel?sales(item,opened):financial(item,annual,opened)).join(""):
    `<p id="empty">${t("No matches. Clear filters or choose another group.","לא נמצאו תחזיות מתאימות. אפשר לנקות את המסננים או לבחור קבוצה אחרת.")}</p>`);
  el("paging").hidden=pages<2;
  el("prev").disabled=state.page===0;
  el("next").disabled=state.page>=pages-1;
  set("page",t(`${state.page+1} of ${pages}`,`${state.page+1} מתוך ${pages}`));
}
function historyView(){
  const names=labels();
  const group=study.history[state.horizon+"-"+state.scope];
  const {models,n}=group;
  const intervals=group.intervals[state.candidate];
  set("retrospective",t("What the earlier forecasts got right","מה הצליחו התחזיות הקודמות לחזות"));
  set("historicIntro",t("Historical comparisons from cycles 7 and 8, based on forecasts dated 2020–2025. Q3 alone led on both future quarters. Nine months led on the full year, which was already mostly reported.",
    "השוואות היסטוריות ממחקרים 7 ו־8, לפי מועדי תחזית בשנים 2020–2025. הרבעון השלישי לבדו הוביל בשני הרבעונים הבאים שנבדקו. תשעת החודשים הובילו באומדן השנה שכבר דווחה ברובה."));
  set("horizonLabel",t("Outcome","תקופת התוצאה"));
  set("scopeLabel",t("Sample","מדגם"));
  set("displayLabel",t("Measures","מדדים"));
  options("horizon",{q1:t("Following Q1","הרבעון הראשון בשנה הבאה"),q2:t("Following Q2","הרבעון השני בשנה הבאה"),fy:t("Same full year","אותה שנה במלואה")});
  options("scope",{all:t("All graded cases","כל המקרים עם תוצאה"),matched:t("Same 611 across periods","אותם 611 בשלוש התקופות")});
  options("display",{scores:t("Accuracy & reversals","דיוק והיפוכי כיוון"),positive:t("Positive errors","טעויות בסיווג חיובי"),
    neutral:t("Neutral errors","טעויות בסיווג ניטרלי"),negative:t("Negative errors","טעויות בסיווג שלילי")});
  const title=state.scope==="all"?t("Graded","נבדקו מול תוצאה"):t("Matched across periods","זמינים בכל התקופות");
  html("summary",`<strong>${title} · ${b(n+" / 850")} (${pct(n/850)})</strong> ${t("of frozen forecasts, ","מהתחזיות שנקבעו מראש, ")}
    ${pct(n/17312)} ${t("of 17,312 initial attempts. All methods use these same cases.","מתוך 17,312 ניסיונות ראשוניים. כל השיטות נבדקות על אותם מקרים.")}`);
  const scoring=state.display==="scores";
  const method=t("Method","שיטה");
  const heads=scoring?
    [method,t("Correct","נכונות"),t("Accuracy","דיוק"),t("Balanced accuracy","דיוק מאוזן"),t("Macro F1","ממוצע F1"),t("Severe reversals","היפוכי כיוון חמורים")]:
    [method,t("Actual cases","בפועל"),t("Predicted","נחזו"),t("Correct","נכונות"),t("False positives","זיהויים שגויים"),t("False negatives","החמצות")];
  const best=Math.max(...methods.map(m=>models[m].hits));
  const body=methods.map(m=>{
    const d=models[m], rate=d.hits/n;
    const bar=`<div class="bar"><span class="rail" aria-hidden="true"><i style="width:${rate*100}%"></i></span>${pct(rate)}</div>`;
    let cells;
    if(scoring){
      cells=cell(heads[1],b(d.hits))+cell(heads[2],bar,"barcell")+cell(heads[3],pct(d.balanced))+
        cell(heads[4],pct(d.f1))+cell(heads[5],b(d.severe));
    }else{
      const [actual,fp,fn]=d.errors[state.display];
      cells=[actual,actual-fn+fp,actual-fn,fp,fn].map((v,i)=>cell(heads[i+1],b(v))).join("");
    }
    return `<tr data-method="${m}" class="${scoring&&best===d.hits?"best":""}"><th scope="row">${names[m]}</th>${cells}</tr>`;
  });
  html("comparison",table(el("display").selectedOptions[0].text,heads,body));
  set("definitions",scoring?
    t("Bars run from 0% to 100%. Balanced accuracy averages recall across the three classes. Macro F1 averages their F1 scores. A severe reversal predicts positive for a negative result or vice versa.",
      "העמודות מייצגות דיוק בסולם של 0% עד 100%. דיוק מאוזן הוא ממוצע שיעורי הזיהוי של שלושת הסיווגים. ממוצע F1 מחושב על ציוני שלושתם. היפוך חמור הוא תחזית חיובית מול תוצאה שלילית או להפך."):
    t("A false positive assigns the selected class to a different result. A false negative misses an actual member of the selected class.",
      "זיהוי שגוי הוא תחזית של הסיווג הנבחר כאשר התוצאה הייתה אחרת. החמצה היא מקרה שבו התוצאה השתייכה לסיווג הנבחר והתחזית פספסה אותו."));
  set("intervalTitle",t("How certain is the difference?","עד כמה ההפרש ודאי?"));
  set("candidateLabel",t("Method to compare","השיטה הנבדקת"));
  options("candidate",Object.fromEntries(methods.map(m=>[m,names[m]])));
  set("intervalIntro",t("Accuracy of the selected method minus each reference, in percentage points. Positive differences favor the selected method. Each 95% interval uses 5,000 paired resamples grouped by the column shown.",
    "הפרש הדיוק בנקודות אחוז בין השיטה הנבדקת לבין כל שיטה להשוואה. ערך חיובי מעיד על יתרון לשיטה הנבדקת. כל רווח סמך של 95% מבוסס על 5,000 דגימות חוזרות של ההשוואות בזוגות, לפי הקבוצות בעמודה."));
  const units={cik:t("Issuer","מנפיק"),sic:t("Industry","ענף"),year:t("Year","שנה"),linked:t("Linked groups","קבוצות קשורות")};
  const intervalHeads=[t("Reference","שיטה להשוואה"),t("Difference","הפרש"),t("Fixed / lost","תוקנו / אבדו"),...Object.values(units)];
  html("uncertainty",table(names[state.candidate],intervalHeads,Object.keys(intervals).map(ref=>{
    const g=intervals[ref];
    return `<tr><th scope="row">${names[ref]}</th>${cell(intervalHeads[1],b(sign(100*g.gain)),g.gain>0?"gain":"loss")}
      ${cell(intervalHeads[2],b(g.won+" / "+g.lost))}
      ${Object.keys(units).map((key,i)=>{
        const [,lo,hi]=g[key];
        return cell(intervalHeads[i+3],b(sign(100*lo)+" … "+sign(100*hi)));
      }).join("")}</tr>`;
  })));
  const c=Object.values(intervals)[0];
  set("caution",t(
    `The comparison covers ${c.cik[0]} issuers, ${c.sic[0]} industries, ${c.year[0]} forecast years and ${c.linked[0]} groups connected by any shared company. “Fixed / lost” counts corrected errors and lost hits. Overlapping peers, few years and missing outcomes limit the conclusions. These historical results add zero prospective observations.`,
    `בהשוואה נכללים ${c.cik[0]} מנפיקים, ${c.sic[0]} ענפים, ${c.year[0]} שנות תחזית ו־${c.linked[0]} קבוצות שמקושרות דרך חברות משותפות. ״תוקנו / אבדו״ מציין טעויות שתוקנו ותחזיות נכונות שהפכו לשגויות. חברות משותפות, מעט שנים ותוצאות חסרות מגבילים את המסקנות. התוצאות ההיסטוריות אינן מוסיפות תצפיות חדשות לאימות.`));
}
function filingView(){
  set("review",t("Three historical reversals","שלושה היפוכי כיוון מהעבר"));
  set("repeat",t("Among 668 historical cases graded for both quarters, Q3 alone predicted the opposite of Q1 in 22. By Q2, seven were still opposite, 12 were neutral and three matched. Severe reversals in both quarters totaled 41 for v6, seven for Q3 and 15 for the combination.",
    "מתוך 668 מקרים היסטוריים עם תוצאות בשני הרבעונים, התחזית לפי הרבעון השלישי הייתה הפוכה לתוצאה ברבעון הראשון ב־22 מקרים. ברבעון השני שבע תוצאות עדיין היו הפוכות, 12 היו ניטרליות ושלוש תאמו. בשני הרבעונים ברצף נרשמו 41 היפוכים חמורים בגרסה 6, שבעה לפי הרבעון השלישי ו־15 בשילוב שני המדדים."));
  const examples=[
    ["Vulcan Materials","0001396009",2022,
      t("Q3 pointed down. After the U.S. Concrete acquisition, Q1 sales rose 44.22%. Growth and margin beat peer medians by 22.06 and 3.72 percentage points. Using the acquisition note’s pro forma prior sales would give 14.51% growth and a neutral result. Q2 was neutral.",
        "הרבעון השלישי הצביע על כיוון שלילי. לאחר רכישת יו אס קונקריט עלו מכירות הרבעון הראשון ב־44.22%. הצמיחה ושיעור הרווח עלו על חציון העמיתות ב־22.06 וב־3.72 נקודות אחוז. נתוני הפרופורמה לשנה הקודמת בביאור הרכישה היו נותנים צמיחה של 14.51% ותוצאה ניטרלית. הרבעון השני היה ניטרלי.")],
    ["Albemarle","0000915913",2024,
      t("Q3 pointed up. Lower lithium prices and a change in sales mix outweighed higher volumes. Energy storage accounted for 93.71% of the sales decline. Q1 growth and margin trailed the peer medians by 44.38 and 5.78 percentage points. Q2 remained negative.",
        "הרבעון השלישי הצביע על כיוון חיובי. ירידת מחירי הליתיום והשינוי בתמהיל המכירות גברו על העלייה בכמויות. תחום אגירת האנרגיה תרם 93.71% מהירידה במכירות. הצמיחה ושיעור הרווח ברבעון הראשון היו נמוכים מחציון העמיתות ב־44.38 וב־5.78 נקודות אחוז. גם ברבעון השני התוצאה הייתה שלילית.")],
    ["Callaway","0000837465",2026,
      t("Q3 pointed down. After two divestitures, Q1 sales of $687.5 million rose 9.20% against the reclassified $629.6 million. Comparing them with the original $1,092.3 million would incorrectly show a 37.06% drop. Q1 was positive even using continuing income alone. Q2 was negative.",
        "הרבעון השלישי הצביע על כיוון שלילי. לאחר מכירת שתי פעילויות, המכירות ברבעון הראשון הגיעו ל־687.5 מיליון דולר, עלייה של 9.20% לעומת 629.6 מיליון לאחר סיווג מחדש. השוואה לנתון המקורי של 1,092.3 מיליון הייתה מראה בטעות ירידה של 37.06%. התוצאה חיובית גם לפי הרווח מפעילות נמשכת בלבד. ברבעון השני היא הייתה שלילית.")]
  ];
  html("examples",examples.map(([name,id,year,description])=>{
    const files=[[year-1,"09-30",3],[year,"03-31",1],[year,"06-30",2]];
    if(id==="0000837465") files.push([year-1,"03-31",1]);
    return `<div class="review"><h2>${name} · ${year}</h2><p>${description}</p>
      <div>${files.map(([y,date,q])=> external(study.sources[id+"-"+y+"-"+date],t(`Q${q} ${y}`,`רבעון ${q} בשנת ${y}`))).join("")}</div></div>`;
  }).join("")+`<div class="review"><h2>${t("What to check next","מה לבדוק בהמשך")}</h2>
    <p>${t("These cases were chosen after grading. They illustrate possible explanations. They do not establish causation or add new observations. Check changes in control, the accounting acquirer, reclassified sales, noncontrolling interests and discontinued operations for each company and peer.",
      "הדוגמאות נבחרו לאחר שנודעו התוצאות. הן ממחישות הסברים אפשריים ואינן מוכיחות סיבתיות או מוסיפות תצפיות חדשות. בכל חברה ובכל חברת השוואה יש לבדוק שינויי שליטה, את זהות הרוכשת החשבונאית, סיווג מחדש של מכירות, זכויות מיעוט ופעילויות שהופסקו.")}</p>
    ${external("https://www.sec.gov/Archives/edgar/data/866829/000086682926000034/hos-20260930.htm",t("Helix and Hornbeck","הליקס והורנבק"))}
    ${external("https://www.sec.gov/Archives/edgar/data/1123360/000112336026000093/gpn-20260930.htm",t("Global Payments","גלובל פיימנטס"))}
    </div>`);
  set("rules",t("How to read the results","איך לקרוא את התוצאות"));
  const rules=[
    [t("What was available on 13/12/2026?","אילו נתונים היו זמינים ב־13/12/2026?"),
      t("The information cutoff was 12/12/2026. The annual and sales forecasts and the first Q2 comparison were recorded that day. The Q1 forecasts and extra comparisons were recorded on 13/12/2026. This review checked 149 SEC submission histories and 95 Company Facts responses. The latest filing date found was 11/12/2026.",
        "מועד החיתוך למידע היה 12/12/2026. באותו יום נקבעו התחזיות השנתיות, תחזיות המכירות וההשוואה הראשונה לרבעון השני. תחזיות הרבעון הראשון וההשוואות הנוספות נקבעו ב־13/12/2026. נבדקו רשימות דיווחים של 149 מנפיקים ו־95 קובצי נתונים כספיים. מועד ההגשה האחרון שנמצא היה 11/12/2026."),
      t("The 2026 annual review can accept fiscal ends 335–395 days after 31/12/2025. It therefore checks early reports too. None qualified. The six sales quarters are still in progress. Both 2027 quarterly periods are ahead.",
        "בבדיקת שנת 2026 נכללות שנות כספים שמסתיימות 335–395 ימים אחרי 31/12/2025, ולכן נבדקים גם דוחות מוקדמים. אף דוח לא עמד בתנאים. ששת רבעוני המכירות עדיין בעיצומם. שני הרבעונים של 2027 טרם התחילו."),
      external("https://www.sec.gov/search-filings/edgar-application-programming-interfaces",t("SEC reporting data","נתוני הדיווח של הרשות האמריקאית"))],
    [t("What makes a direction correct?","כיצד נקבעת תחזית כיוון נכונה?"),
      t("Subtract each peer median from the company’s year-over-year sales growth and net margin. Growth more than 1 percentage point ahead and margin more than 0.5 point ahead means positive. Both trailing by more than those amounts means negative. All other complete pairs are neutral. Values within 10⁻¹⁰ point of a boundary count as equal.",
        "מחשבים את הפער בין צמיחת המכירות מול התקופה המקבילה לבין חציון החברות להשוואה, ובנפרד את הפער בשיעור הרווח הנקי. יתרון של יותר מנקודת אחוז בצמיחה ושל יותר מחצי נקודה ברווחיות נותן כיוון חיובי. פיגור גדול מאותם ספים בשני המדדים נותן כיוון שלילי. יתר המקרים המלאים ניטרליים. הפרש של עד 10⁻¹⁰ נקודת אחוז מהסף נחשב לשוויון."),
      t("Only an exact direction match counts. Keep each target and every original peer. Use the first original 10-K or 10-Q with the required reported USD periods. Verify the same business and standalone quarter. Never replace a missing peer, splice in an amendment or count unknowns as neutral. Missing, late or conflicting results stay ungraded.",
        "נדרשת התאמה מלאה בכיוון. שומרים על החברה ועל כל חברות ההשוואה המקוריות. בודקים את הדוח השנתי או הרבעוני המקורי הראשון לתקופות הדרושות בדולרים. מוודאים רציפות של הפעילות ונתונים נפרדים לרבעון. אין להחליף חברה חסרה, להשתמש בתיקון מאוחר או לסווג חוסר מידע כניטרלי. תוצאה חסרה, מאוחרת או סותרת תישאר ללא ציון.")],
    [t("How do the quarterly signals differ?","מה ההבדל בין המדדים הרבעוניים?"),
      t("Q3 alone repeats the July–September direction. The nine-month rule uses January–September. Annual v6 assigns up to 45 raw points across seven measures. The sales-growth addition contributes up to 12 points and the net-margin addition up to 10. Each receives half credit at the peer median and reaches its limits at ±20 percentage points.",
        "הרבעון השלישי לבדו חוזר על הכיוון של יולי–ספטמבר. שיטת תשעת החודשים משתמשת בינואר–ספטמבר. גרסה 6 השנתית מקצה עד 45 נקודות לשבעה מדדים. הוספת הצמיחה הרבעונית במכירות תורמת עד 12 נקודות והוספת שיעור הרווח הנקי עד 10. כל מדד מזכה במחצית הנקודות בחציון ומגיע לקצה הסולם בפער של 20 נקודות אחוז לכל כיוון."),
      t("Divide the total by 45, 57, 55 or 67 respectively for v6, growth, margin or both. Scale to 100 and round to one decimal. Below 35 is negative, 35 to below 65 neutral and 65 or higher positive. The tests concern reported finances. They do not predict stock returns.",
        "מחלקים את הסכום ב־45 לגרסה 6, ב־57 עם צמיחה, ב־55 עם שיעור הרווח או ב־67 עם שני המדדים. מכפילים ב־100 ומעגלים לספרה עשרונית אחת. פחות מ־35 הוא שלילי, מ־35 עד פחות מ־65 ניטרלי ומ־65 ומעלה חיובי. הבדיקות עוסקות בדוחות כספיים ואינן חוזות תשואות מניות.")],
    [t("What could the new quarters establish?","מה אפשר יהיה ללמוד מהרבעונים החדשים?"),
      t("These are hypothetical limits of the existing tests. The 29 original and 31 screened forecasts form just seven and nine connected groups respectively. With complete Q1 outcomes, the combination must beat v6 at least four times and lose no times among the six disagreements in each panel. Four wins can still fall short if they cluster. These limits give no probability of passing.",
        "אלה מגבלות תאורטיות של הבדיקות הקיימות. 29 תחזיות המקור ו־31 התחזיות המסוננות מרכיבות שבע ותשע קבוצות קשורות בלבד בהתאמה. אם כל תוצאות הרבעון הראשון יתקבלו, השילוב חייב להקדים את גרסה 6 לפחות בארבע מתוך שש המחלוקות בכל קבוצה וללא הפסדים. גם ארבע הצלחות עלולות לא להספיק אם הן מרוכזות בקבוצות קשורות. אין כאן אומדן לסיכוי לעמוד בתנאים."),
      t("For Q1, each group must show more matches for both signals combined than for v6 and Q3 alone, positive lower bounds for both gains by issuer and linked group, and no more severe reversals than either. The 29 original calls are identical for growth and for both signals, limiting what they can show about margin.",
        "ברבעון הראשון, בכל קבוצה השילוב צריך להצליח יותר מגרסה 6 ומהרבעון השלישי לבדו. נדרש גבול תחתון חיובי לשני השיפורים לפי מנפיק ולפי קבוצות קשורות, ללא עלייה בהיפוכים חמורים לעומת אף אחת מהשיטות. ב־29 תחזיות המקור התוספת של שיעור הרווח אינה משנה את הכיוון לעומת הצמיחה לבדה."),
      t("For Q2, Q3 alone must beat nine months, v6, annual repetition and always neutral in both groups. It also needs positive issuer and linked lower bounds and no increase in reversals versus nine months. The two interim rules disagree on just four of 31 screened calls. If all 31 are graded, only four Q3 wins could clear both interval checks. Even one tie prevents it. This is a hypothetical constraint.",
        "ברבעון השני, הרבעון השלישי לבדו צריך להקדים את תשעת החודשים, גרסה 6, החזרה על השנה הקודמת והתחזית הניטרלית בשתי הקבוצות. מול תשעת החודשים נדרש גם גבול תחתון חיובי לפי מנפיק ולפי קבוצות קשורות, ללא תוספת היפוכי כיוון. רק בארבע מתוך 31 התחזיות המסוננות יש הבדל בין שתי שיטות הביניים. בתרחיש שבו כל ה־31 נבדקות, רק ארבע הצלחות של הרבעון השלישי יאפשרו לעבור את שתי בדיקות הסמך. די בתיקו אחד כדי למנוע זאת."),
      t("Both checks use the frozen 95% intervals with 5,000 resamples and seed 1102. Missing tests prevent a pass. A pass supports further investigation only.",
        "בשתי הבדיקות משתמשים ברווחי סמך של 95% לפי 5,000 דגימות חוזרות עם ערך אתחול 1102. בדיקה חסרה מונעת עמידה בתנאים. עמידה בהם מצדיקה מחקר נוסף בלבד.")],
    [t("How is management guidance tested?","כיצד נבדקת תחזית ההנהלה?"),
      t("Divide the original midpoint by the median of the four earlier midpoint-to-result ratios settled before the guidance day. Compare each estimate with the first announced quarter sales confirmed by the original filing. For positive sales, absolute percentage error is the absolute difference divided by reported sales, times 100.",
        "מחלקים את אמצע הטווח המקורי בחציון ארבעת היחסים הקודמים בין אמצע הטווח לתוצאה שפורסמה לפני יום התחזית. משווים כל אומדן למכירות הרבעוניות הראשונות שפורסמו ואומתו בדוח המקורי. במכירות חיוביות, השגיאה המוחלטת באחוזים היא הפער בערך מוחלט חלקי המכירות שדווחו, כפול 100."),
      t("The repeat-growth benchmark applies the latest quarter’s year-over-year growth to sales from the corresponding quarter a year earlier. Keep all estimates at their original precision. Three results per group cannot establish reliability.",
        "בסיס ההשוואה שחוזר על הצמיחה מחיל את שיעור הצמיחה השנתי של הרבעון האחרון על המכירות ברבעון המקביל אשתקד. האומדנים נשמרים בדיוק המקורי. שלוש תוצאות לקבוצה אינן מספיקות כדי לבסס אמינות.")],
    [t("Why keep v6?","מדוע להשאיר את גרסה 6?"),
      t("The combined rule missed the historical decision criteria. It correctly classified 48 more neutral Q1 outcomes than v6 and six fewer directional ones. Of 744 final Q1 grades, only 281 groups lacked explicit first-quarter amounts in earlier extracts. Some figures could be inferred by subtraction. The six years cover different interest-rate and labor conditions. The sample cannot isolate those effects.",
        "השילוב לא עמד בתנאי ההכרעה ההיסטוריים. ברבעון הראשון הוא זיהה נכון 48 תוצאות ניטרליות יותר מגרסה 6, אך שש תוצאות חיוביות או שליליות פחות. מתוך 744 מקרים במדגם הסופי, רק ב־281 קבוצות לא הופיעו סכומים מפורשים לרבעון הראשון בנתונים קודמים. חלקם ניתנים לחישוב בחיסור. בשש השנים השתנו תנאי הריבית והתעסוקה, והמדגם אינו מבודד את השפעתם."),
      t("The application still requires at least 30 distinct eligible observations, 75% exact matches and a 95% Wilson lower bound of at least 75%. Research cases have zero weight in that decision. A change needs credible new results and approval.",
        "לאימות ביישום נדרשות לפחות 30 תצפיות נפרדות שעומדות בתנאים, לפחות 75% התאמות מלאות וגבול תחתון של 75% לפחות ברווח סמך וילסון ברמה של 95%. למקרי המחקר אין משקל בהחלטה זו. שינוי דורש תוצאות חדשות ומשכנעות ואישור.")]
  ];
  const opened=[...el("method").children].map(d=>d.open);
  html("method",rules.map(([title,...body],i)=>`<details ${(opened[i]??(i===0))?"open":""}><summary>${title}</summary>
    <div class="text">${body.map(p=>`<p>${p}</p>`).join("")}</div></details>`).join(""));
}
const pages=["forecasts","history","filings"];
function navigate(){
  const hash=location.hash.slice(1);
  const active=pages.includes(hash)?hash:"forecasts";
  for(const key of pages){
    el(key).hidden=active!==key;
    if(active===key) el(key+"Link").setAttribute("aria-current","page");
    else el(key+"Link").removeAttribute("aria-current");
  }
  document.title=el("brand").textContent+" · "+el(active+"Link").textContent+" · 13/12/2026";
}
function render(){
  const language=t("en","he");
  document.documentElement.lang=language;
  document.dir=t("ltr","rtl");
  el("language").lang=t("he","en");
  set("language",t("עברית","English"));
  set("brand",t("Company Outlook · 9","תחזית לחברה · 9"));
  set("forecastsLink",t("Open forecasts","תחזיות פתוחות"));
  set("historyLink",t("Historical results","תוצאות עבר"));
  set("filingsLink",t("Filings & methods","דוחות ושיטות"));
  set("provenance",t("Local research · 13/12/2026 · No automated monitoring. Source links require internet access.",
    "מחקר מקומי · 13/12/2026 · אין מעקב אוטומטי. פתיחת המקורות דורשת חיבור לאינטרנט."));
  set("back",t("Back to top ↑","לראש הדף ↑"));
  schedule();
  explorer(true);
  historyView();
  filingView();
  navigate();
}
function reset(key){
  state.panel=el("panel").value=key;
  state.filter="all";
  state.page=0;
  el("search").value="";
  explorer();
}
function show(id){
  el(id).focus({preventScroll:true});
  el("explorer").scrollIntoView({block:"start"});
}
el("language").onclick=()=>{state.he=!state.he;render()};
el("panel").onchange=e=>reset(e.target.value);
el("schedule").onclick=e=>{
  const button=e.target.closest("button");
  if(button){reset(button.dataset.panel);show("panel")}
};
el("search").oninput=()=>{state.page=0;explorer()};
el("filter").onchange=e=>{state.filter=e.target.value;state.page=0;explorer()};
el("reset").onclick=()=>{reset(state.panel);el("search").focus()};
for(const [id,delta] of [["prev",-1],["next",1]]){
  el(id).onclick=()=>{state.page+=delta;explorer();show("search")};
}
for(const id of ["scope","horizon","display","candidate"]){
  el(id).onchange=()=>{state[id]=el(id).value;historyView()};
}
window.addEventListener("hashchange",()=>{
  navigate();
  const target=document.querySelector("article:not([hidden]) h1");
  target.tabIndex=-1;
  target.focus({preventScroll:true});
  window.scrollTo(0,0);
});
document.querySelector("nav").addEventListener("click",event=>{
  if(event.target.closest("a[aria-current]")){
    event.preventDefault();
    window.scrollTo(0,0);
  }
});
el("back").onclick=e=>{
  e.preventDefault();
  document.querySelector("nav [aria-current]").focus({preventScroll:true});
  window.scrollTo(0,0);
};
render();
window.addEventListener("pageshow",()=>requestAnimationFrame(()=>window.scrollTo(0,0)));

