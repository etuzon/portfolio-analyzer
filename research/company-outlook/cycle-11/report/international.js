const foreignMember=(year,cik)=>data.foreignCompanies[year+"-"+cik];
const registered=(r,key)=>r[key]?r[key].split(" "):[];
const internationalYears=[...new Set(data.foreign.map(r=>r.y))];
function companyUrl(cik,filing){
  const id=filing.acc;
  if(filing.url)return filing.url;
  return id?"https://www.sec.gov/Archives/edgar/data/"+Number(cik)+"/"+id.replaceAll("-","")+"/"+id+"-index.htm":"";
}
function foreignFailure(code){
  return {
    absent_changed_or_joint:t("No original on the same form with one issuer","אין דוח מקורי באותו טופס למנפיק יחיד"),
    missing_or_conflicting:t("Missing or conflicting evidence","מידע חסר או סותר"),
    basis:t("Taxonomy, currency or revenue basis changed","שינוי בסיווג, במטבע או בבסיס ההכנסות"),
    multiple_units:t("More than one currency or taxonomy qualifies","יותר ממטבע או סיווג אחד מתאימים"),
    comparative_changed:t("Comparative sales differ from the first report","מכירות ההשוואה שונות מהדוח המקורי")
  }[code];
}
function foreignCompany(r,cik){
  const m=foreignMember(r.y,cik), actual=m.later;
  const needed=r.cik===cik||registered(r,"peers").includes(cik);
  const role=r.cik===cik?t("Target","חברה נבדקת"):needed?t("Original peer","חברת השוואה מקורית"):t("Input only","לנתוני הקלט בלבד");
  const columns=[t("Period","תקופה"),t("Sales","מכירות"),t("Prior sales","מכירות קודמות"),t("Parent earnings","רווח המיוחס לאם"),t("Group earnings","רווח מאוחד")];
  const values=[{cells:[b(r.y),num(m.sales),num(m.prior),num(m.ni),num(m.group)]}];
  if(needed&&!actual.error)values.push({cells:[b(Number(r.y)+1),num(actual.sales),num(actual.prior),num(actual.ni),num(actual.group)]});
  return '<div class="member"><div class="between"><h3>'+name(m.name)+'</h3>'+
    links([href(companyUrl(cik,m),b(m.form+" · "+r.y)),needed?href(companyUrl(cik,actual),b(actual.form+" · "+(Number(r.y)+1))):""])+
    '</div><small>'+role+" · "+b(cik)+" · "+t("Prior PP&E / assets","רכוש קבוע מתוך הנכסים בשנה הקודמת")+" "+pct(m.capital)+'</small>'+
    (needed&&actual.error?flag(foreignFailure(actual.error)):"")+
    table(t("Original amounts in ","סכומים מקוריים במטבע ")+r.unit,columns,values)+'</div>';
}
function internationalEntry(r){
  const original=registered(r,"peers"), proposed=registered(r,"proposed");
  const names=ids=>ids.map(k=>foreignMember(r.y,k).name);
  const group=[...new Set([r.cik,...original,...proposed])];
  const display={base:r.persistence,normalized:r.normalized,peer:r.peer,combined:r.combined,peers:names(original),proposed:names(proposed)};
  const summary=quick(t("Year","שנה"),b(r.y))+quick(t("Repeat","חזרה"),direction(r.persistence))+
    quick(t("Result","תוצאה"),direction(r.actual));
  const basis=b((r.taxonomy==="ifrs-full"?"IFRS":"US GAAP")+" · "+r.unit+" · SIC "+r.sic);
  const link=r.association==="control"?
    t("The Brookfield Renewable companies share control. Treat this comparison as dependent.",
      "החברות בקבוצת ברוקפילד ריניואבל נשלטות במשותף. ההשוואה תלויה בחברות קשורות."):
    t("Golar LNG and its partnership have an equity relationship. Distinct issuer IDs do not ensure independence.",
      "בין גולאר לבין השותפות שלה יש קשרי החזקה. מזהי מנפיק שונים אינם מבטיחים עצמאות.");
  const gaps=table(t("Gaps versus original peers","פערים ביחס לעמיתות המקוריות"),
    [t("Percentage points","נקודות אחוז"),t("Sales growth gap","פער בצמיחת המכירות"),t("Net margin gap","פער בשיעור הרווח הנקי")],
    [[t("Original","מקורי"),r.growth_gap,r.owner_gap],[t("Partial","חלקי"),r.growth_gap,r.partial_gap],
      [t("Outcome","תוצאה"),r.observed_growth_gap,r.observed_margin_gap]].map(([period,g,m])=>({cells:[period,raw(g),raw(m)]})));
  return entry("intl-"+r.y+"-"+r.cik,foreignMember(r.y,r.cik).name,summary,
    note(basis+" · "+t("Amounts in original currency","סכומים במטבע המקורי"))+
    (r.association?flag(link):"")+caseBody(display,t("Repeat prior year","חזרה על השנה הקודמת"))+
    line(t("Explicit group profit for all three","רווח מאוחד מפורש בשלוש החברות"),direction(r.strict))+
    line(t("Single-peer comparisons agreeing with the reference","השוואות לעמיתה אחת שתואמות לבסיס"),pair(r.tier,2))+
    line(t("Issue only on full agreement","תחזית רק בהסכמה מלאה"),r.agree?direction(r.agree):t("Withheld","לא ניתנה תחזית"))+
    gaps+note(t("A result uses the original two peers even if a different pair generated the forecast. The label for parent earnings refers to the reported accounting tag. Its economic basis still needs confirmation.",
      "גם אם התחזית נשענת על זוג חברות אחר, התוצאה מבוססת על שתי החברות המקוריות. ייחוס הרווח לחברה האם מבוסס על תג הדיווח ועדיין נדרש אימות של משמעותו."))+
    group.map(k=>foreignCompany(r,k)).join(""));
}
function internationalList(){
  const records=data.foreign.filter(r=>{
    if(state.foreignWave!=="all"&&r.y!==state.foreignWave)return false;
    const relevant=[r.cik,...registered(r,"peers"),...registered(r,"proposed")];
    if(!match(state.foreignQuery,r.sic,relevant,relevant.map(k=>foreignMember(r.y,k).name)))return false;
    return {
      all:true,graded:r.actual,missing:!r.actual,miss:r.actual&&r.actual!==r.persistence,
      reversal:r.actual&&r.actual!==r.persistence&&r.actual!=="neutral"&&r.persistence!=="neutral",
      linked:Boolean(r.association),changed:r.normalized!==r.persistence,peer:r.peer&&r.peer!==r.persistence
    }[state.foreignGrade];
  });
  page(records,data.foreign.length,"foreignPage",internationalEntry);
}
function international(){
  const headingText=t("Reports with usable outcomes","דוחות עם תוצאות שניתנות לבדיקה");
  const months=t("Annual records were separated by base year and locked before the following year’s result was extracted. Each forecast uses the financial year ending in December as input and is dated 30 June of the following year. Part of the year being forecast had already elapsed.",
    "הדוחות השנתיים הופרדו לפי שנת בסיס והתחזיות ננעלו לפני חילוץ תוצאת השנה העוקבת. כל תחזית משתמשת בדוח לשנה שהסתיימה בדצמבר ונקבעה ל־30 ביוני בשנה שאחריה. חלק מהשנה החזויה כבר חלף.");
  const records=internationalYears.map(y=>{
    const rows=data.foreign.filter(r=>r.y===y), graded=rows.filter(r=>r.actual);
    const changed=graded.filter(r=>r.normalized!==r.persistence).length;
    const base=graded.filter(r=>r.persistence===r.actual).length;
    const adjusted=graded.filter(r=>r.normalized===r.actual).length;
    return {cells:[b(y+" → "+(Number(y)+1)),pair(graded.length,rows.length),bar(graded.length/rows.length),num(base),num(adjusted),num(changed)]};
  });
  const verified=data.foreign.filter(r=>r.actual).length;
  html("content",intro(months)+flag(t(
    "These are mechanical checks on historical filings. The local separation of inputs and outcomes cannot guarantee that public facts were unknown everywhere. Shared ownership, repeated firms and filing tags require review. A result here earns no prospective validation credit.",
    "אלה בדיקות חישוביות של דיווחי עבר. ההפרדה המקומית בין הנתונים לתוצאות אינה מבטיחה שמידע פומבי לא היה ידוע ממקור אחר. יש לבדוק בעלות משותפת, חברות חוזרות ותגי דיווח. התוצאות אינן נכללות באימות העתידי."))+
    '<section>'+heading(headingText)+shippingNote()+
    table(headingText,[t("Base → outcome","שנת בסיס ושנת תוצאה"),t("Graded / issued","נבדקו מתוך תחזיות"),
      t("Graded share","שיעור שנבדק"),t("Repeat hits","הצלחות בחזרה"),t("Partial hits","הצלחות בהתאמה חלקית"),
      t("Changed calls on graded cases","שינויים במקרים שנבדקו")],records)+
    note(t("Across all three periods, "+verified+" of "+data.foreign.length+" calls have a mechanical result. Even this raw count falls short of 500 independent pairs. The partial test uses group profit where available. No currency conversions or annual v6 scores are used.",
      "בשלוש התקופות יש תוצאה חישובית ל־"+verified+" מתוך "+data.foreign.length+" תחזיות. גם המספר הגולמי נמוך מהיעד של 500 זוגות בלתי תלויים. בהתאמה החלקית משתמשים ברווח מאוחד כשזמין. אין כאן המרת מטבע או שימוש בציון השנתי של גרסה 6."))+'</section>'+
    '<section>'+heading(t("All issued historical forecasts","כל התחזיות ההיסטוריות שניתנו"))+
    note(t("Search includes original and proposed peers. The year selects the input fiscal period. A missing outcome remains ungraded if even one original member lacks compatible evidence.",
      "החיפוש כולל את חברות ההשוואה המקוריות והמוצעות. השנה היא שנת הבסיס של נתוני הקלט. אם אין מידע בר השוואה אפילו על אחת מהחברות המקוריות, התוצאה נשארת ללא הערכה."))+
    '<div class="filters">'+query("foreignQuery")+select("foreignWave",t("Base year","שנת בסיס"),
    [["all",t("All years","כל השנים")],...internationalYears.map(y=>[y,y])],"short")+
    select("foreignGrade",t("Check","בדיקה"),{all:t("All records","כל הרשומות"),graded:t("With outcomes","עם תוצאות"),
      missing:t("No outcome","ללא תוצאה"),miss:t("Incorrect repetition","טעות בחזרה על השנה הקודמת"),reversal:t("Severe reversal","היפוך חמור"),
      linked:t("Ownership warning","קשרי החזקה"),changed:t("Different group-profit call","שינוי בעקבות רווח מאוחד"),peer:t("Different peer call","שינוי בעקבות החלפת עמיתות")},"long")+reset()+'</div>'+ledger()+'</section>');
  bindList("foreignPage","foreignQuery",["foreignWave","foreignGrade"],internationalList);
}
