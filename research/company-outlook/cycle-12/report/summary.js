const horizons=()=>({annual:t("Current year","השנה השוטפת"),fourth:t("Implied Q4","רבעון 4 מחושב"),q1:t("Next Q1","רבעון 1 הבא"),q2:t("Next Q2","רבעון 2 הבא")});
const reference=h=>h==="annual"?"v6":"third";
const metric=(h,m)=>D.metrics.find(r=>r.horizon===h&&r.method===m);
const chooseH=()=>pills("h",t("Forecast horizon","טווח התחזית"),horizons());
const histNote=()=>note(t("Known US outcomes from 2020–2025 origins. The current year includes nine observed months. Q4 is the difference between annual and nine-month statements. Q1 and Q2 are wholly ahead of the forecast date.","תוצאות אמריקאיות ידועות לתחזיות מהשנים 2020–2025. תשעה חודשים מהשנה השוטפת כבר נצפו. רבעון 4 מחושב כהפרש בין הדוח השנתי לדוח תשעת החודשים. רבעונים 1 ו־2 עתידיים במלואם במועד התחזית."));
function summary(){
  const items=["v6","third","nine","persistence","neutral"].map(k=>metric(S.h,k));
  const chart=items.map(r=>`<div class="chart-row"><div>${model(r.method)}<small>${pair(r.hits,r.n)}</small></div>${track(r.accuracy,r.method===reference(S.h)?"":"blue")}<b>${pct(r.accuracy)}</b></div>`).join("");
  const ratings={benefit:t("Benefit","תועלת"),evidence:t("Evidence","ראיות"),effort:t("Effort","מאמץ"),risk:t("Risk","סיכון")};
  return lead(t("The latest standalone quarter remains the reference for quarterly research. No new independent historical test or completed prospective forecast supports a replacement.","הרבעון הנפרד האחרון נשאר בסיס ההשוואה במחקר הרבעוני. אין מבחן היסטורי בלתי תלוי חדש או תחזית חדשה שהתממשה התומכים בהחלפה."))+
    stats([[num(2111),t("Pending forecasts","תחזיות ממתינות"),"pending"],[num(784),t("Company records","רשומות חברות"),"audit"],[num(64),t("New groups","קבוצות חדשות"),"confidence"],[num(0),t("New validation results","תוצאות אימות חדשות"),"sources"]])+
    `<div class="split">${panel(h2(t("Accuracy on known outcomes","דיוק בתוצאות ידועות"))+chooseH()+`<div class="chart">${chart}</div>`+
      note(t("Correct / graded, on a 0–100% scale. All five methods issued 850 calls. The reference is ","תחזיות נכונות מתוך תוצאות זמינות, בסולם 0%–100%. בכל חמש השיטות ניתנו 850 תחזיות. בסיס ההשוואה הוא ")+model(reference(S.h))+".")+
      `<a href="#history">${t("Compare methods and coverage","להשוואת השיטות והכיסוי")}</a>`)}
      ${panel(h2(t("What the results mean","פירוש התוצאות"))+
        p(S.h==="annual"?t("Nine months matched 600 of 723 full-year directions. The annual total already contains those months. A high match rate here cannot establish accuracy for a year that has yet to begin.","תשעת החודשים התאימו לכיוון השנתי ב־600 מתוך 723 מקרים. הסכום השנתי כבר כולל חודשים אלה. שיעור ההתאמה הגבוה אינו מעיד על הדיוק בשנה שטרם החלה."):
        t("The forecast compares sales growth and net margin with the original peers. Opposite signs count as severe errors. Missing outcomes stay ungraded.","התחזית משווה צמיחה במכירות ושיעור רווח נקי לחברות ההשוואה המקוריות. תחזית בסימן הפוך היא טעות חמורה. תוצאה חסרה אינה מקבלת ציון."))+
        histNote()+
        line(t("Graded observations","תצפיות עם תוצאה"),num(items[0].n))+
        line(t("Maximum with no company reuse","מקסימום ללא חזרה על חברה"),num(D.no_reuse.find(r=>r.sample===S.h+"_reference").max_without_company_reuse))+
        tip(t("The 409 earlier and 1,702 newly registered forecasts share a December 2026 origin. Many reuse the same firms. All are pending.","409 התחזיות הקודמות ו־1,702 התחזיות שנרשמו כעת מקורן בדצמבר 2026. רבות מהן מתייחסות לאותן חברות. כולן ממתינות לתוצאות."))+
        links([`<a href="#confidence">${t("Review uncertainty","לבדיקת אי הוודאות")}</a>`,`<a href="#pending">${t("Filing timeline","למועדי הדיווח")}</a>`]))}</div>`+
    (S.h==="annual"?followingYear():"")+
    h2(t("Priorities for the next review","סדר עדיפויות לבדיקה הבאה"))+
    note(t("The order reflects research judgment. Ratings run from 1 (low) to 3 (high). They describe the proposed work only.","הסדר מבוסס על שיקול דעת מחקרי. הדירוג נע בין 1 (נמוך) ל־3 (גבוה) ומתייחס לעבודה המוצעת בלבד."))+
    `<div class="rank">${D.content.decisions.map(r=>`<article class="panel"><div>${p(tr(r))}<div class="tags">${Object.entries(ratings).map(([k,v])=>`<span>${v} <b>${num(r[k])}</b></span>`).join("")}</div></div></article>`).join("")}</div>`+
    h2(t("Findings and rejected alternatives","ממצאים וחלופות שנדחו"))+
    panel(p(t("A review after registration found swapped owner and group earnings tags for Infobird. MicroCloud Hologram and iQSTEL repeated consolidated losses in both tags. The original predictions remain frozen.","בבדיקה לאחר הרישום נמצא שהתגים של הרווח לבעלים והרווח המאוחד הוחלפו בחברת אינפובירד. במיקרוקלאוד הולוגרם ובאיי־קיו־אס־טל שני התגים הציגו את ההפסד המאוחד. התחזיות המקוריות נשמרו ללא שינוי."))+
      links(["0001815566","0001841209","0001527702"].map(k=>'<a data-cik="'+k+'" href="#audit">'+firm(k)+'</a>')))+
    D.content.findings.map(r=>panel(p(tr(r)))).join("");
}
function mistakes(){
  const investigations=D.content.cases.map(r=>panel(h2(b(r.name))+p(tr(r))+links(r.urls.map((url,i)=>fileLink(url,t("Source ","מקור ")+(i+1)))))).join("");
  return lead(t("Three known Q1 errors were selected after the outcomes were visible. The original peer groups stay fixed. Each table compares one target with three peers, using the filings available at the time.","שלוש טעויות ידועות ברבעון הראשון נבחרו לאחר שהתוצאות כבר נחשפו. חברות ההשוואה המקוריות נשמרו. בכל טבלה מופיעות חברה נבדקת ושלוש חברות השוואה לפי הדוחות שהיו זמינים באותו מועד."))+
    investigations+h2(t("Reconstruct the errors","שחזור הטעויות"))+
    note(t("Sales and earnings are in USD. Growth compares with the same quarter a year earlier. Each gap subtracts the peer median, in percentage points. The first row is the target.","הסכומים בדולר ארה״ב. הצמיחה מחושבת מול הרבעון המקביל אשתקד. הפערים הם ההפרש מחציון חברות ההשוואה בנקודות אחוז. החברה הנבדקת בשורה הראשונה."))+
    D.failures.map(r=>fold(r.cik,row(b(r.name),t("Forecast","תחזית"),direction(r.interim.value),t("Outcome","תוצאה"),direction(r.outcome.value)),
      ["interim","outcome"].map(k=>{
        const x=r[k],title=date(x.rows[0].end);
        return h3(title)+p(t("Growth gap ","פער צמיחה ")+pp(x.growth)+" · "+t("Margin gap ","פער שיעור רווח ")+pp(x.margin)+" · "+direction(x.value))+
        table(t("Quarterly filings","דיווחים רבעוניים"),[t("Company","חברה"),t("Sales","מכירות"),t("Prior sales","מכירות קודמות"),t("Parent profit","רווח לבעלים"),t("Growth","צמיחה"),t("Margin","שיעור רווח"),t("Filed","הוגש")],x.rows.map(v=>[b(D.inputs["quarter-2024-"+v.cik]?.name||v.cik),num(v.sales),num(v.prior),num(v.net),pc(v.growth,2),pc(v.margin,2),fileLink(v.url,date(v.filed))]));
      }).join(""))).join("");
}
function sources(){
  return lead(t("Historical validation remains open. Earlier studies exposed the US outcomes, including failed comparisons. Repeating an analysis cannot restore an independent test.","האימות ההיסטורי טרם הושלם. תוצאות המדגם האמריקאי כבר נחשפו במחקרים קודמים, כולל השוואות שנכשלו. חזרה על הניתוח אינה יוצרת מדגם בלתי תלוי."))+
    panel(h2(t("What qualifies as evidence","מה נחשב לראיה"))+
      p(t("The research concerns reported sales growth and net profit margin relative to peers. It makes no forecast of share returns. Each gap equals the target’s percentage minus the median of the other firms. The quarterly rule requires both gaps above +1 and +0.5 points respectively for positive, or both below −1 and −0.5 for negative. Other valid pairs are neutral.","המחקר עוסק בצמיחת המכירות המדווחות ובשיעור הרווח הנקי ביחס לחברות השוואה. אין כאן תחזית לתשואת מניות. כל פער הוא שיעור החברה פחות חציון האחרות. כיוון רבעוני חיובי דורש פערים מעל 1 ו־0.5 נקודות אחוז בהתאמה. כיוון שלילי דורש ששניהם יהיו מתחת למינוס 1 ומינוס 0.5. שאר הצמדים התקינים ניטרליים."))+
      p(t("Annual v6 uses a separate score based on growth, margins, free cash flow, debt and balance sheet measures. Its live requirements remain at least 30 observations, 75% matches and a Wilson lower bound of at least 75%. The controls, historical comparisons and pending forecasts add zero live observations.","בגרסה השנתית 6 הציון מחושב בנפרד לפי צמיחה, רווחיות, תזרים חופשי, חוב ונתוני מאזן. אימות בפועל דורש לפחות 30 תצפיות, לפחות 75% התאמות וגבול תחתון של וילסון של 75% לפחות. הבקרות, ההשוואות ההיסטוריות והתחזיות הממתינות אינן מוסיפות תצפיות לאימות בפועל."))+
      tip(t("26,460 control executions represent 25,800 distinct input rows after rounding and excluding the case number. They test arithmetic and safeguards. Predictive credit is zero.","26,460 הרצות בקרה מייצגות 25,800 שורות קלט שונות לאחר עיגול והשמטת מספר המקרה. הן בודקות חישובים ומנגנוני בקרה. תרומתן לאימות יכולת החיזוי היא אפס.")))+
    h2(t("International filing reserve","מאגר דוחות בינלאומי לבדיקה עתידית"))+
    p(tr(D.content.findings[0]))+
    table(t("Year-end filing indexes","קטלוג דוחות סוף שנה"),[t("Index","קטלוג"),t("Entities","ישויות"),t("Timely publication","פרסום במועד"),t("Timely, no recorded errors","במועד וללא שגיאות רשומות"),t("Indexed in time","נרשמו במועד"),t("Both dates timely","שני המועדים תקינים")],
      D.international.map(r=>[link(D.international_sources.find(v=>v.year===r.year).url,b(r.year)),num(r.dec_entities),num(r.authority),num(r.authority_clear),num(r.indexed),num(r.both)]))+
    note(t("These counts include December year ends published or indexed by 30 June of the next year. Both dates were timely and no errors were recorded for 830 distinct entities over four years, allowing at most 276 groups. Yearly counts overlap.","הספירה מתייחסת לסוף שנת דיווח בדצמבר ולפרסום או רישום עד 30 ביוני שלאחר מכן. לאורך ארבע השנים נמצאו 830 ישויות שונות עם שני מועדים תקינים וללא שגיאות רשומות, לכל היותר 276 קבוצות. קיימת חפיפה בין השנים."))+
    p(t("For 31/12/2023 year ends the index lists 4,656 records and 4,128 legal entities. No entity has both publication and index dates in 01/01/2024–30/06/2024. Only metadata was screened. Industry, ownership and reporting comparability remain unresolved.","עבור שנת דיווח שהסתיימה ב־31/12/2023 נמצאו 4,656 רשומות ו־4,128 ישויות משפטיות. לא נמצאה ישות שגם מועד הפרסום וגם מועד הרישום שלה חלו בין 01/01/2024 ל־30/06/2024. נבדקו רק נתוני הקטלוג. התאמת הענף, הבעלות ובסיס הדיווח עדיין טעונות בירור."))+
    fold("countries",t("2023 coverage by country","כיסוי לפי מדינה בשנת 2023"),table(t("Filing dates","מועדי הדיווח"),[t("Country","מדינה"),t("Records","רשומות"),t("Entities","ישויות"),t("Published","פורסמו"),t("Indexed","נרשמו"),t("Both","שניהם")],D.capacity.map(r=>[r.country==="all"?allLabel():b(r.country),num(r.records),num(r.unique),num(r.authority),num(r.indexed),num(r.both)])))+
    h2(t("Research sources","מקורות המחקר"))+
    note(t("Links open online in a new tab. Company, peer and error records link directly to source statements. The report itself runs offline. All evidence is frozen as of 13/12/2026. Local timestamps and hashes cannot certify external custody or blinding.","קישורים נפתחים בכרטיסייה חדשה ומחייבים חיבור לרשת. ברשומות החברות, ההשוואות והטעויות מופיעים קישורים לדוחות המקוריים. הדוח עצמו פועל ללא רשת. הנתונים נכונים ל־13/12/2026. חותמות זמן וגיבוב מקומיים אינם מאמתים שמירה חיצונית או סמיות."))+
    panel(D.content.sources.map(r=>p(link(r.url,tr(r)))).join(""));
}

function followingYear(){
  const title=t("A full year after the forecast","שנה שלמה לאחר מועד התחזית");
  return panel(h2(title)+
    p(t("In a separate review of 2020–2024 forecasts, only 133 of 781 attempts had a following-year outcome for every original member. Q3 matched 78, nine months 66, neutral 61, prior-year persistence 59 and annual v6 52. At most 25 cases avoided company reuse. Severe selection bias and wide intervals limit these already known results.","בבדיקה נפרדת של תחזיות מהשנים 2020–2024, רק ב־133 מתוך 781 ניסיונות נמצאה תוצאה לשנה העוקבת לכל חברות הקבוצה המקורית. הרבעון השלישי התאים ב־78 מקרים, תשעת החודשים ב־66, תחזית ניטרלית ב־61, חזרה על השנה הקודמת ב־59 וגרסה 6 השנתית ב־52. לכל היותר 25 מקרים לא כללו חזרה על אותן חברות. הטיית בחירה חמורה ורווחי סמך רחבים מגבילים את המסקנות מתוצאות שכבר נחשפו."))+
    fold("following",t("Compare following-year methods","השוואת שיטות לשנה העוקבת"),
      note(t("The primary comparison here is prior-year persistence against nine months. The final column counts nine-month matches on each identical set of outcomes.","ההשוואה העיקרית כאן היא חזרה על השנה הקודמת מול תשעה חודשים. העמודה האחרונה מציגה את מספר ההתאמות של תשעה חודשים בכל מדגם זהה."))+
      table(title,[t("Method","שיטה"),t("Issued / attempts","תחזיות מתוך ניסיונות"),t("Matches","התאמות"),t("Accuracy","דיוק"),t("Nine-month matches","התאמות תשעה חודשים")],
        D.following.map(r=>[lagLabels()[r.method]||model(r.method),pair(r.issued,r.attempted),pair(r.hits,r.n),bar(r.accuracy),+r.n?num(r.reference_hits):na()]))));
}
