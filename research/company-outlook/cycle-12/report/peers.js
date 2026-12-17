const firms=Object.fromEntries(D.peer.issuers.map(r=>[r.cik,r]));
const approachLabels=()=>({expert:t("Expert","בחירה מקצועית"),hybrid:t("Hybrid","בחירה משולבת"),strict:t("A only","רק דירוג A"),sales:t("Sales","לפי מכירות"),automated:t("Automated","בחירה אוטומטית"),complete:t("Complete data","נתונים מלאים")});
const grades=()=>({A:t("Primary match","התאמה עיקרית"),B:t("Conditional match","התאמה מותנית"),X:t("Excluded","נפסלה"),U:t("Insufficient evidence","אין די ראיות")});
const grade=k=>tag(b(k)+" · "+grades()[k],({A:"good",B:"warn",X:"bad"})[k]);
function profile(v){
  return h3(b(v.name))+p(tr(v.profile))+
    note(b("CIK "+v.cik)+" · "+b("SIC "+v.sic)+" · "+t("Filed ","דווח ")+date(v.filed))+
    split(line(t("Sales in USD","מכירות בדולרים"),num(v.sales))+line(t("Parent profit","רווח לבעלים"),num(v.net_income))+line(t("Sales growth","צמיחת מכירות"),pc(v.growth_percent,2))+line(t("Net margin","שיעור רווח נקי"),pc(v.margin_percent,2)),
      line(t("FY2025 sales","מכירות 2025"),num(v.fy_sales))+line(t("Net PP&E / assets","רכוש קבוע נטו מתוך נכסים"),pct(v.ppe_assets))+line(t("Liabilities / assets","התחייבויות מתוך נכסים"),pct(v.liabilities_assets))+
      (v.mix_label?line(tr(v.mix_label),pc(v.mix_percent)):""))+
    links([fileLink(v.url,t("Q3 statement","דוח רבעון 3")),fileLink(v.annual_url,t("Annual statement","דוח שנתי"))]);
}
function peerCase(r){
  const original=D.peer.calls.find(v=>v.target===r.target&&v.method==="original");
  const pairs=D.peer.pairs.filter(v=>v.target===r.target);
  const title=t("Predictor groups","קבוצות לחיזוי");
  const movements=table(title,[t("Method","שיטה"),t("Input peers","חברות להשוואה"),t("Growth gap","פער צמיחה"),t("Margin gap","פער רווחיות"),t("Forecast","תחזית")],
    [original,r].map(v=>[v.method==="original"?t("Original","מקורית"):approachLabels()[r.method],v.peers.length?v.peers.map(k=>b(firms[k].code)).join(" · "):na(),pp(v.growth_gap),pp(v.margin_gap),v.call?direction(v.call):t("Withheld","נמנעה")]));
  return fold("peer"+r.target,row(b(firms[r.target].name),t("Original","מקורית"),direction(r.original),t("Test","ניסוי"),r.call?direction(r.call):tag(t("Withheld","נמנעה"),"warn")),
    note(periodName(r.horizon.slice(4)+"_"+r.horizon.slice(0,4))+" · "+t("Deadline ","מועד אחרון ")+b(r.deadline))+
    movements+(!r.call?tip(r.abstention==="missing_intensity"?t("A balance sheet input is missing in this industry.","חסר נתון מאזני בענף זה."):t("Too few qualifying companies.","אין די חברות מתאימות.")):"")+
    (r.fallback?note(t("This industry uses the sales-only fallback.","בענף זה ההשוואה מבוססת על מכירות בלבד.")):"")+
    profile(firms[r.target])+h3(t("Candidate assessments","הערכת חברות אפשריות"))+
    pairs.map(v=>{
      const w=firms[v.candidate],second=D.second.find(x=>x.candidate===v.candidate&&x.target===v.target);
      return fold("pair"+v.target+v.candidate,row(b(w.code)+" · "+b(w.name),grade(v.grade),v.original?t("Original","מקורית"):"",r.peers.includes(v.candidate)?t("Selected","נבחרה"):""),
        p(tr(v.reason))+(second?p(t("Second review","בדיקה נוספת")+" · "+grade(second.grade)+" "+esc(t(second.reason_en,second.reason_he)),"tip"):"")+profile(w));
    }).join(""));
}
function peerReview(){
  const group=D.peer.calls.filter(v=>v.method===S.approach&&v.k===+S.size);
  const results=D.peer.summary.find(v=>v.method===S.approach&&v.k===+S.size);
  return lead(t("This review compares 13 pending forecasts, 45 companies and 86 possible pairings. Changing the input peers tests sensitivity. The original peers still determine the result. No alternative here has a verified outcome.","הבדיקה כוללת 13 תחזיות ממתינות, 45 חברות ו־86 צמדים אפשריים. שינוי חברות ההשוואה לצורך חיזוי בוחן רגישות. הקבוצה המקורית עדיין קובעת את התוצאה. לאף חלופה כאן אין תוצאה מאומתת."))+
    filters(select("approach",t("Selection","בחירת חברות"),approachLabels()),select("size",t("Peers per forecast","חברות לכל תחזית"),{1:"1",2:"2",3:"3"}))+
    stats([[pair(results.issued,results.targets),t("Forecasts issued","תחזיות שניתנו")],[num(results.changed_sets),t("Groups changed","קבוצות שהשתנו")],[num(results.changed),t("Directions changed","כיוונים שהשתנו")],[pair(results.comparable,results.slots),t("A or B / selected","דירוג A או B מתוך הנבחרות")]])+
    note(t("The original pairs had 14 A or B grades in 26 slots. A higher share after excluding weak matches follows from the filter. Reviewers agreed on suitability in 14 of 18 double-checked pairs.","בבחירה המקורית היו 14 התאמות בדירוג A או B מתוך 26. עלייה בשיעור אחרי הסרת התאמות חלשות נובעת מהסינון. הבודקים הסכימו על התאמה ב־14 מתוך 18 צמדים שנבדקו פעמיים."))+
    fold("rubric",t("Selection rules and limitations","כללי בחירה ומגבלות"),
      p(t("A primary match shares an end market, revenue model and cost or volume cycle. Conditional matches have an important difference. Experts prefer A before B, then product and customer similarity. Automated selection adds asset intensity to sales distance, falling back to sales if needed. Complete data excludes an industry with missing inputs. Hybrid ranks eligible firms by grade and automated distance.","התאמה עיקרית דורשת דמיון בשוק היעד, במודל ההכנסות ובמחזור העלויות או הכמויות. בהתאמה מותנית יש הבדל מהותי. בבחירה מקצועית דירוג A קודם לדירוג B ואז נבדק הדמיון במוצר ובלקוחות. הבחירה האוטומטית מוסיפה עצימות נכסים למרחק במכירות ונשענת על מכירות בלבד לפי הצורך. בחירה בנתונים מלאים מסירה ענף שחסר בו נתון. השיטה המשולבת מדרגת חברות מתאימות לפי דירוג ומרחק אוטומטי."))+
      p(t("The filings were available by 12/12/2026. Exposure percentages can represent a product, region or customer channel and cannot be summed. Missing asset measures stay unknown. Commercial links and control may remain undisclosed.","הדוחות היו זמינים עד 12/12/2026. שיעורי החשיפה עשויים להתייחס למוצר, לאזור או לערוץ לקוחות ואין לחבר ביניהם. מדד נכסים חסר נשאר לא ידוע. קשרים עסקיים ושליטה עלולים להישאר בלתי גלויים.")))+
    h2(t("Original and proposed groups","קבוצות מקוריות ומוצעות"))+
    note(t("Aliases identify companies within this review. Gaps are in percentage points and use Q3 2026 disclosures. Open each candidate to inspect its economic rationale and financial statements.","כינויים מזהים חברות בתוך הבדיקה. הפערים בנקודות אחוז מבוססים על דוחות הרבעון השלישי של 2026. אפשר לפתוח כל מועמדת לבדיקת הנימוק הכלכלי והדוחות הכספיים."))+
    filters(search("peers",t("Target or candidate, CIK or SIC","חברה או מועמדת, קוד חברה או ענף")),select("fit",t("Comparison","השוואה"),allPlus({changed:t("Direction changed","כיוון השתנה"),sets:t("Group changed","קבוצה השתנתה"),held:t("Withheld","נמנעה")})),reset("peers"))+
    list("peers",["fit"],()=>group.filter(r=>(S.fit==="all"||({changed:r.changed,sets:r.membership_changed,held:!r.call})[S.fit])&&
      [r.target,...D.peer.pairs.filter(x=>x.target===r.target).map(x=>x.candidate)].some(k=>match("peers",firms[k].name,firms[k].code,k,r.sic))),peerCase,13)+
    h2(t("Separate historical review","בדיקה היסטורית נפרדת"))+
    p(t("Reviewers grouped 29 firms from FY2023 disclosures. Only 12 had at least two eligible analogues. Ranger had a new severe annual reversal under the reviewed groups. This exposed sample cannot validate a peer-selection rule.","הבודקים סיווגו 29 חברות לפי דוחות 2023. רק ל־12 היו לפחות שתי חברות דומות מתאימות. בחברת ריינג׳ר נוצר היפוך חמור חדש בתחזית השנתית לפי הבחירה המקצועית. המדגם שכבר נחשף אינו יכול לאמת את כלל הבחירה."))+
    fold("historical",t("Read the 29 economic explanations","לקריאת 29 הנימוקים הכלכליים"),D.experts.map(r=>fold("past"+r.cik,row(b(r.name),grade(r.grade)),p(esc(t(r.reason_en,r.reason_he)))+fileLink(r.url,date(r.afiled)))).join(""));
}
