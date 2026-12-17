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
  const i=study.issuers[cik], q=i.quarter, names=previous();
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

function selected(key){
  return key.startsWith("forward")?latest.filter(r=>r.sample===key):study.panels[key];
}
function ownership(){
  const issuer=latest.find(r=>r.cik==="0002065708");
  const title=t("Andersen Group · ownership review","אנדרסן גרופ · בדיקת הבעלות");
  const body=t("After reorganization, Q3 2026 sales of $337.318 million came with consolidated profit of $67.968 million and a loss of $8.981 million attributable to the parent. The negative quarterly forecast uses the parent’s figure. Check the ownership and earnings basis for every company before grading. The forecast stays fixed.",
    "לאחר הארגון מחדש דיווחה החברה ברבעון השלישי של 2026 על מכירות של 337.318 מיליון דולר, רווח מאוחד של 67.968 מיליון דולר והפסד של 8.981 מיליון דולר המיוחס לחברה האם. התחזית הרבעונית השלילית מתבססת על נתון החברה האם. יש לבדוק את מבנה הבעלות ובסיס הרווח אצל כל החברות לפני בחינת התוצאה. התחזית נשמרה ללא שינוי.");
  return `<strong>${title}.</strong> ${body} ${external(issuer.links.annual,t("Annual filing","דוח שנתי"))} · ${external(issuer.links.q3,t("Q3 filing","דוח רבעון 3"))}`;
}
function schedule(){
  const SICs=new Set(latest.map(r=>r.sic));
  const firms=new Set(latest.flatMap(r=>[r.cik,...r.peers]));
  const overlaps=new Set([...SICs].filter(x=>Object.values(study.issuers).some(i=>i.sic===x)));
  const additional=SICs.size-overlaps.size;
  set("prospective",t(`The new Q1 sample adds ${latest.length} forecasts across ${SICs.size} industries, including ${additional} outside the earlier annual panels. Its ${firms.size} issuers appear once each. A shared quarter and common industries still link results.`,
    `במדגם החדש לרבעון הראשון נוספו ${latest.length} תחזיות ב־${SICs.size} ענפים. מתוכם ${additional} לא נכללו בקבוצות השנתיות הקודמות. כל אחד מ־${firms.size} המנפיקים מופיע פעם אחת. התקופה המשותפת והשתייכות לאותו ענף עדיין עשויות ליצור תלות בין התוצאות.`));
  const open=(key,label)=>{
    const n=selected(key).length;
    return `<button data-panel="${key}" aria-pressed="${state.panel===key}" aria-label="${safe(label)} · ${n} — ${safe(panels()[key])}">${label} · ${n}</button>`;
  };
  const quarters=b("01/04/2027 – 30/06/2027");
  const groups=Object.entries(newGroups()).map(([key,title])=>
    [title,quarters,[[key,t("New","חדש")]]]);
  const original=t("Original","מקור"), screened=t("Screened","סינון");
  groups.push([t("Sales guidance","תחזיות מכירות"), t("Announcement by ","פרסום עד ")+b("31/03/2027")+
    t(", filing by ",", דוח עד ")+b("30/04/2027"), [["software",t("Software","תוכנה")],["holiday",t("Holiday","חגים")]]],
    [t("Q1 2027 · Earlier","רבעון 1 בשנת 2027 · קודם"),quarters,[["q1-original",original],["q1-screened",screened]]],
    [t("Q2 2027","רבעון 2 בשנת 2027"),b("01/07/2027 – 30/09/2027"),[["q2-original",original],["q2-screened",screened]]],
    [t("Full year 2026","שנת 2026"),t("Through ","עד ")+b("06/03/2028"),[["annual-original",original],["annual-screened",screened]]]);
  const heads=[t("Forecast","תחזית"),t("Evidence window","מועדי בדיקה"),
    t("Open group","פתיחת קבוצה"),t("Graded","נבדקו מול תוצאה")];
  html("schedule",table(t("Prospective checks","מעקב אחר התחזיות"),heads,groups.map(([name,period,sets])=>
    `<tr><th scope="row">${name}</th>${cell(heads[1],period)}
      ${cell(heads[2],"<div>"+sets.map(([k,v])=>open(k,v)).join("")+"</div>","actions")}
      ${cell(heads[3],b("0 / "+sets.reduce((n,[k])=>n+selected(k).length,0)))}</tr>`)));
  set("coverage",t("All new calls target January–March 2027. The 271 earlier forecasts remain open. Some earlier panels share companies. Grade every group separately. Accuracy and uncertainty are unavailable until results arrive.",
    "כל התחזיות החדשות מתייחסות לינואר–מרץ 2027. כל 271 התחזיות הקודמות עדיין ממתינות לתוצאות. יש חפיפה בין החברות בקבוצות הקודמות. כל קבוצה תיבדק בנפרד. עד לפרסום התוצאות אין אפשרות להעריך את הדיוק ואת אי הוודאות."));
  html("ownership",ownership());
  set("ledgerTitle",t("Forecasts fixed in advance","תחזיות שנקבעו מראש"));
  fill("panel",t("Group","קבוצה"),panels());
  fill("search",t("Search this group","חיפוש בקבוצה"));
  set("reset",t("Clear filters","ניקוי מסננים"));
}
function pending(preserve=false){
  const key=state.panel, records=selected(key), fresh=key.startsWith("forward"), salesPanel=["software","holiday"].includes(key);
  const annual=key.startsWith("annual"), q1=key.startsWith("q1");
  el("filterBox").hidden=salesPanel;
  el("search").placeholder=salesPanel?t("Name or ticker","שם או סמל"):t("Company or issuer ID","שם חברה או מזהה מנפיק");
  const filters={all:t("All forecasts","כל התחזיות")};
  if(!fresh)Object.assign(filters,{both:t("Both ≠ Q3 alone","שני המדדים ≠ רבעון 3"),
    bothV6:t("Both ≠ v6","שני המדדים ≠ גרסה 6"),watch:t("With review flags","סומנו לבדיקה")});
  else Object.assign(filters,{comparatives:t("Comparative changes or gaps","שינויים או חוסרים בהשוואה"),accel:t("Acceleration ≠ Q3","האצה ≠ רבעון 3"),withheld:t("Abstentions","ללא תחזית באחת הבדיקות")});
  Object.assign(filters,{third:t("Q3 ≠ nine months","רבעון 3 ≠ תשעה חודשים")});
  if(annual)filters.eligible=t("With quarterly inputs","עם נתונים רבעוניים");
  fill("filter",t("Show forecasts","הצגת תחזיות"),filters);
  const query=el("search").value.trim().toLowerCase();
  const filtered=records.filter(item=>{
    if(salesPanel)return [item.cik,item.symbol,salesNames[item.symbol]].some(x=>x.toLowerCase().includes(query));
    const i=fresh?item:study.issuers[item], q=fresh?i.calls:i.quarter;
    const search=fresh?searchMatch(i,query):[i.name,item].some(x=>x.toLowerCase().includes(query));
    if(!search)return false;
    switch(state.filter){
      case "comparatives":return i.flags.includes("comparative");
      case "accel":return q.accel&&q.accel!==q.third;
      case "withheld":return !q.abstain||!q.scope;
      case "eligible":return !!q;
      case "third":return q&&q.third!==q.nine;
      case "both":return q&&q.both!==q.third;
      case "bothV6":return q&&q.both!==q.v6;
      case "watch":return i.control.length||i.alerts.asset_event||i.alerts.q3_recast||(annual&&i.alerts.annual_sales_flag);
      default:return true;
    }
  });
  let basis;
  if(fresh){
    const intro={forward:t("US companies with complete annual inputs.","חברות עם כתובת בארה״ב ונתונים שנתיים מלאים."),
      forwardMix:t("At least one non-US address per group. Annual inputs are complete.","בכל קבוצה לפחות חברה אחת עם כתובת מחוץ לארה״ב. הנתונים השנתיים מלאים."),
      forwardExt:t("US companies with incomplete annual inputs. No annual v6 score or additions are available.",
        "חברות עם כתובת בארה״ב ונתונים שנתיים חלקיים. אין ציון שנתי לגרסה 6 או לתוספות שלה.")};
    const eligible=records.filter(r=>r.calls.accel), differ=eligible.filter(r=>r.calls.accel!==r.calls.third).length;
    const marked=records.filter(r=>r.flags.includes("comparative")).length;
    basis=intro[key]+" "+t(`Acceleration differs from Q3 alone in ${differ} of ${eligible.length} available comparisons. The later audit flagged ${marked} groups with changed or missing comparative amounts.`,
      `השיטה לפי האצה שונה מהרבעון השלישי לבדו ב־${differ} מתוך ${eligible.length} השוואות זמינות. בבדיקה מאוחרת נמצאו שינויים או חוסרים בנתוני ההשוואה ב־${marked} קבוצות.`);
  }else if(salesPanel){
    basis=t("Sales in USD millions. The adjusted estimate beats the midpoint on absolute error only above the break-even amount.",
      "המכירות במיליוני דולרים. האומדן המתוקן מדויק יותר מאמצע הטווח לפי השגיאה המוחלטת רק מעל נקודת השוויון.");
  }else{
    const eligible=records.map(i=>study.issuers[i].quarter).filter(Boolean);
    const diff=eligible.filter(q=>q1?q.both!==q.third:q.third!==q.nine).length;
    const size=eligible.length;
    const type=key.endsWith("screened")?t("Both years must have unambiguous sales.","נדרשים נתוני מכירות חד־משמעיים בשתי השנים."):
      t("The initial sales rules apply.","חלים הכללים המקוריים לזיהוי מכירות.");
    basis=type+" "+(annual?t(`${size} of ${records.length} annual groups have quarterly evidence. These methods reuse the same outcome.`,
      `ב־${size} מתוך ${records.length} קבוצות שנתיות יש נתונים רבעוניים. כל השיטות נבדקות מול אותה תוצאה.`):
      q1?t(`Both additions differ from Q3 alone in ${diff} of ${size} calls. Check the January–March quarter.`,
        `שילוב שני המדדים שונה מהרבעון השלישי לבדו ב־${diff} מתוך ${size} תחזיות. הבדיקה תיעשה מול ינואר–מרץ.`):
      t(`Q3 differs from nine months in ${diff} of ${size} calls. Check April–June separately.`,
        `הכיוון לפי הרבעון השלישי שונה מתשעת החודשים ב־${diff} מתוך ${size} תחזיות. יש לבדוק את אפריל–יוני בנפרד.`));
  }
  set("basis",basis);
  page(filtered,state.page,"paging","list","match",records.length,(r,opened)=>
    fresh?caseEntry(r,opened,"accel"):salesPanel?sales(r,opened):financial(r,annual,opened),preserve);
}

function comparability(r){
  const audit=study.review[r.cik];
  const intro=t("Checks after the forecast","בדיקות לאחר קביעת התחזית");
  const amount=x=>x?b(fmt(Number(x),0)):missing();
  const detail=audit.comparisons.map(part=>{
    const index=[r.cik,...r.peers].indexOf(part.cik);
    const name=[r.name,...r.peerNames][index]||part.cik;
    const period=part.part==="second"?t("Q2 2025","רבעון 2 בשנת 2025"):t("Q3 2025","רבעון 3 בשנת 2025");
    const fields=[["sales",t("Sales","מכירות")],["income",t("Net income","רווח נקי")]];
    const amounts=fields.filter(([k])=>part[k+"_check"]!=="equal").map(([k,label])=>
      row(label+t(" · original"," · דוח מקורי"),amount(part["original_"+k]))+
      row(label+t(" · comparative"," · דוח השוואה"),amount(part["comparative_"+k]))).join("");
    const first=part.original_link?external(part.original_link,t("Original","דוח מקורי")):"";
    const next=part.comparison_link?external(part.comparison_link,t("Comparison","דוח השוואה")):"";
    return `<div class="issuer"><div><div class="name" dir="ltr">${safe(name)}</div><small>${period}</small></div><div>${first}${next}</div></div>${amounts}`;
  }).join("");
  const explanation=detail?t("Review the prior quarter’s original and comparative values, in that order, in USD. A difference can reflect rounding. These checks leave the frozen forecast intact.",
    "יש לבדוק את נתוני הרבעון המקביל. מוצגים הסכום המקורי ואחריו נתון ההשוואה, בדולרים. פער עלול לנבוע מעיגול. התחזית המקורית נשמרה."):
    t("The 2025 quarter amounts agreed across reports. Accounting continuity still needs review.",
    "נתוני הרבעונים של 2025 התאימו בין הדוחות. עדיין יש לבדוק רציפות חשבונאית.");
  const alert=r.cik==="0002065708"?`<p class="flag">${ownership()}</p>`:"";
  return `<h3>${intro}</h3>${alert}${row(t("Largest / smallest annual sales","יחס בין המכירות השנתיות הגבוהות לנמוכות"),b(fmt(audit.ratio)+"×"))}
    ${row(t("Previously studied members","חברות שנכללו בעבר במחקר"),b(audit.history+" / 3"))}
    <p class="${detail?"flag":"note"}">${explanation}</p>${detail}`;
}
