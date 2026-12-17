const companies=Object.values(D.companies).sort((a,b)=>a.name.localeCompare(b.name));
const roleLabels=()=>({target:t("Target","חברה נבדקת"),peer:t("Peer","חברת השוואה"),alternate:t("Alternate","חלופה")});
const issues=()=>({revision:t("Revision","תיקון"),classification:t("Classification","סיווג"),policy:t("Accounting policy","מדיניות חשבונאית"),pre_ipo:t("Before listing","לפני ההנפקה"),calendar:t("Fiscal calendar","לוח דיווח"),precision:t("Precision","דיוק מספרי"),discontinued:t("Discontinued operations","פעילות שהופסקה"),mixed:t("Multiple changes","שינויים משולבים"),attribution:t("Attribution","ייחוס רווח")});
const money=(obj,fields)=>Object.entries(fields).map(([k,v])=>line(v,num(obj[k]))).join("");
function reconciliation(x){
  const attr=x.type==="attribution";
  const cols=attr?[t("Measure","נתון"),t("Group","מאוחד"),t("Parent","לבעלים")]:[t("Measure","נתון"),t("Original","מקורי"),t("Comparative","עמודת השוואה")];
  const rows=attr?[]:[[t("Sales","מכירות"),num(x.old_sales),num(x.comparative_sales)]];
  rows.push([t("Profit","רווח"),num(x.old_income),num(x.comparative_income)]);
  if(!attr)rows.push([t("Cumulative sales","מכירות מצטברות"),num(x.ytd_old_sales),num(x.ytd_comparative_sales)],[t("Cumulative profit","רווח מצטבר"),num(x.ytd_old_income),num(x.ytd_comparative_income)]);
  const title=issues()[x.basis]+" · "+t("Q","רבעון ")+x.part[1]+" · "+(attr?"2026":"2025");
  const adjustments=(k,label)=>x[k]?line(label,ids(x[k]).map(v=>b((+v>0?"+":"")+fmt(v))).join(" ")):"";
  return h3(title)+table(title,cols,rows)+
    adjustments("sales_bridge",t("Sales adjustments","התאמות מכירות"))+adjustments("income_bridge",t("Profit adjustments","התאמות רווח"))+
    (x.support_sales?money(x,{support_sales:t("Supporting sales","מכירות במקור הנוסף"),support_income:t("Supporting profit","רווח במקור הנוסף")}):"")+
    p(noteText(x))+links([fileLink(x.old_url,attr?t("Third quarter","רבעון שלישי"):t("Earlier report","דוח קודם")),attr?"":fileLink(x.current_url,t("Later report","דוח מאוחר")),fileLink(x.extra_url,t("Supporting document","מסמך תומך"))]);
}
function debtCase(x){
  return h3(t("Debt reconciliation","יישוב פערי חוב"))+
    money(x,{explicit:t("Reported total","סכום מדווח"),current:t("Current portion","חלק שוטף"),noncurrent:t("Noncurrent","חלק לזמן ארוך"),components:t("Component sum","סכום הרכיבים"),alternate:t("Alternative basis","בסיס חלופי")})+
    p(noteText(x))+links([fileLink(x.url)]);
}
function postReview(k){
  const record=D.post[k];
  if(!record)return "";
  return h3(t("Post-registration review","בדיקה לאחר הרישום")+" · "+b("13/12/2026")+" · "+firm(k))+
    tip(noteText(record))+links([fileLink(record.url,t("Check the statement","לבדיקת הדוח"))]);
}
function extraFigures(k){
  const x=D.extra[k];
  if(!x)return "";
  const title=t("Additional filing checks","בדיקות דוח נוספות")+" · "+b("13/12/2026");
  const cols=[t("Measure","נתון"),t("Original tags","תגים מקוריים"),t("After review","לאחר בדיקה")];
  const amounts=table(title,cols,[
    [t("Owner earnings","רווח לבעלים"),num(x.parent),num(x.alternate_owner)],
    [t("Consolidated profit","רווח מאוחד"),num(x.consolidated),num(x.alternate_group)],
    [t("Owner margin","שיעור רווח לבעלים"),pc(x.margin,2),pc(x.alternate_margin,2)],
    [t("Minority interests","זכויות מיעוט"),num(x.minority),num(x.face_minority)]
  ]);
  const debt=x.debt_status==="conflict"?money(x,{debt_tag:t("Debt tag","חוב לפי התג"),current:t("Current portion","חלק שוטף"),noncurrent:t("Noncurrent portion","חלק לטווח ארוך"),debt_alternative:t("Reconciled amount","סכום לאחר התאמה")}):money(x,{debt:t("Long-term debt","חוב לזמן ארוך")});
  return h3(title)+
    note(t("Additional evidence only. The registered figures and warnings below are unchanged.","ראיות נוספות בלבד. הסכומים וההתרעות שנרשמו במקור מופיעים בהמשך ללא שינוי."))+
    amounts+
    split(h3(x.flow_period==="nine"?t("Nine-month flows","תזרים לתשעה חודשים"):t("Annual flows","תזרים שנתי"))+
      money(x,{ocf:t("Operating cash flow","תזרים מפעילות שוטפת"),capex:t("Equipment spending","השקעה ברכוש קבוע"),fcf:t("Free cash flow proxy","אומדן תזרים חופשי")})+
      line(t("Interest coverage","כיסוי ריבית"),num(x.interest_cover,2)),
      h3(t("Liquidity and debt","נזילות וחוב"))+line(t("Current ratio","יחס שוטף"),num(x.current_ratio,2))+debt);
}
function impactTable(){
  const period={q3:t("Q3 2026","רבעון 3 של 2026"),nine:t("Nine months 2026","תשעה חודשים 2026"),annual:t("FY2025","שנת 2025")};
  return p(t("Three changes in owner earnings moved four relative margin gaps. All four directions remained the same. Gaps are in percentage points. Each row represents an input period, with no measured predictive outcome.","שלושה שינויים ברווח המיוחס לבעלים שינו ארבעה פערים בשיעור הרווח היחסי. בכל ארבעת המקרים הכיוון נשאר ללא שינוי. הפערים בנקודות אחוז. כל שורה מתייחסת לתקופת קלט וטרם נמדדה תוצאת חיזוי."))+
    table(t("Sensitivity to owner earnings","רגישות לרווח לבעלים"),[t("Target","חברה נבדקת"),t("Affected member","חברה מושפעת"),t("Period","תקופה"),t("Original gap","פער מקורי"),t("Adjusted gap","פער מותאם"),t("Both calls","שתי התחזיות")],
      D.impacts.map(v=>[firm(v.target),firm(v.impacted),period[v.period],pp(v.margin_gap),pp(v.adjusted_gap),direction(v.call)]));
}
function companyRecord(r){
  const annual=r.basis==="annual",base=annual?t("Annual","שנתי"):t("Quarter","רבעוני");
  const group=D.groups[r.group],debt=D.debt.find(x=>x.cik===r.cik),cases=D.reconcile.filter(x=>x.cik===r.cik);
  const selected=(r.role?roleLabels()[r.role]:t("Lighter screen","סינון מצומצם"));
  const statements=money(r,{sales:t("Sales","מכירות"),prior_sales:t("Prior sales","מכירות קודמות"),parent:t("Parent profit","רווח לבעלים"),consolidated:t("Consolidated profit","רווח מאוחד")})+
    line(t("Sales growth","צמיחת מכירות"),pc(r.growth,2))+line(t("Parent margin","שיעור רווח לבעלים"),pc(r.margin,2))+line(t("Consolidated margin","שיעור רווח מאוחד"),pc(r.group_margin,2));
  const cash=money(r,{ocf:t("Operating cash flow","תזרים מפעילות שוטפת"),capex:t("Capital expenditure","השקעה ברכוש קבוע"),fcf:t("Free cash flow","תזרים חופשי")});
  const extensive=r.deep?split(h3(t("Earnings allocation","ייחוס הרווח"))+money(r,{common:t("Common shares","מניות רגילות"),minority:t("Minority interests","זכויות מיעוט"),preferred:t("Preferred shares","מניות בכורה"),unexplained:t("Unexplained difference","הפרש לא מוסבר"),additivity:t("Half-year + Q3 less nine months · sales","מכירות מחצית ורבעון 3 פחות תשעה חודשים")}),
    h3(t("Funding and liquidity","מימון ונזילות"))+note(t("Debt and maturity tags can differ from the scope and payment calendar in the notes.","תגי החוב והחלויות עשויים להיות שונים מההגדרות ומלוח התשלומים בביאורים."))+line(t("Current ratio","יחס שוטף"),num(r.current_ratio,2))+line(t("Interest coverage · nine months","כיסוי ריבית לתשעה חודשים"),num(r.cover9,2))+
    money(r,{debt:t("Long-term debt","חוב לזמן ארוך"),maturity_tag:t("Maturities · filing tag","חלויות לפי תג הדוח"),liquid:t("Cash","מזומנים")})):"";
  const triple=group?h3(t("Original group","קבוצת ההשוואה המקורית"))+
    p(firm(group.cik)+" · "+groupNames(group.peers_cik))+
    line(t("Q3 · parent earnings","רבעון 3 · רווח לבעלים"),direction(group.third))+
    line(t("Q3 · explicit group profit for all","רבעון 3 · רווח מאוחד מפורש לכולם"),direction(group.strict_group))+
    note(t("An alternate is outside this comparison. Missing consolidated income blocks the strict variant.","חלופה אינה נכללת בהשוואה זו. רווח מאוחד חסר מונע בדיקה מחמירה.")):"";
  return fold("firm"+r.cik,row(b(r.name),b(r.currency),b(r.end),status(r.status)),
    note(b("CIK "+r.cik)+" · "+b("SIC "+(r.sic||"—"))+" · "+base+" · "+selected+" · "+b(r.currency))+
    postReview(r.cik)+
    extraFigures(r.cik)+
    (D.extra[r.cik]?h3(t("Frozen record before the additional check","הרשומה שנשמרה לפני הבדיקה הנוספת")):"")+
    links([fileLink(r.url)])+
    (noteText(r)?p(noteText(r),"tip"):"")+
    split(h3(t("Reported and alternative figures","נתונים מדווחים וחלופיים"))+statements,h3(t("Evidence by dimension","בדיקה לפי תחום"))+tests(r))+
    h3(annual?t("Annual cash flows","תזרים שנתי"):t("Nine-month cash flows","תזרים לתשעה חודשים"))+cash+extensive+triple+
    cases.map(reconciliation).join("")+(debt?debtCase(debt):"")+
    links([`<a href="#pending" data-cik="${r.cik}">${t("Find this company in pending forecasts","לחיפוש החברה בתחזיות הממתינות")}</a>`]));
}
function audit(){
  const sample=companies.filter(r=>S.population==="all"||(S.population==="deep"?r.deep:!r.deep));
  const count=(k,v)=>sample.filter(r=>r[k]===v).length;
  const dims=dimensions(),levels=testLabels();
  const cases=new Set(D.reconcile.map(r=>r.cik)),debts=new Set(D.debt.map(r=>r.cik));
  return lead(t("One reference filing per company. The 443 detailed checks cover 138 original groups and their alternates. The other 341 records have narrower screens. A checked field describes the test performed. It gives no probability of a correct forecast.","דוח ייחוס אחד לכל חברה. 443 הבדיקות המפורטות מכסות 138 קבוצות מקוריות ואת החלופות שלהן. ב־341 הרשומות האחרות בוצע סינון מצומצם יותר. סימון שדה כנבדק מתאר את הבדיקה בלבד ואינו אומדן לסיכויי ההצלחה."))+
    pills("population",t("Review scope","היקף הבדיקה"),{all:t("All 784","כל 784 החברות"),deep:t("Detailed · 443","מפורטת · 443"),light:t("Lighter · 341","מצומצמת · 341")})+
    stats(Object.entries(statuses()).slice(0,4).map(([k,v])=>[num(count("status",k)),v]))+
    table(t("Financial data quality","איכות הנתונים הכספיים"),[t("Dimension","תחום"),...Object.values(levels),t("Checked share","שיעור שנבדק")],
      Object.entries(dims).map(([k,v])=>[v,...Object.keys(levels).map(q=>num(count(k,q))),bar(count(k,"checked")/sample.length)]))+
    note(t("Each row covers the selected population. The chart runs from 0 to 100%. Peer fit belongs to a comparison, so the company screen leaves it unavailable. See the peer review for individual judgments.","כל שורה מתייחסת לאוכלוסייה שנבחרה. הסולם הוא 0%–100%. התאמה כלכלית נבחנת בין חברות ולכן אינה מחושבת ברמת החברה. ההערכות מופיעות בבדיקת חברות ההשוואה."))+
    fold("supplement",t("After registration · 19 additional case notes","לאחר הרישום · 19 הערות בדיקה נוספות"),
      p(t("The supplemental review covered 192 of the 341 lighter screens. Six notes examine earnings, ten address debt scope or costs and three examine cash flow. These observations preserve every original amount, warning and forecast.","הבדיקה הנוספת הקיפה 192 מתוך 341 החברות שעברו סינון מצומצם. שש הערות עוסקות ברווח, עשר בהגדרת החוב או עלויותיו ושלוש בתזרים. הסכומים, ההתרעות והתחזיות המקוריים נשמרו ללא שינוי."))+
      impactTable()+Object.values(D.post).map(r=>fold("later"+r.cik,row(firm(r.cik),b(D.companies[r.cik].currency),b(r.cik)),p(noteText(r))+links([fileLink(r.url)]))).join(""))+
    h2(t("Company records and reconciliations","רשומות חברות ויישוב פערים"))+
    p(t("The detailed review examined 32 quarterly comparisons for 19 firms, one additional profit allocation and 23 debt conflicts. Filter for either type below. Changes are diagnostic. Original forecasts are frozen.","הבדיקה המפורטת בחנה 32 השוואות רבעוניות ב־19 חברות, מקרה נוסף של ייחוס רווח ו־23 פערי חוב. אפשר לסנן לפי סוג הבדיקה. ההתאמות הן לצורכי מחקר והתחזיות המקוריות נשמרו."))+
    note(t("Amounts are whole currency units. Growth is the sales change divided by prior sales. Margin is profit divided by sales. Free cash flow subtracts reported capital spending from operating cash flow. A dash means unavailable. Filters below affect only the records.","הסכומים ביחידות מטבע שלמות. הצמיחה היא השינוי במכירות חלקי מכירות קודמות. שיעור הרווח הוא הרווח חלקי המכירות. תזרים חופשי הוא התזרים מפעילות שוטפת בניכוי ההשקעה המדווחת ברכוש קבוע. קו מסמן נתון חסר. הסינון להלן חל על הרשומות בלבד."))+
    filters(search("companies"),select("status",t("Company screen","סינון חברה"),allPlus(Object.fromEntries(Object.entries(statuses()).slice(0,4)))),
      select("kind",t("Review type","סוג בדיקה"),allPlus({cases:t("Statements","דוחות"),debt:t("Debt","חוב"),later:t("Post-registration notes","הערות לאחר הרישום"),extra:t("Additional checks","בדיקות נוספות"),...roleLabels()})),
      select("aspect",t("Dimension","תחום"),allPlus(dims)),select("level",t("Check","מצב הבדיקה"),allPlus(levels)),reset("companies"))+
    list("companies",["status","kind","aspect","level"],()=>sample.filter(r=>
      match("companies",r.name,r.sic,r.cik)&&(S.status==="all"||r.status===S.status)&&
      (S.kind==="all"||S.kind===r.role||(S.kind==="extra"&&D.extra[r.cik])||(S.kind==="later"&&D.post[r.cik])||(S.kind==="cases"&&cases.has(r.cik))||(S.kind==="debt"&&debts.has(r.cik)))&&
      (S.level==="all"||(S.aspect==="all"?Object.keys(dims).some(k=>r[k]===S.level):r[S.aspect]===S.level))),companyRecord);
}
