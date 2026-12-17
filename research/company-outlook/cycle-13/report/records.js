const reasons=()=>({
  missing_filing:t("No eligible first filing","אין דוח מקורי שעומד בתנאים"),
  period:t("Timing issue","בעיה במועד הדיווח"),
  history:t("Incomplete filing history","היסטוריית הדיווח חלקית"),
  basis:t("Inconsistent measurement","בסיס מדידה לא אחיד"),
  sales:t("Sales unavailable or incompatible","הכנסות חסרות או לא תואמות"),
  scope:t("Reporting scopes differ","היקפי הדיווח שונים"),
  recast:t("Comparative value changed","נתון ההשוואה השתנה"),
  earnings:t("Owner income unsupported","אין ביסוס לרווח המיוחס לבעלים"),
  operating:t("Operating profit unsupported","אין ביסוס לרווח התפעולי"),
  cash:t("Operating cash flow unsupported","אין ביסוס לתזרים מפעילות שוטפת"),
  interest:t("Gross interest unsupported","אין ביסוס להוצאות ריבית ברוטו"),
  liquidity:t("Current ratio unavailable","היחס השוטף אינו זמין"),
  incomplete:t("Incomplete set of three","חסר לפחות אחד משלושת המדדים")
});
const changes=v=>binary()?num(v):signed(v,4);
const annual=()=>S.horizon==="fy";
const labels=()=>({
  sales:t("Revenue","הכנסות"),ytd:t("Cumulative revenue","הכנסות מצטברות"),
  net:t("Owner profit","רווח לבעלים"),operating:t("Operating profit","רווח תפעולי"),
  interest:t("Gross interest","הוצאות ריבית ברוטו"),cash:t("Operating cash flow","תזרים מפעילות שוטפת"),
  assets:t("Current assets","נכסים שוטפים"),liabs:t("Current liabilities","התחייבויות שוטפות")
});
const fieldsByIndicator={
  acceleration:["sales"],operating:["sales","operating"],net:["sales","net"],
  interest:["ytd","interest"],cash:["ytd","cash"],liquidity:["assets","liabs"],
  deterioration:["sales","operating","ytd","cash"]
};
const actualLabels=()=>({FY:t("FY","שנה"),Q1:t("Q1","רבעון 1"),Q3:t("Q3","רבעון 3")});
const periodTitle=(period,year)=>actualLabels()[period]+" · "+year;
const amount=v=>v==="conflict"?tag(t("Conflict","סתירה"),"warn"):num(v);
function originalAmounts(r,period,year,future){
  const key=[future?"pending":"exposed",r.cik,period].join("-")+"-";
  const current=D.amounts[key+year],old=D.amounts[key+(year-1)];
  const name=periodTitle(period,year);
  const last=periodTitle(period,year-1);
  const values=fieldsByIndicator[S.indicator].filter(k=>period==="Q3"||!binary()||k!=="ytd");
  const receipts=[current,old].filter(x=>x?.url).map(x=>fileLink(x.url,b(x.form)+" · "+date(x.filed)));
  return h3(name)+table(name,[t("USD","דולר ארה״ב"),name,t("Comparative","עמודת ההשוואה"),last,t("Earlier comparative","השוואה קודמת")],
    values.map(k=>[labels()[k],amount(current?.[k]),amount(current?.["prev_"+k]),amount(old?.[k]),amount(old?.["prev_"+k])]))+links(receipts);
}
function caseEvidence(r,future){
  const period=annual()?"FY":"Q1",y=+r.year,last=annual()?y-1:y;
  const title=t("Change in ","שינוי ביחידות של ")+units();
  const values=[
    [t("Latest","אחרון"),periodTitle("Q3",y),r.call,r.change,r.reason],
    [t("Seasonal","עונתי"),periodTitle(period,last),r.season,r.season_change,r.season_reason]
  ];
  if(!future)values.push([t("Observed","בפועל"),periodTitle(period,y+1),r.actual,r.actual_change,r.actual_reason]);
  return table(title,[t("Measure","נתון"),t("Period","תקופה"),title,t("Class","סיווג")],
    values.map(([k,y,v,n,why])=>[k,y,changes(n),v?outcome(v):reasons()[why]||na()]))+
    split(Object.entries(controls()).map(([k,label])=>line(label,outcome(r[k]))).join(""),
      h3(t("Original peers for the Q3 proxy","חברות ההשוואה המקוריות ברבעון 3"))+
      r.peers.split(" ").map(k=>{
        const item=D.peerNames[y+"-"+k]||D.members[k];
        return p((item?fileLink(item.url||item.q3_url,b(item.name)):firm(k))+" · "+ref(k));
      }).join(""))+
    links([inRegister(r.cik),financeLink(r.cik),peerLink(r.cik)])+
    fold("amount-"+r.year+r.cik+S.horizon+S.indicator,t("Inspect original amounts and filings","עיון בסכומים ובדוחות המקוריים"),
      note(t("USD as tagged. For each filing the comparative column describes the prior year. Compare it with the next column, the prior original. A dash indicates missing evidence. Figures alone may fail eligibility checks.","דולר ארה״ב לפי התיוג. עמודת ההשוואה בכל דוח מתארת את השנה הקודמת. השוו אותה לעמודה הבאה, המתארת את הנתון המקורי מאותה שנה. קו מציין נתון חסר. גם כשקיים סכום ייתכן שלא עומד בתנאי ההכללה."))+
      originalAmounts(r,"Q3",y,future)+originalAmounts(r,period,last,future)+
      (future?"":originalAmounts(r,period,y+1,false)));
}
function caseRecord(r){
  const name=verdicts()[resultKind(r)];
  return fold("known-"+r.year+r.cik+S.indicator+S.horizon,row(b(r.name),b(r.year),outcome(r.call),name),
    note(ref(r.cik)+" · "+industry(r.sic)+" · "+t("Cutoff","מועד חיתוך")+" "+b("12/12/"+r.year))+
    line(t("Outcome filing window","חלון הדיווח לתוצאה"),date(r.open)+" – "+date(r.deadline))+
    caseEvidence(r,false));
}
const selectedResult=r=>S.result==="graded"?isGraded(r):S.result==="severe"?isGraded(r)&&isSevere(r.call,r.actual):filter("result",resultKind(r));
function observations(){
  const rows=histories(),r=metric();
  const available=unique(rows.map(x=>x.year)).sort();
  const scope=t("Search within these observations","חיפוש בתצפיות האלה");
  return lead(t("Every target remains in the file, even without a usable prediction or result. The label on each card compares the latest change with the selected control.","כל חברות היעד נשמרו, גם כשאין תחזית או תוצאה מתאימה. התווית בכל שורה משווה את השינוי האחרון לכלל שנבחר."))+
    filters(switchH(),selectIndicator(),selectControl())+signalHelp()+note(baseExplanation())+
    stats([[num(r.attempted),t("Opportunities","הזדמנויות")],[num(r.paired),t("Both issued","שתיהן ניתנו")],[num(r.graded),t("Both graded","שתיהן דורגו")],[num(r.attempted-r.graded),t("Ungraded","לא דורגו")]])+
    historicalNote()+h2(scope)+
    filters(select("year",t("Origin","שנת התחזית"),allPlus(options(available,k=>k))),
      select("result",t("Result","תוצאה"),allPlus(outcomeFilters())),
      select("signal",t("Latest change","שינוי אחרון"),allPlus({...classes(),none:t("Unavailable","לא זמין")})),
      search("cases"),reset("cases"))+
    list("cases",()=>rows.filter(x=>filter("year",x.year)&&selectedResult(x)&&filter("signal",x.call||"none")&&match("cases",x.name,x.cik,x.sic)),caseRecord,8)+
    links([go("results",t("Back to this comparison","בחזרה להשוואה זו"))]);
}
const forwardStatus=r=>!r.call?"withheld":!r.season?"solo":r.call===r.season?"agree":"differ";
const forwardStates=()=>({agree:t("Same call","תחזית זהה"),differ:t("Different call","תחזיות שונות"),
  solo:t("No seasonal call","ללא תחזית עונתית"),withheld:t("No latest change","חסר שינוי אחרון")});
function futureRecord(r){
  return fold("forecast-"+r.cik+S.indicator+S.horizon,row(b(r.name),outcome(r.call),forwardStates()[forwardStatus(r)]),
    note(ref(r.cik)+" · "+industry(r.sic)+" · "+cohortNames()[r.cohort])+
    line(t("Filing window","חלון הדיווח"),date(r.open)+" – "+date(r.deadline))+
    line(t("Corresponding earlier panel","הקבוצה המקורית המתאימה"),`<a data-list="open" data-cik="${r.cik}" data-panel="${D.overlap[r.cik][r.horizon]}" href="#pending">${panelLabel(D.overlap[r.cik][r.horizon])}</a>`)+
    (S.indicator==="interest"?line(t("Review of current charge","בדיקת ההוצאה הנוכחית"),decisions()[D.interest[r.cik].reviewed]||t("No manual judgment","לא נבדק ידנית")):"")+
    caseEvidence(r,true));
}
function forecasts(){
  const all=futureRows.filter(r=>r.horizon===S.horizon&&r.indicator===S.indicator);
  const rows=all.filter(r=>filter("cohort",r.cohort)), y=all[0];
  const eligible=rows.filter(r=>r.call&&r.season);
  const windowLabel=t("First eligible filing","דוח ראשון העומד בתנאים");
  return lead(t("This supplement reuses 181 targets in the Cycle 12 register. Their Q1 and full-year outcomes already belong to earlier research. It adds no independent tests. All results are pending.","מחקר ההמשך משתמש ב־181 חברות יעד ממרשם מחזור 12. תוצאות הרבעון הראשון והשנה המלאה שלהן כבר נכללות במחקר הקודם. אין כאן תצפיות עצמאיות נוספות. כל התוצאות בהמתנה."))+
    note(t("The 2,534 indicator and horizon combinations include ","מתוך 2,534 צירופי מדד ואופק נרשמו ")+num(futureRows.filter(x=>x.call).length)+t(" recorded directions and "," תחזיות, וב־")+num(futureRows.filter(x=>!x.call).length)+t(" withheld. Keep repeated observations separate."," מקרים נמנעו מחיזוי. כל תצפית חוזרת נשמרת בנפרד."))+
    filters(switchH(),selectIndicator(),select("cohort",t("Original group","קבוצה מקורית"),allPlus(options(unique(all.map(r=>r.cohort)),k=>cohortNames()[k]))))+
    signalHelp()+stats([[num(rows.length),t("Targets","חברות יעד")],
      [num(rows.filter(r=>r.call).length),t("Latest available","שינוי אחרון זמין")],
      [num(eligible.length),t("Both available","שתיהן זמינות")],
      [num(eligible.filter(r=>r.call!==r.season).length),t("Disagreements","אי הסכמות")]])+
    panel(split(line(t("Input cutoff","מועד חיתוך"),b("12/12/2026"))+
        line(t("Registered","מועד רישום"),b("13/12/2026")),
      line(t("Target period","תקופת היעד"),b("01/01/2027 – "+(annual()?"31/12/2027":"31/03/2027")))+
        line(windowLabel,date(y.open)+" – "+date(y.deadline))))+
    note(t("Compare the latest change with the most recent matching season. The original 21 foreign annual targets lack a comparable Q3. Groups with large sales differences remain separate in the group filter.","משווים את השינוי האחרון לתקופה המקבילה האחרונה. ל־21 חברות היעד הזרות אין רבעון שלישי בר השוואה. אפשר לבודד במסנן את הקבוצות עם פערי מכירות גדולים."))+
    fold("eligibility",t("What makes a result eligible?","מהם התנאים להכללת תוצאה?"),
      p(t("Use the first original 10-Q or 10-K for the exact period. Verify the issuer, dates, ownership, accounting scope, comparative figures, US GAAP and USD. Require independent review before grading. Preserve the original calls. No substitutions, amendments or automatic follow-up.","יש להשתמש בדוח 10-Q או 10-K המקורי הראשון לתקופה המדויקת. מאמתים את החברה, התאריכים, הבעלות, ההיקף החשבונאי, נתוני ההשוואה, התקינה האמריקאית והמטבע הדולרי. נדרשת בדיקה בלתי תלויה לפני דירוג. התחזיות המקוריות נשמרות ללא החלפות, תיקונים או מעקב אוטומטי."))+
      p(t("Late, missing or unresolved evidence stays ungraded. A disagreement is an opportunity for one rule to win. Both could still be wrong.","ראיות חסרות, מאוחרות או שנויות במחלוקת נשארות ללא דירוג. אי הסכמה מאפשרת לאחד הכללים להצליח יותר, אך ייתכן ששניהם שגויים.")))+
    (S.indicator==="interest"?interestReview():"")+
    h2(t("Find a target","איתור חברת יעד"))+
    filters(select("status",t("Versus same season","מול תקופה מקבילה"),allPlus(forwardStates())),search("future"),reset("future"))+
    list("future",()=>rows.filter(x=>filter("status",forwardStatus(x))&&match("future",x.name,x.cik,x.sic)),futureRecord,8);
}

function interestReview(){
  const summary=t("How financing costs change a forecast","איך הוצאות מימון משפיעות על תחזית");
  const show=x=>x.frozen===x.alternative?t("Unchanged","ללא שינוי"):t("Different class","הסיווג משתנה");
  return h2(summary)+
    note(t("The same 91 issuers have a latest interest direction at both horizons. Reviewers checked 34 expense figures. They supported 20, found nine basis mismatches and left five unresolved. No judgment was made on the other 57. These counts cover all groups.","לאותן 91 חברות יש כיוון אחרון לנטל הריבית בשני האופקים. הבודקים בחנו 34 סכומי הוצאות, אימתו 20, מצאו תשע אי התאמות בבסיס החישוב והותירו חמש ללא הכרעה. לגבי 57 החברות הנוספות לא ניתנה חוות דעת. הספירה מתייחסת לכל הקבוצות."))+
    tip(t("Removing capitalized interest in both years moves Tri-State from a lighter burden to stable. Its recorded forecast stays unchanged.","הפחתת הריבית שהוונה בשתי השנים מעבירה את טריי־סטייט מהקלה בנטל ליציבות. התחזית הרשומה נשמרת ללא שינוי."))+
    fold("interest13",t("Check the three alternative calculations","בדיקת שלושה חישובים חלופיים"),
      note(t("January through September in each year, in USD. Add back interest income at Riley. Remove capitalized interest at Caesars and Tri-State. A positive change indicates relief in percentage points.","ינואר עד ספטמבר בכל שנה, בדולר ארה״ב. בריילי מוסיפים בחזרה את הכנסות הריבית. בסיזרס ובטריי־סטייט מפחיתים ריבית שהוונה. שינוי חיובי מציין הקלה בנטל בנקודות אחוז."))+
      D.adjustments.map(x=>h3(b(x.name)+" · "+tag(show(x)))+
        table(x.name,[t("Nine months","תשעה חודשים"),"2025","2026"],["revenue","charge","adjustment","other"].map((k,i)=>[
          [t("Revenue","הכנסות"),t("Original charge","סכום מקורי"),t("Adjustment","התאמה"),t("Adjusted charge","הוצאה מותאמת")][i],
          num(x[k+"_2025"]),num(x[k+"_2026"])]))+
        line(t("Recorded · points","רשום · נקודות אחוז"),signed(x.original_change_pp,5)+" "+outcome(x.frozen))+
        line(t("Alternative · points","חלופי · נקודות אחוז"),signed(x.adjusted_change_pp,5)+" "+outcome(x.alternative))+
        links([fileLink(x.url),financeLink(x.cik)])).join(""));
}
