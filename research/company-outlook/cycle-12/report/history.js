const methods={
  v6:["Annual v6","גרסה שנתית 6"],third:["Q3 alone","רבעון 3 לבדו"],nine:["Nine months","תשעה חודשים"],persistence:["Repeat prior year","חזרה על השנה הקודמת"],neutral:["Always neutral","תמיד ניטרלי"],
  previous:["Q2 alone","רבעון 2 לבדו"],two_avg:["Q2 and Q3 mean","ממוצע רבעונים 2 ו־3"],smooth_growth:["Average growth","צמיחה ממוצעת"],smooth_margin:["Average margin","שיעור רווח ממוצע"],sequential:["Sequential sales","מכירות מול הרבעון הקודם"],operating_only:["Operating margin","שיעור רווח תפעולי"],gross:["Gross margin check","בדיקת רווחיות גולמית"],orders:["Remaining obligations","יתרת התחייבויות ביצוע"],
  growth:["v6 + Q3 growth","גרסה 6 וצמיחה ברבעון 3"],margin:["v6 + Q3 margin","גרסה 6 ורווחיות ברבעון 3"],both:["v6 + both signals","גרסה 6 ושני המדדים"],accel:["Sales acceleration","האצת הצמיחה במכירות"],net:["Net margin trend","מגמת שיעור הרווח הנקי"],operating:["Operating margin trend","מגמת הרווחיות התפעולית"],cash:["Cash and earnings","תזרים ורווח"],debt:["Interest coverage","כיסוי ריבית"],stability:["Current ratio","יחס שוטף"],industry:["Industry growth","צמיחה ענפית"],
  normalized:["Group profit if available","רווח מאוחד כשזמין"],strict:["Group profit for all","רווח מאוחד לכולם"],verified:["Statement tags matched","התאמת תגי הדוחות"],verified_group:["Tags + group profit","תגים ורווח מאוחד"],peer:["Business description","תיאור הפעילות"],combined:["Text + group profit","תיאור ורווח מאוחד"],two:["Two nearest by sales","שתי הקרובות במכירות"],three:["Three nearest by sales","שלוש הקרובות במכירות"],five:["Five nearest by sales","חמש הקרובות במכירות"],continuing:["Continuing operations","פעילות נמשכת"],debtBasis:["Debt components","רכיבי חוב"],seasonal:["Prior season","עונה מקבילה"],
  no_event:["No event flag","ללא התרעת אירוע"],no_conflict:["No accounting flag","ללא התרעה חשבונאית"],complete:["Complete inputs","נתונים מלאים"],suitable:["Peer screen passed","עברו סינון חברות השוואה"],cautious:["No evidence flags","ללא התרעות בראיות"],supported:["Standard support","תמיכה רגילה"],restricted:["Support + no flags","תמיכה ללא התרעות"],unanimous:["Both signals agree","שני המדדים תואמים"],
  auto_two:["Sales only · review set","מכירות בלבד במדגם הבדיקה"],expert:["Two expert peers","שתי חברות בבחירה מקצועית"],expert_all:["All expert peers","כל החברות בבחירה מקצועית"],expert_checked:["Expert + tags","בחירה מקצועית ותגים"],expert_both:["Expert + tags + group","בחירה מקצועית, תגים ואיחוד"]
};
const model=k=>t(...methods[k]);
const families={
  main:"v6 third nine persistence neutral previous two_avg",
  signals:"growth margin both smooth_growth smooth_margin sequential operating_only gross orders accel net operating cash debt stability industry seasonal",
  accounts:"normalized strict verified verified_group continuing debtBasis",
  peers:"peer combined two three five auto_two expert expert_all expert_checked expert_both",
  holds:"no_event no_conflict complete suitable cautious supported restricted unanimous verified"
};
const familyNames=()=>({main:t("Main comparisons","השוואות עיקריות"),signals:t("Indicators","מדדים"),accounts:t("Accounting","חשבונאות"),peers:t("Peer methods","שיטות לבחירת חברות"),holds:t("Withholding","הימנעות מחיזוי"),all:t("All methods","כל השיטות")});
const historyCache={};
function historyRows(){
  if(!historyCache[S.h]){
    const [keys,values]=D.records;
    historyCache[S.h]=values.filter(row=>row[0]===S.h).map(vals=>Object.fromEntries(keys.map((k,i)=>[k,vals[i]])));
  }
  return historyCache[S.h];
}
function confidenceDetail(r){
  const labels={issuer:t("Target","חברה נבדקת"),linked:t("Linked firms","חברות קשורות"),sic:t("Industry","ענף"),year:t("Origin year","שנת התחזית"),cross:t("Linked × year","חברות קשורות ושנה")};
  const classes=["positive","neutral","negative"];
  const ends=Object.keys(labels).flatMap(k=>[r[k+"_low"],r[k+"_high"]]).filter(x=>!miss(x));
  const limit=Math.max(5,...ends.map(x=>5*Math.ceil(Math.abs(x)*20)));
  const pos=x=>50+50*(100*x/limit);
  const range=k=>{
    const lo=r[k+"_low"],hi=r[k+"_high"];
    if(miss(lo)||miss(hi))return na();
    return b(fmt(100*lo,2)+" … "+fmt(100*hi,2))+
      '<span class="interval" aria-hidden="true" dir="ltr"><i style="left:'+pos(lo)+'%;width:'+(pos(hi)-pos(lo))+'%"></i></span>';
  };
  const confusion=table(t("Confusion matrix","טבלת סיווג"),[t("Actual","תוצאה"),t("Positive","חיובי"),t("Neutral","ניטרלי"),t("Negative","שלילי")],
    classes.map(k=>[direction(k),...classes.map(v=>+r.n?num(r[k+"_as_"+v]):na())]));
  return h2(t("Matched comparisons","השוואה באותם מקרים"))+
    filters(select("method",t("Inspect method","בדיקה לפי שיטה"),options(D.metrics.filter(x=>x.horizon===S.h).map(x=>x.method),model)))+
    note(t("Each 95% interval measures the accuracy difference in percentage points from ","רווחי הסמך של 95% מודדים את ההפרש בדיוק בנקודות אחוז לעומת ")+model(reference(S.h))+
      t(". Each resampling uses 5,000 draws of whole clusters. Few years or linked groups limit precision. Missing bounds give no evidence of improvement.",". בכל בדיקה בוצעו 5,000 דגימות של אשכולות שלמים. מיעוט שנים או קבוצות קשורות מגביל את הדיוק. גבול חסר אינו מעיד על שיפור."))+
    panel(split(h3(t("Paired gain and uncertainty","הפרש בזוגות ואי ודאות"))+
      line(t("Gain in points","הפרש בנקודות"),miss(r.gain)?na():pp(100*r.gain))+
      line(t("Wins / losses vs reference","הצלחות והפסדים מול הבסיס"),+r.n?pair(r.wins,r.losses):na())+
      Object.entries(labels).map(([k,v])=>line(v+(k==="cross"?"":" · "+num(r[k])),range(k))).join("")+
      (ends.length?note(t("Each line spans the 95% interval. Left to right, in points","כל קו מציג רווח סמך של 95%. משמאל לימין בנקודות אחוז")+" · "+b("−"+limit+" … 0 … +"+limit)):""),
      h3(t("Outcome by forecast","תוצאה לפי תחזית"))+note(t("Rows are actual directions. Columns are forecasts.","השורות מציגות תוצאות בפועל והעמודות תחזיות."))+confusion+
      line(t("Balanced accuracy","דיוק מאוזן"),pct(r.balanced))+line(t("Macro F1","ממוצע F1"),pct(r.macro_f1))))+
    note(t("Balanced accuracy averages recall across the three directions. Macro F1 averages each direction’s harmonic mean of precision and recall. An absent class can leave a metric unavailable.","דיוק מאוזן הוא ממוצע שיעורי הזיהוי בשלושת הכיוונים. מדד F1 הממוצע משקלל כל כיוון באופן שווה לפי הממוצע ההרמוני של הדיוק והרגישות. קטגוריה ללא נתונים עלולה למנוע חישוב."));
}
function historyView(){
  const ref=reference(S.h),base=metric(S.h,ref);
  const names=S.family==="all"?Object.keys(methods):families[S.family].split(" ");
  const items=unique([ref,...names]).map(k=>metric(S.h,k)).filter(Boolean);
  const title=t("Accuracy and coverage","דיוק וכיסוי");
  const comparison=table(title,[t("Method","שיטה"),t("Issued / attempts","תחזיות מתוך ניסיונות"),t("Coverage","כיסוי"),t("Correct / graded","הצלחות מתוך תוצאות"),t("Accuracy","דיוק"),t("Reference hits","הצלחות הבסיס"),t("Severe errors","טעויות חמורות")],
    items.map(r=>[model(r.method),pair(r.issued,r.attempted),bar(r.coverage,"blue"),pair(r.hits,r.n),bar(r.accuracy),+r.n?num(r.reference_hits):na(),+r.n?num(r.severe):na()]));
  return chooseH()+histNote()+
    stats([[pair(base.hits,base.n),model(ref)],[num(base.attempted),t("Attempts","ניסיונות")],[num(base.missing_results),t("Unknown outcomes","תוצאות חסרות")],[num(base.severe),t("Reference reversals","היפוכים בתחזית הבסיס")]])+
    filters(select("family",t("Methods","שיטות"),familyNames()))+
    note(t("Coverage counts forecasts among attempts. Accuracy counts matches among issued forecasts with known results. Bars span 0–100%. Each row compares with the reference on its own graded cases. A severe error predicts the opposite sign.","כיסוי הוא שיעור הניסיונות שבהם ניתנה תחזית. דיוק הוא שיעור ההצלחות בתחזיות עם תוצאה ידועה. הסולם הוא 0%–100%. בכל שורה ההשוואה היא לבסיס באותם מקרים. טעות חמורה היא חיזוי סימן הפוך."))+
    comparison+
    fold("contracts",t("What changes in each comparison","מה משתנה בהשוואות"),
      p(t("Statement matching requires the baseline fields for every member in the original filing. It tests structural agreement only. The group variant also uses explicit consolidated earnings where supported. The strict variant needs them for everyone. Missing minority interest is never treated as zero.","בדיקת התגים דורשת התאמה של שדות הבסיס בדוח המקורי אצל כל החברות. זו בדיקה מבנית בלבד. בגרסה המאוחדת משתמשים גם ברווח מאוחד מפורש כשקיים. בגרסה המחמירה הוא נדרש עבור כל חברה. נתון חסר על זכויות מיעוט אינו נחשב לאפס."))+
      p(t("The expert comparison starts with 29 reviewed companies. Its automated counterpart uses the two closest by sales. The original group alone defines the outcome. Remaining performance obligations are a limited proxy for future work. Confirming indicators may move a directional call to neutral.","ההשוואה המקצועית מתחילה ב־29 חברות שנבדקו. ההשוואה האוטומטית באותו מדגם משתמשת בשתי החברות הקרובות במכירות. הקבוצה המקורית לבדה קובעת את התוצאה. התחייבויות ביצוע שנותרו הן מדד חלקי לעבודה עתידית. מדדי אישוש עשויים לשנות תחזית כיוונית לניטרלית.")))+
    lagResults()+confidenceDetail(metric(S.h,S.method))+historicalSupport()+
    h2(t("Company history","היסטוריה לפי חברה"))+
    note(t("The search below uses the selected method and horizon. Open a record to see the original filing inputs. Missing outcomes never count as errors.","החיפוש מתייחס לשיטה ולטווח שבחרתם. אפשר לפתוח רשומה לבדיקת הנתונים בדוחות המקוריים. תוצאה חסרה אינה נחשבת לטעות."))+
    filters(search("hist"),select("result",t("Result","תוצאה"),allPlus({hit:t("Correct","נכונה"),miss:t("Incorrect","שגויה"),reverse:t("Reversal","היפוך חמור"),hold:t("No call","ללא תחזית"),missing:t("No outcome","ללא תוצאה")})),reset("hist"))+
    list("hist",["result"],()=>historyRows().filter(r=>{
      const x=r[S.method],a=r.actual,wrong=x&&a&&x!==a;
      return (+metric(S.h,S.method).attempted===850||r.reviewed==="1")&&match("hist",r.name,r.cik,r.sic,r.year,r.peers)&&
        ({all:true,hit:x&&x===a,miss:wrong,reverse:wrong&&a!=="neutral"&&x!=="neutral",hold:!x,missing:!a})[S.result];
    }),historicRecord);
}
function historicRecord(r){
  const record=k=>D.inputs[(S.h==="annual"?"annual":"quarter")+"-"+r.year+"-"+k];
  const names=ks=>ks?ids(ks).map(k=>b(record(k)?.name||k)).join(" · "):na();
  const reasons={missing_or_conflicting_sales:t("missing or conflicting sales","מכירות חסרות או סותרות"),no_original:t("original unavailable","חסר דוח מקורי"),annual_recast:t("annual recast","הצגה מחדש בדוח השנתי"),interim_recast:t("interim recast","הצגה מחדש בדוח ביניים"),missing_or_conflicting_income:t("missing or conflicting earnings","רווח חסר או סותר"),direct_sales_difference:t("sales mismatch","פער במכירות"),direct_income_difference:t("income mismatch","פער ברווח"),different_sales_concept:t("different sales concept","הגדרת מכירות שונה"),report_date:t("report date","מועד הדיווח"),sales_basis:t("sales basis","בסיס המכירות")};
  return fold("h"+r.year+r.cik,row(b(r.name),b(r.year),t("Call","תחזית"),direction(r[S.method]),t("Actual","תוצאה"),direction(r.actual)),
    note(b("CIK "+r.cik)+" · "+b("SIC "+r.sic))+
    (r.actual?"":tip((r.disposition.startsWith("peer")?t("Peer","חברת השוואה"):t("Target","חברה נבדקת"))+" · "+reasons[r.disposition.replace(/^(peer|target)_/,"")]))+
    split(line(t("Reference","בסיס"),direction(r.reference))+line(model(S.method),direction(r[S.method]))+line(model("verified_group"),direction(r.verified_group)),
      line(t("Original peers","חברות מקוריות"),names(r.peers))+line(t("Text selection","לפי תיאור פעילות"),names(r.text_peers))+(r.reviewed==="1"?line(t("Expert selection","בחירה מקצועית"),names(r.proposed)):""))+
    note(t("USD · Original filing tags may differ from frozen model inputs. The first company is the target. Consolidated earnings are a sensitivity check. A dash indicates missing evidence.","דולר ארה״ב · תגי הדוח המקורי עשויים להיות שונים מהנתונים ששימשו במודל. החברה הראשונה היא הנבדקת. רווח מאוחד משמש לבדיקת רגישות. קו מציין נתון חסר."))+
    table(t("Historical inputs","נתוני עבר"),[t("Filing","דוח"),t("Sales","מכירות"),t("Prior sales","מכירות קודמות"),t("Parent profit","רווח לבעלים"),t("Group profit","רווח מאוחד"),t("Tags","תגים")],
      [r.cik,...ids(r.peers)].map(k=>{const v=record(k);return v?[fileLink(v.url,b(v.name))||b(v.name),num(v.sales),num(v.prior),num(v.ni),num(v.group),v.matched==="1"?t("Matched","התאמה"):t("Unconfirmed","לא אומת")]:[b(k),na(),na(),na(),na(),na()]})));
}
function confidence(){
  const dims={tier:t("Agreement","הסכמה"),support:t("Support","תמיכה"),evidence:t("Evidence","ראיות"),constant:t("Constant","קבוע")};
  const levels={...statuses(),all:allLabel(),limited:t("No flag","ללא התרעה"),reduced:t("Reduced","מופחתת"),standard:t("Standard","רגילה"),event:t("Event","אירוע")};
  const cells=D.calibration.filter(r=>r.horizon===S.h&&r.dimension===S.dim);
  const matched=D.matched_calibration.filter(r=>r.horizon===S.h);
  const holds=D.abstention.filter(r=>r.horizon===S.h),a=holds.find(r=>r.method===S.hold);
  return chooseH()+histNote()+
    h2(t("Calibration of reference accuracy","כיול דיוק תחזית הבסיס"))+
    p(model(reference(S.h))+" · "+t("Earlier match rates estimate correctness in each category. The later sample tests those estimates. The year 2019 is omitted. These estimates have no independent validation.","שיעורי ההתאמה המוקדמים משמשים לאומדן הצלחה בכל קטגוריה. המדגם המאוחר בוחן את האומדנים. שנת 2019 הושמטה. לאומדנים אין אימות עצמאי."))+
    pills("dim",t("Group by","קיבוץ לפי"),dims)+
    note(t("Agreement counts how many of the prior-year and nine-month calls match the reference. Standard support requires at least one match, no opposite direction and no observed change when a peer is removed. Evidence flags are separate. Bars span 0–100%.","הסכמה סופרת כמה מתחזיות השנה הקודמת ותשעת החודשים תואמות לבסיס. תמיכה רגילה דורשת התאמה אחת לפחות, ללא כיוון מנוגד וללא שינוי שנצפה בהסרת חברת השוואה. התרעות על הראיות נבדקות בנפרד. הסולם הוא 0%–100%."))+
    table(t("Early and late match rates","שיעורי הצלחה מוקדמים ומאוחרים"),[dims[S.dim],"2012–2018",t("Estimate","אומדן"),"2020–2025",t("Observed","בפועל"),t("Gap in points","פער בנקודות")],
      cells.map(r=>[levels[r.level]??b(r.level),pair(r.train_hits,r.train),miss(r.absolute)?na():bar(r.estimate,"blue"),pair(r.hits,r.n),miss(r.absolute)?na():bar(r.rate),miss(r.absolute)?na():num(100*r.absolute,2)]))+
    h3(t("Matched calibration comparisons","השוואות כיול באותם מקרים"))+
    note(t("Each method and its constant use exactly the same later rows with an earlier estimate. Unmatched categories above show raw counts only and contribute no loss.","כל שיטה והאומדן הקבוע שלה נבחנים בדיוק באותן רשומות מאוחרות שיש להן אומדן מוקדם. בקטגוריות ללא התאמה מוצגות לעיל הספירות הגולמיות בלבד והן אינן נכללות בחישוב השגיאה."))+
    matchedLoss(matched.filter(r=>r.group==="all"),r=>dims[r.dimension])+
    (S.dim!=="constant"?fold("by-year",t("By origin year and reference direction","לפי שנת תחזית וכיוון הבסיס"),
      matchedLoss(matched.filter(r=>r.dimension===S.dim&&r.group!=="all"),r=>/^\d+$/.test(r.group)?b(r.group):direction(r.group))):"")+
    note(t("Lower is better. Brier averages squared errors for binary correctness. The weighted gap averages absolute differences by later count. Missing earlier frequencies exclude that category from both measures.","עדיף ערך נמוך. ציון ברייר הוא ממוצע ריבועי השגיאות בחיזוי הצלחה. הפער המוחלט משוקלל לפי מספר התוצאות המאוחרות. קטגוריה ללא שיעור מוקדם מוחרגת משני המדדים."))+
    h2(t("Cost of withholding a forecast","מחיר ההימנעות מתחזית"))+
    filters(select("hold",t("Issue only when","תנאי לפרסום תחזית"),options(holds.map(r=>r.method),model)))+
    stats([[pair(a.issued,a.attempts),t("Issued / attempted","תחזיות מתוך ניסיונות")],[num(a.hits_withheld),t("Correct calls lost","הצלחות שהוחמצו")],[num(a.errors_avoided),t("Errors avoided","טעויות שנמנעו")],[num(a.severe_avoided),t("Reversals avoided","היפוכים שנמנעו")]])+
    panel(split(line(t("Unknown outcomes withheld","נמנעו ללא תוצאה ידועה"),num(a.unknown_withheld))+line(t("Correct positives lost / positive outcomes withheld","חיוביות נכונות שהוחמצו מתוך תוצאות חיוביות ללא תחזית"),pair(a.positive_hits,a.positive_outcomes))+line(t("Correct negatives lost / negative outcomes withheld","שליליות נכונות שהוחמצו מתוך תוצאות שליליות ללא תחזית"),pair(a.negative_hits,a.negative_outcomes)),
      line(t("Break-even cost per error","עלות איזון לטעות"),num(a.break_even,2))+line(t("Net at error cost 1","נטו בעלות טעות 1"),num(a.equal_value_net))+line(t("Net at error cost 2","נטו בעלות טעות 2"),num(a.double_error_net))))+
    note(t("One correct call is worth one unit. Withholding is zero. Break-even equals correct calls lost divided by errors avoided. No money or expected return is implied. The joint filter requires both standard support and no evidence flags.","תחזית נכונה שווה יחידה אחת והימנעות שווה אפס. עלות האיזון היא מספר ההצלחות שהוחמצו חלקי הטעויות שנמנעו. אין כאן אומדן כספי או תשואה צפויה. הסינון המשולב דורש תמיכה רגילה וללא התרעות."))+
    dependence();
}
function dependence(){
  const powerLabels={annual_text:t("Year · text","שנה · תיאור"),q1_text:t("Q1 · text","רבעון 1 · תיאור"),annual_group:t("Year · group profit","שנה · איחוד"),q1_group:t("Q1 · group profit","רבעון 1 · איחוד"),q1_acceleration:t("Q1 · acceleration","רבעון 1 · האצה")};
  const overlap=D.overlap.slice(0,4);
  return h2(t("How many forecasts are independent?","כמה תחזיות בלתי תלויות?"))+
    p(t("These scenarios cover all pending periods. Even the largest subset with no repeated companies can share customers or economic shocks. The last three columns show hypothetical effective sample sizes. None is a count of verified results.","התרחישים מקיפים את כל התקופות הממתינות. גם בקבוצה הגדולה ביותר ללא חזרה על חברות עשויים להיות לקוחות או זעזועים משותפים. שלוש העמודות האחרונות מציגות גודל מדגם אפקטיבי משוער בכל תרחיש. אין מדובר בספירת תוצאות מאומתות."))+
    table(t("Dependence scenarios","תרחישי תלות"),[t("Sample","מדגם"),t("Calls","תחזיות"),t("Companies","חברות"),t("No reuse · maximum","ללא חזרה · מרב"),t("Low","נמוכה"),t("Medium","בינונית"),t("High","גבוהה")],overlap.map(r=>[tr(D.content.overlap.find(v=>v.sample===r.sample)),num(r.rows),num(r.companies),num(r.max_without_company_reuse),...["low","medium","high"].map(k=>num(r["ess_"+k],1))]))+
    fold("weights",t("Scenario assumptions","הנחות התרחיש"),p(t("The middle scenario assumes common variation shares of 18% for owners, 4% industry, 3% period, 1.5% year, 1% customers, 0.5% geography and 0.5% origin. Low uses one quarter of each share. High doubles each. Customer and geographic overlap come from filing phrases. They cannot quantify actual exposure.","בתרחיש הבינוני מניחים שונות משותפת של 18% לבעלים, 4% לענף, 3% לתקופה, 1.5% לשנה, 1% ללקוחות, 0.5% לאזור ו־0.5% למועד התחזית. בתרחיש הנמוך משתמשים ברבע מכל שיעור ובגבוה מכפילים כל שיעור. חפיפת הלקוחות והאזורים מבוססת על ביטויים בדוחות ואינה מודדת חשיפה בפועל.")))+
    h2(t("Independent pairs needed for 80% power","זוגות בלתי תלויים הנדרשים לעוצמה של 80%"))+
    pills("alpha",t("Two-sided significance","מובהקות דו־צדדית"),{"0.05":"5%","0.0125":"1.25%"})+
    note(t("Exact paired McNemar calculations assume the observed fraction where only one method is correct. A dash means the proposed gain exceeds that fraction. Q1 acceleration uses the longer 1,293-case study. Columns are gains in percentage points.","מבחן מקנמר המדויק לזוגות מניח את השיעור שנצפה שבו רק שיטה אחת צודקת. קו מציין שיפור גדול משיעור זה. מבחן ההאצה ברבעון 1 מבוסס על מחקר ארוך של 1,293 מקרים. השיפור בעמודות הוא בנקודות אחוז."))+
    table(t("Paired power","עוצמה בזוגות"),[t("Comparison","השוואה"),t("Changed correctness","שינוי בנכונות"),"+1","+3","+5","+10"],Object.entries(powerLabels).map(([k,title])=>{
      const rows=D.power.filter(r=>r.cohort===k&&r.alpha===S.alpha);
      return [title,pair(rows[0].changed_hits,rows[0].grades),...rows.map(r=>num(r.exact_80))];
    }));
}
function matchedLoss(rows,label){
  return table(t("Calibration loss","שגיאת כיול"),[t("Group","קבוצה"),t("Correct / graded","הצלחות מתוך תוצאות"),t("Brier score","ציון ברייר"),t("Brier · constant","ברייר · קבוע"),t("Weighted gap · points","פער משוקלל בנקודות"),t("Constant gap · points","פער בקבוע בנקודות")],
    rows.map(r=>[label(r),pair(r.correct,r.n),num(r.brier,4),num(r.same_sample_constant,4),num(100*r.ece,2),num(100*r.constant_gap,2)]));
}
const lagLabels=()=>({first:t("Q1 alone","רבעון 1 לבדו"),previous:model("previous"),lag_mean:t("Mean of Q1 and Q2","ממוצע רבעונים 1 ו־2"),three_mean:t("Mean of Q1–Q3","ממוצע רבעונים 1 עד 3"),deseason:t("Seasonal adjustment","התאמה לעונתיות"),financing_switch:t("Tight credit switch","שינוי בתנאי אשראי הדוק"),labor_switch:t("Slack labor switch","שינוי בתנאי שוק עבודה חלש")});
function lagResults(){
  if(S.h==="annual")return "";
  const names=lagLabels();
  const rows=D.lag_metrics.filter(r=>r.horizon===S.h);
  const title=t("Earlier quarters and economic conditions","רבעונים מוקדמים ותנאים כלכליים");
  return fold("lags",title,
    note(t("This analysis followed exposure to the results. The averages weight standalone quarters equally. The seasonal adjustment removes the previous year’s sequential change. Each economic switch uses nine months only under the named condition and Q3 otherwise.","ניתוח זה נעשה לאחר חשיפת התוצאות. הממוצעים נותנים משקל שווה לרבעונים נפרדים. התאמת העונתיות מסירה את השינוי בין רבעונים מקבילים בשנה הקודמת. כל בדיקה כלכלית משתמשת בתשעה חודשים רק בתנאי שצוין וברבעון 3 בשאר המקרים."))+
    table(title,[t("Method","שיטה"),t("Issued","תחזיות"),t("Matches","התאמות"),t("Q3 matches","התאמות רבעון 3"),t("Gain in points","הפרש בנקודות"),t("Severe errors","טעויות חמורות")],
      rows.map(r=>[names[r.method],pair(r.issued,r.attempted),pair(r.hits,r.n),pair(r.reference_hits,r.n),pp(100*r.gain),num(r.severe)]))+
    h3(t("Effect of quarterly filing checks","השפעת בדיקות הדיווח הרבעוני"))+
    note(t("The amounts-only screen allows a debt conflict, since debt does not enter the Q3 call. The full screen also requires no such conflict.","בדיקת הסכומים בלבד מאפשרת פער בחוב משום שהחוב אינו משמש לחיזוי לפי רבעון 3. בבדיקה המלאה נדרשת גם היעדר סתירה בחוב."))+
    table(t("Quarterly screens","בדיקות רבעוניות"),[t("Screen","בדיקה"),t("Passed","עברה"),t("Attempts","ניסיונות"),t("Q3 matches","התאמות רבעון 3"),t("Accuracy","דיוק")],
      D.field_accuracy.filter(r=>r.horizon===S.h).map(r=>[r.screen==="amounts"?t("Amounts only","סכומים בלבד"):t("All fields","כל השדות"),r.pass_check==="1"?t("Yes","כן"):t("No","לא"),num(r.attempted),pair(r.hits,r.n),bar(r.accuracy)])));
}
function historicalSupport(){
  const contract=S.method===reference(S.h)?"reference":S.method;
  const available=D.no_reuse.find(r=>r.sample===S.h+"_"+contract);
  if(!available)return "";
  const stability=D.stability.find(r=>r.horizon===S.h&&r.method===contract);
  const values={cash_backed:t("Cash-backed profit","רווח מגובה בתזרים"),cash_gap:t("Cash shortfall","פער בתזרים"),loss:t("Loss","הפסד"),slack:t("Slack","חלש"),tighter:t("Tighter","הדוק יותר"),high:t("High","גבוה"),lower:t("Lower","נמוך יותר"),small:t("Small","קטנה"),medium:t("Medium","בינונית"),large:t("Large","גדולה")};
  const axes={year:t("Origin","שנת תחזית"),condition:t("Earnings and cash","רווח ותזרים"),financing:t("Financing pressure","לחץ מימוני"),labor:t("Labor market","שוק העבודה"),size:t("Company size","גודל חברה"),sic:t("SIC","קוד ענף")};
  const title=t("Repeated companies and sensitivity to exclusions","חברות חוזרות ורגישות להחרגות");
  const rows=D.regime.filter(r=>r.horizon===S.h&&r.method===contract);
  return fold("stability",title,
    line(t("Maximum without company reuse / graded","מרב המקרים ללא חזרת חברה מתוך התוצאות"),pair(available.max_without_company_reuse,available.rows))+
    line(t("Peer groups changed / consecutive cases","קבוצות שהשתנו מתוך מקרים עוקבים"),pair(stability.set_changes,stability.consecutive_graded))+
    line(t("Directions changed / consecutive cases","כיוונים שהשתנו מתוך מקרים עוקבים"),pair(stability.call_changes,stability.consecutive_graded))+
    note(t("For the selected method, the first gain is measured inside each group. The second omits that group. Both use percentage points relative to the original reference. Fewer than 30 matched results cannot satisfy the minimum sample size.","לשיטה הנבחרת מוצג תחילה ההפרש בתוך כל קבוצה ואחר כך ההפרש לאחר השמטתה. שניהם בנקודות אחוז מול הבסיס המקורי. פחות מ־30 תוצאות מותאמות אינן עומדות בדרישת המינימום."))+
    Object.entries(axes).map(([k,v])=>fold("axis"+k,v,table(v,[v,t("Pairs","זוגות"),t("Gain","הפרש"),t("Others","אחרים"),t("Gain without group","הפרש ללא הקבוצה")],
      rows.filter(r=>r.axis===k).map(r=>[values[r.value]||b(r.value),num(r.n),pp(r.gain*100),num(r.rest),miss(r.without)?na():pp(r.without*100)])))).join(""));
}
