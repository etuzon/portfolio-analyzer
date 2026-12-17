const offices=()=>({new:t("US quarterly forms","דוחות רבעוניים בארה״ב"),foreign:t("Foreign annual forms","דוחות שנתיים זרים")});
const roles=()=>({target:t("Target","חברת יעד"),peer:t("Peer","חברת השוואה")});
const peerLabels=()=>({A:t("Close","קרובה"),B:t("Conditional","מותנית"),X:t("Rejected","נדחתה"),U:t("Insufficient","חסר מידע")});
const grade=k=>tag(b(k)+" · "+peerLabels()[k],({A:"good",B:"warn",X:"bad"})[k]);
const peerIndex=new Set(D.issuers.map(x=>x.cik));
const peerLink=(k,label=t("Peer checks","בדיקות השוואה"))=>peerIndex.has(k)?lookup("peers","issuers",k,label):"";
const reviewsFor=k=>D.pairs.filter(v=>v.target===k||v.peer===k);
const otherReview=r=>D.second.find(x=>x.target===r.target&&x.peer===r.peer);
function pairRecord(r){
  const x=otherReview(r);
  const firmCard=k=>{
    const key=r[k],title=roles()[k];
    return h3(title+" · "+b(r[k+"_name"]))+p(ref(key))+
      line(t("2025 sales","הכנסות בשנת 2025"),b(r.currency+" "+fmt(r[k+"_sales"])))+
      links([fileLink(r[k+"_url"],date(r[k+"_filed"])),r[k+"_url"]===r[k+"_annual_url"]?"":fileLink(r[k+"_annual_url"],t("Annual filing","דוח שנתי")),peerLink(key),inRegister(key)]);
  };
  const drivers={revenue:t("Demand","ביקוש"),margin:t("Margins","רווחיות"),cash:t("Cash conversion","המרה למזומנים"),
    financing:t("Financing","מימון"),control:t("Control and ownership","שליטה ובעלות")};
  return fold("pair"+r.target+r.peer,row(b(r.target_name)+" · "+b(r.peer_name),industry(r.sic),grade(r.grade)),
    lead(tr(r,"reason_"))+
    note(offices()[r.cohort]+" · "+t("2025 revenue ratio","יחס ההכנסות בשנת 2025")+" "+b(fmt(r.sales_multiple,3)+"×"))+
    split(firmCard("target"),firmCard("peer"))+
    Object.entries(drivers).map(([key,heading])=>p("<strong>"+heading+"</strong> · "+tr(r,key+"_"))).join("")+
    (x?h3(t("Second review","בדיקה נוספת")+" · "+grade(x.grade))+p(noteText(x)):""));
}
const flagNames=()=>({
  absent:t("Tag absent","תג חסר"),missing_context:t("Context missing","חסר הקשר חשבונאי"),
  wrong_scope_date_or_unit:t("Scope, date or unit mismatch","היקף, תאריך או יחידה לא תואמים"),
  filed_nil:t("Explicitly empty","ריק במפורש"),unreadable:t("Unreadable","לא קריא"),conflict:t("Conflicting","סתירה")
});
function issuerRecord(r){
  const label=offices()[r.cohort];
  const amounts={
    cfo:t("Operating cash flow","תזרים מפעילות שוטפת"),capex:t("PP&E tag","תג רכוש קבוע"),
    financing:t("Net financing cash flow","תזרים נטו מפעילות מימון"),
    current_ltd:t("Current portion of long-term debt","חלויות שוטפות של חוב לזמן ארוך"),
    noncurrent_ltd:t("Noncurrent portion of long-term debt","יתרת חוב לזמן ארוך שאינה שוטפת")
  };
  const detail=reviewsFor(r.cik).length?lookup("peers","pairs",r.cik,t("Read pair reviews","לבדיקת הזוגות")):"";
  return fold("issuer"+r.cik,row(b(r.name),industry(r.sic),roles()[r.role],b(r.form)),
    note(ref(r.cik)+" · "+label+" · "+date(r.start)+" – "+date(r.end)+" · "+b(r.currency))+
    split(h3(t("Tagged amounts","סכומים מתויגים"))+
      Object.entries(amounts).map(([k,title])=>line(title,r[k+"_status"]==="reported"?num(r[k]):flagNames()[r[k+"_status"]])).join(""),
      h3(t("Text checks","בדיקות טקסט"))+
      line(t("Related-party mentions","אזכורי צדדים קשורים"),num(r.related_mentions))+
      line(t("Control mentions","אזכורי שליטה"),num(r.control_mentions))+
      line(t("Other names matched","שמות נוספים שנמצאו"),r.other_names?r.other_names.split("|").map(firm).join(" · "):t("None found","לא נמצאו"))+
      (r.names_unchecked?line(t("Names not checked","שמות שלא נבדקו"),r.names_unchecked.split("|").map(firm).join(" · ")):"")+
      line(t("Group target","חברת היעד"),firm(r.target)))+
    links([fileLink(r.url,t("Filed","הוגש")+" "+date(r.filed)),detail,financeLink(r.cik),q13(r.cik),inRegister(r.cik)]));
}
function peers(){
  const groups=unique(D.pairs.map(x=>x.target)).map(reviewsFor);
  const conditional=groups.filter(g=>g.every(x=>["A","B"].includes(x.grade))).length;
  const close=groups.filter(g=>g.every(x=>x.grade==="A")).length;
  const agreed=D.pairs.filter(r=>otherReview(r)?.grade===r.grade).length;
  const branch=select("branch",t("Reporting group","קבוצת דיווח"),allPlus(offices()));
  const selector=pills("peerSet",t("Evidence","ראיות"),{pairs:t("24 pair reviews","24 בדיקות זוגות"),issuers:t("192 filing screens","192 בדיקות דוחות")});
  return lead(t("In 12 selected groups, compare how the two original peers earn revenue, generate cash and obtain financing. Business similarity cannot prove common ownership or independence. All original peer assignments remain fixed.","ב־12 קבוצות נבחרות נבדקו מקורות ההכנסה, התזרים והמימון של שתי חברות ההשוואה המקוריות. דמיון עסקי אינו מוכיח בעלות משותפת או עצמאות. הרכב הקבוצות המקוריות נשאר קבוע."))+
    stats([[pair(close,groups.length),t("Two close peers","שתי חברות קרובות")],
      [pair(conditional,groups.length),t("Two close or conditional peers","שתיים קרובות או מותנות")],
      [pair(agreed,D.second.length),t("Reviewers gave identical grades","הסכמה מלאה בין הבודקים")],
      [num(64),t("Groups screened","קבוצות שנסקרו")]])+
    note(t("The sample deliberately covers different businesses. These proportions describe the selected groups only. The sales multiple divides the larger 2025 revenue by the smaller, in the same reporting currency.","במדגם נבחרו במכוון עסקים שונים. היחסים מתארים את הקבוצות הנבחרות בלבד. יחס ההכנסות הוא ההכנסה הגדולה בשנת 2025 חלקי הקטנה, באותו מטבע דיווח."))+
    h2(t("Review the original companies","בדיקת החברות המקוריות"))+selector+(S.peerSet==="pairs"?
      p(Object.keys(peerLabels()).map(k=>grade(k)+" "+num(D.pairs.filter(x=>x.grade===k).length)).join(" · "))+
      filters(branch,select("fit",t("First review","בדיקה ראשונה"),allPlus(peerLabels())),search("pairs"),reset("pairs"))+
      list("pairs",()=>D.pairs.filter(x=>filter("branch",x.cohort)&&filter("fit",x.grade)&&match("pairs",x.target,x.peer,x.target_name,x.peer_name,x.sic)),pairRecord,8):
      note(t("Figures are raw reported currency units. Cash flows span nine months through 30/09/2026 or the year to 31/12/2025. Debt figures apply at period end. The PP&E tag can include or omit software and cannot establish total investment. Term counts only identify leads for review.","הסכומים מוצגים ביחידות המטבע המקוריות. התזרים מתייחס לתשעה חודשים עד 30/09/2026 או לשנה עד 31/12/2025. החוב מתייחס לסוף התקופה. תג רכוש קבוע עשוי לכלול או להשמיט תוכנה ואינו קובע מהו סך ההשקעה. ספירת המונחים מסייעת רק באיתור מקרים לבדיקה."))+
      filters(branch,select("role",t("Role","תפקיד"),allPlus(roles())),search("issuers"),reset("issuers"))+
      list("issuers",()=>D.issuers.filter(x=>filter("branch",x.cohort)&&filter("role",x.role)&&match("issuers",x.cik,x.name,x.sic)),issuerRecord));
}
