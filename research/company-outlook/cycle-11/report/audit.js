const auditLabels=()=>({
  forward:t("US · annual inputs","ארה״ב · נתונים שנתיים"),
  forwardMix:t("Mixed · annual inputs","מעורב · נתונים שנתיים"),
  forwardExt:t("Quarterly only","רבעוני בלבד")
});
const flags=()=>({
  comparative:t("Changed or missing comparatives","פער בנתוני השוואה"),
  attribution:t("Group and parent earnings differ","פער בין רווחי הקבוצה והאם"),
  missing_group:t("Group profit missing","חסר רווח מאוחד"),
  sale_break:t("Sales continuity","רציפות מכירות"),
  missing_prior:t("Prior figure unresolved","נתון קודם ללא אימות"),
  acquisition:t("Acquisition","רכישה"),
  disposal:t("Disposal","מכירת פעילות"),
  discontinued:t("Discontinued operations","פעילות שהופסקה"),
  charges:t("Charges or impairment","הוצאות או ירידת ערך"),
  fx:t("Foreign exchange","מטבע חוץ"),
  credit:t("Debt and liquidity","חוב ונזילות"),
  small:t("Small sales base","בסיס מכירות קטן"),
  scale:t("Scale","סדרי גודל"),
  conflict:t("Q3 differs from nine months","פער בין הרבעון לתשעה חודשים"),
  control:t("Control or proposed deal","שליטה או עסקה מוצעת")
});
const hasFlag=(row,key)=>row.flags.split(" ").includes(key);
const flagText=row=>row.flags.split(" ").filter(Boolean).map(f=>flags()[f]).filter(Boolean).join(" · ");
function changed(r,key){return r.review[key]&&r.review[key]!==r.review.third}
function originalColumns(member,records){
  const group=records.filter(r=>r.cik===member.cik);
  if(!group.length)return "";
  return group.map(r=>{
    const label=r.part==="second"?t("Q2 2025","רבעון 2 בשנת 2025"):t("Q3 2025","רבעון 3 בשנת 2025");
    const update=r.resolved;
    const recovered=update.review==="period"||update.review.startsWith("face_");
    const changes=[
      {cells:[t("Sales","מכירות"),num(r.original_sales),num(r.comparative_sales),...(recovered?[num(update.old_sales)]:[])]},
      {cells:[t("Net income","רווח נקי"),num(r.original_income),num(r.comparative_income),...(recovered?[num(update.old_income)]:[])]}];
    return '<h4>'+label+'</h4>'+table(label,[t("USD","דולר"),t("Original screen","סינון מקורי"),
      t("Shown in 2026","הוצג ב־2026"),...(recovered?[t("2025 after review","2025 אחרי בדיקה")]:[])],changes)+
      (recovered?note(update.review==="period"?
        t("The initial search selected a different period. The matching period was recovered after the forecast.",
          "בחיפוש הראשון נמצא דוח לתקופה אחרת. הדוח המתאים אותר לאחר קביעת התחזית."):
        t("The profit line was read directly from the original statement after registration.",
          "אחרי הרישום נבדקה שורת הרווח בדוח המקורי עצמו.")):"")+
      links([href(r.original_link,t("Initial filing","דוח בבדיקה הראשונה")),
        update.old_url!==r.original_link?href(update.old_url,t("Matched period","תקופה תואמת")):"",
        href(r.comparison_link,t("Later filing","דוח מאוחר יותר"))]);
  }).join("");
}
function annualReview(r){
  const current=r.annual;
  if(!current)return note(t("Annual v6 lacks complete inputs for this group.","בקבוצה זו אין נתונים מלאים לגרסה 6 השנתית."));
  const annual=t("Annual v6 · separate earnings test","גרסה 6 השנתית · בדיקת רווח נפרדת");
  const amounts=[t("Company","חברה"),t("Sales","מכירות"),t("Parent income","רווח המיוחס לאם"),t("Group income","רווח מאוחד")];
  const bodies=r.members.map(m=>({cells:[name(m.name),...["sales","income","group"].map(k=>
    num(m.annual[k+"24"])+" / "+num(m.annual[k+"25"]))]}));
  return fold("annual-"+r.cik,annual,
    line(t("Original v6","גרסה 6 מקורית"),num(current.v6,1)+" · "+direction(current.v6_direction))+
    line(t("Partial adjustment","התאמה חלקית"),num(current.partial_score,1)+" · "+direction(current.partial_direction))+
    line(t("Members with both years reported","חברות עם רווח מאוחד בשתי השנים"),pair(current.explicit_members,3))+
    line(t("Strict score","ציון על בסיס נתונים מלאים"),num(current.strict_score,1))+
    note(t("Amounts for 2024 / 2025 in US dollars. The partial test substitutes both years of consolidated profit when supported. The strict test requires this basis for all three companies. The annual score is separate from the quarterly direction.",
      "הסכומים מוצגים בדולר ארה״ב לשנים 2024 ו־2025 לפי הסדר. הבדיקה החלקית משתמשת ברווח המאוחד כשיש נתונים לשתי השנים. הבדיקה המלאה מחייבת בסיס זהה בשלוש החברות. הציון השנתי נפרד מהכיוון הרבעוני."))+
    table(annual,amounts,bodies));
}
function memberReview(r,m,i){
  const base=[r.links,...r.peerLinks][i];
  const role=i?t("Original peer","חברת השוואה מקורית"):t("Target","חברה נבדקת");
  const sources=links([href(base.annual,t("Annual 2025","שנתי 2025")),
    href(m.matched_prior,t("Prior Q3","רבעון 3 קודם")),href(m.q2_url,t("Q2 2026","רבעון 2 בשנת 2026")),
    href(m.q3_url,t("Q3 2026","רבעון 3 בשנת 2026"))]);
  const amounts=[
    [t("Sales","מכירות"),num(m.sales)],
    [t("Profit attributable to parent","רווח המיוחס לחברה האם"),num(m.income)],
    [t("Group profit","רווח מאוחד"),num(m.profit_loss)],
    [t("Noncontrolling interests","זכויות שאינן מקנות שליטה"),num(m.nci)],
    ...(m.preferred?[[t("Preferred claim","זכויות בכורה"),num(m.preferred)]]:[]),
    [t("Continuing income","רווח מפעילות נמשכת"),num(m.continuing)],
    [t("Margin · parent","שיעור רווח · חברה אם"),pc(m.margin)],
    [t("Margin · group","שיעור רווח · מאוחד"),pc(m.group_margin)]];
  const context=[
    [t("2025 sales · comparative","מכירות 2025 · נתון השוואה"),num(m.prior_sales)],
    [t("2025 sales · original","מכירות 2025 · נתון מקורי"),num(m.earlier_sales)],
    [t("Growth · comparative","צמיחה לפי נתון ההשוואה"),pc(m.growth)],
    [t("Growth · original","צמיחה לפי הנתון המקורי"),pc(m.earlier_growth)],
    [t("Operating cash flow · nine months","תזרים מפעילות שוטפת · תשעה חודשים"),num(m.cash9)],
    [t("Cash flow less group profit / sales · nine months","תזרים פחות רווח מאוחד ביחס למכירות · תשעה חודשים"),pc(m.cash_gap9)],
    [t("Interest expense · nine months","הוצאות ריבית · תשעה חודשים"),num(m.interest9)],
    [t("Interest coverage · nine months","כיסוי ריבית · תשעה חודשים"),absent(m.cover9)?missing():b(format(m.cover9,2)+"×")],
    [t("Long-term debt incl. current maturities","חוב לזמן ארוך כולל חלויות שוטפות"),num(m.debt)],
    [t("Principal due within one year","קרן לפירעון בשנה הקרובה"),num(m.next_maturity_tag)],
    [t("Cash and equivalents","מזומנים ושווי מזומנים"),num(m.cash)],
    [t("Current ratio","יחס שוטף"),absent(m.current_ratio)?missing():b(format(m.current_ratio,2)+"×")]];
  const card=(title,fields)=>'<div><h4>'+title+'</h4>'+fields.map(a=>line(...a)).join("")+'</div>';
  const description=tr([m.note_en,m.note_he]);
  return '<div class="member"><div class="between"><h3>'+name(m.name)+'</h3>'+sources+'</div>'+
    '<small>'+role+' · '+b(m.cik)+'</small>'+
    (description?'<p>'+description+'</p>':"")+
    (flagText(m)?note(t("Review flags","סימונים לבדיקה")+" · "+flagText(m)):"")+
    '<div class="split">'+card(t("Q3 2026 · USD","רבעון 3 בשנת 2026 · דולר"),amounts)+
    card(t("Comparisons and financing · USD","השוואות ומימון · דולר"),context)+'</div>'+
    (m.debt_conflict==="1"?flag(t("Debt total and components disagree. Withhold the balance.","החוב המדווח אינו תואם לסכום רכיביו. היתרה הושמטה.")+" "+num(m.debt_total_tag)+" ≠ "+num(m.debt_sum)):"")+
    originalColumns(m,r.comparisons)+m.ytd.map(y=>{
      const period=y.part==="second"?t("First half 2025","מחצית ראשונה בשנת 2025"):t("Nine months 2025","תשעה חודשים בשנת 2025");
      return fold("earlier-"+m.cik+"-"+y.part,period+" · "+t("Cumulative figures","נתונים מצטברים"),
        table(period,[t("USD","דולר"),t("Filed in 2025","דווח ב־2025"),t("Shown in 2026","הוצג ב־2026")],
          [{cells:[t("Sales","מכירות"),num(y.old_sales),num(y.comparative_sales)]},
           {cells:[t("Net income","רווח נקי"),num(y.old_income),num(y.comparative_income)]}])+
        links([href(y.old_url,t("Earlier filing","דוח קודם")),href(y.current_url,t("Comparative","דוח השוואה"))]));
    }).join("")+'</div>';
}
function groupDetails(r){
  const a=r.review, other=shadow[r.cik];
  const summary=quick(t("Fixed Q3","רבעון 3 מקורי"),direction(a.third))+
    quick(t("Partial","חלקי"),direction(a.partial_third))+quick(t("Strict","מלא"),direction(a.strict_third));
  const descriptions=flagText(a);
  const methods=[
    [t("Frozen Q3","רבעון 3 מקורי"),a.original_growth_gap,a.original_margin_gap,a.third],
    [t("Group profit where available","רווח מאוחד כשזמין"),a.original_growth_gap,a.partial_margin_gap,a.partial_third],
    [t("Group profit for all three","רווח מאוחד בשלוש החברות"),a.original_growth_gap,
      a.strict_third?a.partial_margin_gap:null,a.strict_third],
    [t("Continuing income where available","רווח מפעילות נמשכת כשזמין"),a.original_growth_gap,a.partial_continuing_margin_gap,a.partial_continuing_third],
    [t("Earlier sales for all three","מכירות קודמות בשלוש החברות"),a.earlier_growth_gap,a.original_margin_gap,a.earlier_third]
  ];
  const tableName=t("Accounting sensitivities","רגישות לבסיס החשבונאי");
  const summaryTable=table(tableName,[t("Input basis","בסיס הנתונים"),t("Growth gap","פער בצמיחה"),t("Margin gap","פער ברווחיות"),
    t("Direction","כיוון")],methods.map(([title,g,m,d],i)=>({cells:[title,raw(g),raw(m),direction(d)],cls:i===0?"chosen":""})));
  const alt=fold("shadow-"+r.cik,t("Peer alternatives","חלופות לבחירת חברות השוואה"),
    "<p>"+tr(other.why)+"</p>"+caseBody(other,t("Original Q3","רבעון 3 מקורי"))+
    links(other.links.map((url,i)=>href(url,t("Source ","מקור ")+(i+1)))));
  return entry("audit-"+r.cik,r.name,summary,
    note(auditLabels()[r.sample]+" · "+b("SIC "+r.sic)+" · "+t("Ratio of highest to lowest annual sales","יחס בין המכירות השנתיות הגבוהות לנמוכות")+" "+b(format(r.ratio,2)+"×"))+
    (descriptions?flag(descriptions):"")+summaryTable+
    note(t("The gaps subtract peer medians in percentage points. These checks leave the original forecast and reference group unchanged.",
      "הפערים מוצגים בנקודות אחוז ביחס לחציון חברות ההשוואה. התחזית המקורית וקבוצת הייחוס שלה נשמרות בכל הבדיקות."))+
    alt+peerTests(other)+annualReview(r)+r.members.map((m,i)=>memberReview(r,m,i)).join(""));
}
function auditList(){
  const rows=auditRows.filter(r=>{
    if(state.auditPanel!=="all"&&r.sample!==state.auditPanel)return false;
    if(!match(state.auditQuery,r.name,r.cik,r.sic,r.peers,r.peerNames,shadow[r.cik].proposed))return false;
    switch(state.auditFlag){
      case "all":return true;
      case "changed":return changed(r,"partial_third");
      case "earlier":return changed(r,"earlier_third");
      case "strict":return Boolean(r.review.strict_third);
      case "both":return hasFlag(r.review,"comparative")&&hasFlag(r.review,"attribution");
      default:return hasFlag(r.review,state.auditFlag);
    }
  });
  page(rows,auditRows.length,"auditPage",groupDetails);
}
function qualityTable(){
  const title=t("Does stronger documentation predict better results?","האם תיעוד מלא יותר מנבא הצלחה?");
  const rows=Object.entries(data.quality).flatMap(([method,blocks])=>blocks.filter(r=>r.attempts).map(r=>({
    cells:[method==="v6"?t("Annual v6","גרסה 6 שנתית"):t("Following Q1 · Q3 rule","רבעון 1 הבא לפי רבעון 3"),
      pair(r.checks,4),num(r.attempts),pair(r.hits,r.n),bar(r.n?r.hits/r.n:null)]})));
  return fold("quality",title,
    note(t("The known 2020–2025 replays count four evidence checks across the whole group. These cover sales bases of at least $1 million, a consistent sales bridge, explicit group profit and available operating cash flow with earnings. Each line shows one horizon and one evidence count with at least one attempt.",
      "בבדיקה החוזרת של התוצאות הידועות לשנים 2020–2025 נספרו ארבע בדיקות לכל הקבוצה. אלה כוללות בסיסי מכירות של מיליון דולר לפחות, התאמה בסיכומי המכירות, רווח מאוחד מפורש וזמינות תזרים מפעילות שוטפת לצד רווח. כל שורה מתייחסת לאופק תחזית אחד ולמספר בדיקות עם ניסיון אחד לפחות."))+
    table(title,[t("Reference","בסיס"),t("Checks met","בדיקות שעברו"),t("Attempts","ניסיונות"),
      t("Correct / graded","נכונות מתוך תוצאות"),t("Accuracy","דיוק")],rows)+
    note(t("Neither sequence rises consistently. The highest evidence count covers a small, selected subset. This checklist does not estimate the probability of a correct call.",
      "בשני הרצפים אין עלייה עקבית. הקבוצה שעברה את כל הבדיקות קטנה ונבחרה לפי זמינות הנתונים. מספר הבדיקות אינו אומדן להסתברות להצלחה.")));
}
function audit(){
  const strict=auditRows.filter(r=>r.review.strict_third);
  const delta=auditRows.filter(r=>changed(r,"partial_third"));
  const earlier=auditRows.filter(r=>r.review.earlier_third);
  const both=auditRows.filter(r=>hasFlag(r.review,"comparative")&&hasFlag(r.review,"attribution"));
  const change=t("Changed calls","תחזיות שהשתנו");
  const reviewFlags={all:t("All groups","כל הקבוצות"),...Object.fromEntries(Object.entries(flags())
    .filter(([key])=>auditRows.some(r=>hasFlag(r.review,key))))};
  Object.assign(reviewFlags,{
    both:t("Both primary flags","שני הסימונים המרכזיים"),changed:t("Change with group profit","שינוי לפי הרווח המאוחד"),
    strict:t("Complete group profit","רווח מאוחד בכל החברות"),earlier:t("Change with earlier sales","שינוי לפי מכירות קודמות")
  });
  const countLabel=(n,en,he)=>'<button data-flag="'+n+'">'+t(en,he)+'</button>';
  const summary=t("Across 77 groups, the 22 with comparative issues and 46 with different parent and group earnings overlap in "+both.length+" groups. A flag calls for a filing review. It does not establish an accounting error.",
    "מתוך 77 קבוצות, ב־22 נמצאה בעיה בנתוני ההשוואה וב־46 נמצא פער בין הרווח המאוחד לרווח המיוחס לחברה האם. שתי התופעות הופיעו יחד ב־"+both.length+" קבוצות. הסימון מחייב בדיקה בדוחות. הוא אינו הוכחה לטעות חשבונאית.");
  const details=t("The frozen Q3 call uses profit attributable to the parent and prior sales shown in the same filing. The partial check substitutes consolidated profit wherever disclosed. The strict check requires it for all three members. The earlier-sales check uses 2025 originals where available for all three. Mixing accounting bases can itself create a difference.",
    "תחזית הרבעון השלישי שנקבעה מראש משתמשת ברווח המיוחס לחברה האם ובמכירות המקבילות שמוצגות באותו דוח. בבדיקה החלקית משתמשים ברווח מאוחד בכל מקום שבו הוא זמין. בבדיקה המלאה הוא נדרש מכל שלוש החברות. הבדיקה הנוספת מתבססת על דוחות המכירות המקוריים לשנת 2025 כשיש נתונים לכל השלוש. ערבוב בסיסי דיווח עלול ליצור פער בעצמו.");
  const rows=[
    [t("Partial earnings","רווח מאוחד לפי זמינות"),delta.length,auditRows.length],
    [t("Strict earnings","רווח מאוחד לכל החברות"),strict.filter(r=>changed(r,"strict_third")).length,strict.length],
    [t("Continuing income","רווח מפעילות נמשכת"),auditRows.filter(r=>changed(r,"partial_continuing_third")).length,auditRows.length],
    [t("Earlier sales","מכירות מהדוח הקודם"),earlier.filter(r=>changed(r,"earlier_third")).length,earlier.length]];
  html("content",intro(summary)+'<div class="tabs">'+countLabel("comparative","22 · Comparatives","22 · נתוני השוואה")+
    countLabel("attribution","46 · Attribution","46 · ייחוס הרווח")+
    countLabel("both",both.length+" · Both",both.length+" · שניהם")+'</div>'+
    table(change,[t("Separate check","בדיקה נפרדת"),t("Changed / available","שינוי מתוך זמינות"),t("Share changed","שיעור השינויים"),t("Available / all","זמינות מתוך כלל הקבוצות")],
      rows.map(([label,n,total])=>({cells:[label,pair(n,total),bar(total?n/total:null),pair(total,auditRows.length)]})))+
    note(details)+
    note(t("A second review matched 430 of 462 standalone quarters on both sales and profit. Twenty-eight still differed and four lacked a comparable filing. The 22-group filter retains all initial exceptions. Additional six- and nine-month comparisons are separate.",
      "בבדיקה נוספת נמצאה התאמה במכירות וברווח ב־430 מתוך 462 רבעונים נפרדים. ב־28 נשאר פער ובארבעה לא נמצא דוח מתאים. המסנן של 22 הקבוצות שומר את כל החריגות המקוריות. בדיקות של שישה ותשעה חודשים מוצגות בנפרד."))+
    note(t("The continuing-income check uses the IncomeLossFromContinuingOperations tag when available. The partial tests retain parent income when a replacement is missing. Text matches can refer to past transactions. The scale screen marks sales spreads above tenfold, or growth or margins above 100% in absolute value.",
      "בבדיקת הפעילות הנמשכת משתמשים בתג IncomeLossFromContinuingOperations כשהוא זמין. כשנתון הרווח החלופי חסר נשאר הסכום המקורי, למעט בבדיקה המלאה. אזכורים בדוח עשויים לעסוק בעסקאות מהעבר. סינון סדרי הגודל מסמן פער של יותר מפי עשרה במכירות או צמיחה או שיעור רווח מעל 100% בערך מוחלט."))+
    qualityTable()+'<section>'+heading(t("Original statements for all 231 companies","דוחות המקור של כל 231 החברות"))+
    note(t("Open a group to compare the target with its two peers. Amounts are in US dollars. Debt and liquidity are at 30/09/2026. Unavailable figures remain missing. Filters apply only to the company list.",
      "פתיחת קבוצה מציגה את החברה הנבדקת ואת שתי חברות ההשוואה. הסכומים בדולר ארה״ב. החוב והנזילות נכונים ל־30/09/2026. סכום חסר נשאר חסר. הסינון חל על רשימת החברות בלבד."))+
    '<div class="filters">'+query("auditQuery")+select("auditPanel",t("Cycle 10 panel","קבוצה מסבב 10"),
      {all:t("All panels","כל הקבוצות"),...auditLabels()})+select("auditFlag",t("Check","בדיקה"),reviewFlags,"long")+reset()+'</div>'+ledger()+'</section>');
  bindList("auditPage","auditQuery",["auditPanel","auditFlag"],auditList);
  for(const button of document.querySelectorAll("[data-flag]"))button.onclick=()=>{
    state.auditPage=0;state.auditQuery="";state.auditPanel="all";state.auditFlag=button.dataset.flag;
    render();el("auditFlag").focus();el("auditFlag").scrollIntoView({block:"center"});
  };
}
