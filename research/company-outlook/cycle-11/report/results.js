function cohortTabs(key){
  return '<div class="tabs" role="group" aria-label="'+t("Choose one sample","בחירת מדגם אחד")+'">'+
    data.sets.map(s=>'<button type="button" aria-pressed="'+(state[key]===s.id)+'" data-set="'+safe(s.id)+'">'+tr(s)+'</button>').join("")+'</div>';
}
function chooseSample(key){
  for(const btn of document.querySelectorAll("[data-set]"))btn.onclick=()=>{
    state[key]=btn.dataset.set;
    if(key==="resultSet"){
      state.caseQuery=""; state.casePage=0; state.caseFilter="all";
    }
    render();
    [...document.querySelectorAll("[data-set]")].find(b=>b.dataset.set===state[key]).focus({preventScroll:true});
  };
}
const methodText = s=>'<p class="note">'+t("Reference","בסיס להשוואה")+" · "+model(s.base)+" · "+
  t("Cases with outcomes","מקרים עם תוצאות")+" "+pair(s.graded,s.attempts)+'</p>';
function results(){
  const s=sample(state.resultSet);
  const selected=subset(s,"resultFamily");
  const cols=[t("Method","שיטה"),t("Correct / paired","התאמות מתוך זוגות"),t("Reference hits","הצלחות הבסיס"),t("Accuracy","דיוק"),
    t("Issued / attempts","תחזיות מתוך ניסיונות"),t("Coverage","כיסוי"),t("Reversals","היפוכים חמורים")];
  const plot=table(t("Model comparison","השוואת שיטות"),cols,selected.map(r=>({
    cls:r.id===s.base?"chosen":"",
    cells:[model(r.id),pair(r.hits,r.n),r.n?num(r.ref_hits):missing(),bar(r.accuracy),pair(r.issued,s.attempts),ratio(r.issued,s.attempts),
      r.n?num(r.severe):missing()]
  })));
  const classes=[cols[0],t("Balanced accuracy","דיוק מאוזן"),"F1 · "+t("Macro","ממוצע פשוט"),
    t("False positive calls","חיובי שגוי"),t("Missed positives","חיובי שהוחמץ"),t("False negative calls","שלילי שגוי"),
    t("Missed negatives","שלילי שהוחמץ")];
  const classRows=selected.map(r=>({cls:r.id===s.base?"chosen":"",cells:[model(r.id),pct(r.balanced),pct(r.f1),
    ...["pfp","pfn","nfp","nfn"].map(k=>r.n?num(r[k]):missing())]}));
  const metricNote=t("A false positive call predicts positive when the actual result differs. A missed positive is a positive result forecast otherwise. The same logic applies to negative results. Balanced accuracy averages recall across the three classes. Macro F1 gives equal weight to their precision–recall scores.",
    "חיזוי חיובי שגוי הוא תחזית חיובית שהתוצאה שלה הייתה אחרת. החמצה היא תוצאה חיובית שקיבלה תחזית אחרת. אותה הבחנה חלה על תוצאות שליליות. הדיוק המאוזן הוא ממוצע שיעורי הזיהוי בשלוש הקטגוריות. כל קטגוריה מקבלת משקל שווה בממוצע ציוני F1.");
  const cases=data.cases.filter(c=>c.dataset===s.id);
  html("content",cohortTabs("resultSet")+intro(tr(s.why))+methodText(s)+evidenceAlert(s)+
    note(t("The reference hits in each row use those same pairs. Accuracy is the share correct on graded cases where both methods made a call. Coverage counts issued calls among all attempts. Each bar spans 0–100%. A reversal means predicting the opposite sign. A missing measure has no usable denominator or evidence.",
      "הצלחות הבסיס בכל שורה מתייחסות לאותם זוגות. הדיוק הוא שיעור התחזיות הנכונות במקרים עם תוצאות ועם תחזיות בשתי השיטות. הכיסוי הוא שיעור הניסיונות שבהם ניתנה תחזית. סולם התרשימים נע בין 0% ל־100%. היפוך חמור הוא חיזוי הסימן המנוגד. מדד חסר מעיד שאין בסיס לחישוב."))+
    familySelect(s,"resultFamily")+plot+turnover(s)+fold("classes",t("Balanced accuracy, F1 and class errors","דיוק מאוזן, ציוני F1 ושגיאות לפי כיוון"),
    note(metricNote)+table(t("Class errors","שגיאות לפי כיוון"),classes,classRows))+
    '<p class="note"><a id="toConfidence" href="#confidence">'+t("Compare paired gains, uncertainty and abstentions","להשוואת ההפרשים בזוגות, אי הוודאות וההימנעויות מחיזוי")+'</a></p>'+
    (cases.length?'<section>'+heading(t("Company records","רשומות לפי חברה"))+
    note(t("Open a group for the underlying comparison. The filters below affect only this list. The tables above use the full selected sample.",
      "אפשר לפתוח קבוצה לבדיקת נתוני ההשוואה. הסינון כאן חל רק על הרשימה. הטבלאות למעלה מתייחסות לכל המדגם שנבחר."))+
    '<div class="filters">'+query("caseQuery")+select("caseFilter",t("Reference forecast","תחזית הבסיס"),{
      all:t("All records","כל הרשומות"),examined:t("Detailed filing reviews","בדיקות דוחות מפורטות"),miss:t("Incorrect","שגויה"),reverse:t("Reversal","היפוך חמור"),
      changed:t("Different peer call","שינוי בעקבות בחירת עמיתות"),missing:t("No result","ללא תוצאה")})+reset()+'</div>'+ledger()+'</section>':""));
  chooseSample("resultSet");
  bindFamily("resultFamily");
  el("toConfidence").onclick=()=>{state.confSet=s.id;state.confFamily=state.resultFamily};
  if(cases.length)bindList("casePage","caseQuery",["caseFilter"],()=>{
    const filtered=cases.filter(c=>{
      if(!match(state.caseQuery,c.cik,c.name,c.sic,c.proposed,c.peers))return false;
      const incorrect=c.base&&c.actual&&c.actual!==c.base;
      return {all:true,examined:data.examples.includes(c.dataset+"-"+c.year+"-"+c.cik),miss:incorrect,reverse:incorrect&&c.actual!=="neutral"&&c.base!=="neutral",
        changed:c.peer&&c.peer!==c.base,missing:!c.actual}[state.caseFilter];
    });
    page(filtered,cases.length,"casePage",c=>entry(c.dataset+"-"+c.cik+"-"+c.year,c.name,
      quick(t("Origin","שנת תחזית"),b(c.year))+quick(t("Reference","בסיס"),direction(c.base))+
      quick(t("Actual","תוצאה"),direction(c.actual)),
      note(b(c.cik)+" · "+b("SIC "+c.sic))+"<p>"+tr(c.why).replace(/([+−-]\d+\.\d+)/g,"<bdi>$1</bdi>")+"</p>"+caseBody(c,model(s.base))+
      links(c.links.map((url,i)=>href(url,t("Source ","מקור ")+(i+1))))+caseInputs(c)+peerTests(c)));
  });
}
function peerNames(entries){
  return entries?.length?entries.map(x=>'<div class="name" dir="ltr">'+safe(x)+'</div>').join(""):missing();
}
function caseBody(c,base){
  return '<div class="split"><div><h3>'+t("Forecasts","תחזיות")+'</h3>'+
    line(base,direction(c.base))+
    line(t("Adjusted inputs","נתונים מותאמים"),direction(c.normalized))+
    line(t("Alternate peers","חברות השוואה חלופיות"),direction(c.peer))+
    line(t("Both changes","שני השינויים"),direction(c.combined))+
    '</div><div><h3>'+t("Original peers","חברות ההשוואה המקוריות")+'</h3>'+peerNames(c.peers)+
    '<h3>'+t("Proposed peers","חברות ההשוואה המוצעות")+'</h3>'+peerNames(c.proposed)+'</div></div>';
}
function interval(r,limit){
  if(absent(r.lo)||absent(r.hi))return missing();
  const x=n=>50+50*n/limit;
  return '<div class="range" aria-hidden="true"><i style="left:'+x(r.lo)+'%;width:'+
    (x(r.hi)-x(r.lo))+'%"></i><b style="left:'+x(r.delta)+'%"></b></div>'+
    '<div class="ticks"><span>'+b(sign(-limit*100))+'</span><span>0</span><span>'+b(sign(limit*100))+'</span></div>';
}
function confidence(){
  const s=sample(state.confSet);
  const title=t("Accuracy by confidence level","דיוק לפי רמת הביטחון בתחזית");
  const names=[t("0 · Low","0 · נמוכה"),t("1 · Middle","1 · בינונית"),t("2 · High","2 · גבוהה")];
  const bands=table(title,[t("Level","רמה"),t("Correct / graded","התאמות מתוך תוצאות"),
    t("Observed accuracy","דיוק שנמדד"),t("Estimated accuracy","אומדן הדיוק")],
    s.bands.map(r=>({cells:[names[r.tier],pair(r.hits,r.n),bar(r.accuracy),pct(r.predicted)]})));
  const others=subset(s,"confFamily").filter(r=>r.id!==s.base);
  const limit=Math.max(.01,Math.ceil(100*Math.max(...others.flatMap(r=>[r.lo,r.hi,r.delta].map(x=>Math.abs(x)||0))))/100);
  const gains=t("Change from the reference","שינוי ביחס לבסיס");
  const detail=table(gains,[t("Method","שיטה"),t("Pairs","זוגות"),t("Wins / losses","שיפור / הרעה"),
    t("Gain in points","הפרש בנקודות אחוז"),t("Linked groups · 95%","קבוצות קשורות · 95%"),t("Lower to upper","גבולות הרווח")],
    others.map(r=>({cells:[model(r.id),num(r.n),r.n?pair(r.wins,r.losses):missing(),diff(r.delta),interval(r,limit),
      absent(r.lo)?missing():b(sign(r.lo*100)+" … "+sign(r.hi*100))]})));
  const planning=t("How many independent pairs?","כמה זוגות בלתי תלויים נדרשים?");
  const power=table(planning,[t("Method","שיטה"),t("Discordant pairs","זוגות עם הצלחה אחת"),t("Share","שיעור"),
    t("Required for 3 points","נדרשים ל־3 נקודות אחוז")],others.map(r=>({cells:[model(r.id),
      r.n?pair(r.wins+r.losses,r.n):missing(),bar(r.n?(r.wins+r.losses)/r.n:null),num(r.power)]})));
  const cost=t("The cost of withholding a forecast","מחיר ההימנעות מחיזוי");
  const selective=s.metrics.filter(r=>r.issued<s.attempts||r.missed||r.avoided);
  const bandRate=(tier,key)=>b(format(100*s.bands.find(r=>r.tier===tier)[key],1)+"%");
  const seen=i=>bandRate(i,"accuracy"), earlier=i=>bandRate(i,"predicted");
  const caution=s.id==="q1"?insight(t("For the Q3 reference, observed accuracy rose from "+seen(0)+" to "+seen(1)+" and "+seen(2)+" with greater agreement. The earlier estimates were "+earlier(0)+", "+earlier(1)+" and "+earlier(2)+". They understated later accuracy at every level. Full agreement kept 191 hits among 296 grades, leaving out 267 correct calls and 24 severe reversals.",
    "ככל שההסכמה גדלה, הדיוק שנמדד בחזרה על הרבעון השלישי עלה מ־"+seen(0)+" ל־"+seen(1)+" ול־"+seen(2)+". האומדנים המוקדמים היו "+earlier(0)+", "+earlier(1)+" ו־"+earlier(2)+", נמוכים מהדיוק שנמדד אחר כך בכל רמה. הסכמה מלאה השאירה 191 הצלחות מתוך 296 תחזיות עם תוצאות, והוציאה 267 תחזיות נכונות ו־24 היפוכים חמורים.")):"";
  const costs=table(cost,[t("Method","שיטה"),t("Coverage","כיסוי"),t("Accuracy when graded","דיוק במקרים שנבדקו"),
    t("Missed correct calls","תחזיות נכונות שהוחמצו"),t("Of which directional","מתוכן חיוביות או שליליות"),t("Reversals avoided","היפוכים חמורים שנחסכו")],
    selective.map(r=>({cells:[model(r.id),bar(s.attempts?r.issued/s.attempts:null),pct(r.accuracy),num(r.missed),num(r.lost_signals),num(r.avoided)]})));
  html("content",cohortTabs("confSet")+intro(tr(s.why))+methodText(s)+evidenceAlert(s)+
    '<section>'+heading(title)+'<p>'+tr(s.confidence)+'</p>'+bands+caution+
    note(t("Only graded cases enter the observed proportion. Higher agreement can still accompany an incorrect call. A level without an estimated probability cannot be checked for probability calibration.",
      "השיעור שנמדד כולל רק מקרים עם תוצאה. גם כשיש הסכמה רחבה התחזית עלולה להיות שגויה. בלי אומדן הסתברות אי אפשר לבדוק את כיול ההסתברויות."))+'</section>'+
    calibration(s)+(selective.length?'<section>'+heading(cost)+'<p>'+t("An abstention earns no credit. For cases the method omits, count the reference’s correct calls and severe reversals separately. Missing evidence can also reduce coverage.",
      "הימנעות מחיזוי אינה הצלחה. במקרים שהשיטה משמיטה סופרים בנפרד את ההצלחות ואת ההיפוכים החמורים של שיטת הבסיס. גם חוסר בנתונים עשוי להקטין את הכיסוי.")+'</p>'+costs+'</section>':"")+
    '<section>'+heading(gains)+'<p>'+t("A win corrects a miss. A loss spoils a correct call. Divide their difference by the number of pairs to get the gain. Each dot shows that gain in percentage points. The line spans the 95% interval from resampling groups linked by shared companies. The center marks zero.",
      "שיפור מתקן טעות והרעה מבטלת הצלחה. חלוקת ההפרש בין מספר השיפורים למספר ההרעות במספר הזוגות נותנת את השינוי בדיוק. הנקודה מציגה את ההפרש בנקודות אחוז. הקו מציג רווח סמך של 95% מדגימה חוזרת של קבוצות הקשורות דרך חברות משותפות. במרכז נמצא אפס.")+'</p>'+
    familySelect(s,"confFamily")+detail+dependence(others)+note(t("Intervals crossing zero are compatible with gains and losses. Clustering by shared firms alone leaves correlated industries and reporting periods. Multiple exploratory comparisons increase the chance of a misleading gain.",
      "רווח סמך שחוצה אפס מתיישב גם עם שיפור וגם עם הרעה. קיבוץ לפי חברות משותפות בלבד עדיין משאיר תלות בין ענפים ותקופות דיווח. ריבוי השוואות מגדיל את הסיכוי למצוא שיפור מקרי."))+'</section>'+
    '<section>'+heading(planning)+'<p>'+t("Cycle 10 estimated 915 pairs because exactly one method was right on 136 of 1,293 comparisons. Each method below uses its own observed frequency. The planning target is a three percentage point gain with 80% power at a two-sided 5% level.",
      "בסבב 10 האומדן היה 915 זוגות, כי רק שיטה אחת צדקה ב־136 מתוך 1,293 השוואות. האומדנים כאן מבוססים על השכיחות שנצפתה בכל שיטה. יעד התכנון הוא שיפור של שלוש נקודות אחוז בעוצמה של 80% וברמת מובהקות דו־צדדית של 5%.")+'</p>'+
    power+note(t("A changed forecast can still leave both methods wrong. A discordance rate below 3% cannot support a three-point gain at that rate. Dependence and incomplete evidence increase recruitment needs.",
      "שינוי בתחזית עדיין עשוי להשאיר את שתי השיטות עם טעות. כששיעור הזוגות עם הצלחה יחידה נמוך מ־3%, שיפור של שלוש נקודות אחוז אינו אפשרי בשיעור הזה. תלות בין מקרים ומידע חסר מגדילים את המדגם הדרוש."))+'</section>');
  chooseSample("confSet");
  bindFamily("confFamily");
}
function shippingNote(){
  return note(t("The partial income adjustment changed three graded forecasts in 2024. All three involve the same shipping companies. Teekay, Star Bulk Carriers and Navios Maritime Partners each serve as the target once and a peer twice. That concentration limits the evidence.",
    "ההתאמה החלקית של הרווח שינתה שלוש תחזיות עם תוצאות במדגם 2024. שלושתן מתייחסות לאותן חברות ספנות. טיקיי, סטאר באלק קריירס ונאביוס מריטיים פרטנרס משמשות כל אחת פעם אחת כחברה נבדקת ופעמיים כחברת השוואה. ריכוז כזה מגביל את כוחן של הראיות."));
}
function evidenceAlert(s){
  if(s.id==="f2024")return shippingNote();
  if(s.joint){
    const r=s.joint;
    return note(t("Automatic extraction of business descriptions can include cross-references and omit relevant text. Resampling linked groups and years together gives a 95% interval of ",
      "בחילוץ אוטומטי של תיאורי פעילות עלולות להיכלל הפניות לסעיפים אחרים ולהישמט פסקאות חשובות. בדגימה חוזרת של קבוצות קשורות ושנים יחד מתקבל רווח סמך של 95% בגבולות ")+
      b(sign(r.low*100)+" … "+sign(r.high*100))+
      t(" percentage points for the change in accuracy from matching on descriptions. It includes zero. Only six years contribute.",
        " נקודות אחוז לשינוי בדיוק בעקבות התאמת חברות לפי תיאור הפעילות. הרווח כולל אפס ומתבסס על שש שנים בלבד."));
  }
  if(s.id!=="q2011")return "";
  const title=t("Check the 2011 reports and the two alternative treatments","בדיקת דוחות 2011 ושתי החלופות לסיווג ההכנסות");
  const issue=t("Kodiak accounts for the only apparent gain from adjusting profit. Petrocorp’s Revenues tag contains cost of revenue. After grading, using sales from its statements and excluding other income at Toreador removes the gain. The original grades remain mechanical.",
    "קודיאק אחראית לשיפור היחיד שנראה בעקבות התאמת הרווח. תג ההכנסות של פטרוקורפ מכיל את עלות ההכנסות. בבדיקה בדיעבד, שימוש במכירות מהדוחות של פטרוקורפ והוצאת הכנסות אחרות אצל טוראדור מבטלים את השיפור. התוצאות החישוביות המקוריות נשמרו.");
  const companies={"0001109553":"Kodiak","0001393044":"Petrocorp","0000098720":"Toreador"};
  const amounts=table(title,[t("Company","חברה"),t("Report","דוח"),t("Tagged USD","לפי התג בדולר"),t("Prior tagged USD","לפי התג בשנה הקודמת בדולר"),
    t("Alternate USD","חלופה בדולר"),t("Prior alternate USD","חלופה בשנה הקודמת בדולר")],
    data.kodiak.map(r=>({cells:[name(companies[r.cik]),href(r.url,t("Q","רבעון ")+r.quarter),num(r.tagged),num(r.tagged_prior),num(r.face),num(r.face_prior)]})));
  const ways=[t("Original tags","תגים מקוריים"),t("Only Toreador operating sales","מכירות תפעוליות רק בטוראדור"),
    t("Only Petrocorp sales","מכירות מדווחות רק בפטרוקורפ"),t("Both treatments","שתי ההתאמות")];
  const calls=table(t("Effect on Kodiak","ההשפעה על קודיאק"),[t("Basis","בסיס"),t("Q2 reference","בסיס לרבעון 2"),
    t("Q2 adjusted income","רווח מותאם ברבעון 2"),t("Q3 outcome","תוצאה לרבעון 3")],ways.map((label,i)=>{
      const row=q=>data.stress.find(r=>Number(r.quarter)===q&&2*Number(r.petro_face)+Number(r.toreador_operating)===i);
      return {cells:[label,direction(row(2).owner_direction),direction(row(2).partial_direction),direction(row(3).owner_direction)]};
    }));
  return flag(issue)+fold("kodiak",title,note(t("Both tests are retrospective. Changing Petrocorp alone changes the Q3 outcome to neutral and still favors the adjusted forecast. Using both changes favors the reference instead. The two original peers remain the same.",
    "שתי הבדיקות נערכו בדיעבד. תיקון פטרוקורפ בלבד משנה את התוצאה ברבעון השלישי לניטרלית ועדיין נותן יתרון לתחזית המותאמת. בשילוב שני השינויים היתרון עובר לתחזית הבסיס. שתי חברות ההשוואה נשארות קבועות."))+calls+amounts);
}
