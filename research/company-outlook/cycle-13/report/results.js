const historyCache=new Map();
const histories=()=>{
  const key=S.indicator+"-"+S.horizon;
  if(!historyCache.has(key)){
    const [cols,values]=D.history, i=cols.indexOf("indicator"),h=cols.indexOf("horizon");
    historyCache.set(key,expandRows([cols,values.filter(r=>r[i]===S.indicator&&r[h]===S.horizon)]));
  }
  return historyCache.get(key);
};
const futureRows=expandRows(D.future);
const supplementTargets=new Set(futureRows.map(r=>r.cik));
const binary=()=>S.indicator==="deterioration";
const classes=()=>binary()?{adverse:t("Joint decline","הרעה משולבת"),other:t("Other","אחר")}:
  {up:S.indicator==="interest"?t("Lighter","ירידה בנטל"):t("Up","עלייה"),
    flat:t("Stable","יציבות"),down:S.indicator==="interest"?t("Heavier","עלייה בנטל"):t("Down","ירידה")};
const outcome=v=>v?tag(classes()[v],({down:"negative",up:"positive",adverse:"warn"})[v]):na();
const isPaired=r=>Boolean(r.call&&r[S.control]);
const isGraded=r=>isPaired(r)&&Boolean(r.actual);
const isSevere=(predicted,actual)=>["updown","downup"].includes(predicted+actual);
const holding=r=>!r.call?"withheld":!r[S.control]?"missing":"paired";
const resultKind=r=>!isPaired(r)?holding(r):!r.actual?"unknown":r.call===r.actual?r[S.control]===r.actual?"both":"win":r[S.control]===r.actual?"loss":"neither";
const verdicts=()=>({both:t("Both right","שתיהן צדקו"),win:t("Latest only right","רק השינוי האחרון צדק"),
  loss:t("Control only right","רק כלל ההשוואה צדק"),neither:t("Both wrong","שתיהן טעו"),
  unknown:t("No outcome","חסרה תוצאה"),withheld:t("No latest change","חסר שינוי אחרון"),
  missing:t("No control","חסר בסיס השוואה")});
const outcomeFilters=()=>({...verdicts(),graded:t("All graded","כל המדורגות"),
  ...(binary()?{}:{severe:t("Latest reversed","השינוי האחרון חזה כיוון הפוך")})});
const units=()=>binary()?t("declines out of 3","ירידות מתוך 3"):S.indicator==="liquidity"?t("times","פעמים"):t("percentage points","נקודות אחוז");
const indicatorRule=()=>({
  acceleration:t("Compare sales growth with growth one year earlier. A change beyond ±1 percentage point counts. Growth can remain positive during a slowdown.","משווים את קצב צמיחת ההכנסות לקצב שנה קודם. שינוי מעבר לנקודת אחוז אחת לכל כיוון נחשב מהותי. גם בהאטה המכירות עשויות לגדול."),
  operating:t("Operating income divided by the same period’s sales. The change must exceed half a percentage point in either direction.","הרווח התפעולי חלקי ההכנסות באותה תקופה. רק שינוי גדול מחצי נקודת אחוז לכל כיוון ייחשב מהותי."),
  net:t("Income attributable to owners divided by same-period sales, as tagged. A change beyond ±0.5 percentage points counts. Ownership attribution needs checking.","הרווח המיוחס לבעלים לפי התיוג חלקי ההכנסות באותה תקופה. רק שינוי מעבר לחצי נקודת אחוז לכל כיוון נחשב מהותי. יש לבדוק למי יוחס הרווח."),
  cash:t("Operating cash flow divided by sales over the same period. A change beyond ±1 percentage point counts. The input covers nine months.","תזרים המזומנים מפעילות שוטפת חלקי ההכנסות באותה תקופה. השינוי צריך לעלות על נקודת אחוז אחת לכל כיוון. נתון המוצא מכסה תשעה חודשים."),
  interest:t("Gross nonoperating interest expense divided by sales. A decline beyond 0.25 percentage points means a lighter burden. Positive figures denote relief. The input covers nine months.","הוצאות ריבית ברוטו מחוץ לפעילות השוטפת חלקי ההכנסות. ירידה של יותר מרבע נקודת אחוז מציינת הקלה בנטל. מספר חיובי מסמן הקלה. הנתון מכסה תשעה חודשים."),
  liquidity:t("Current assets divided by current liabilities at comparable period ends. Changes beyond ±0.10 times count. This ratio alone cannot establish debt capacity.","נכסים שוטפים חלקי התחייבויות שוטפות בתום תקופות מקבילות. רק שינוי מעבר ל־0.10 לכל כיוון נחשב מהותי. היחס לבדו אינו מוכיח יכולת פירעון."),
  deterioration:t("At least two of three must weaken beyond their thresholds. Use revenue acceleration, operating margin and cash flow to sales. All three are required. Other includes one decline.","לפחות שניים משלושת המדדים צריכים להיחלש מעבר לסף. בודקים את האצת ההכנסות, שיעור הרווח התפעולי והתזרים ביחס למכירות. כל השלושה נדרשים. גם ירידה במדד אחד מסווגת כאחר.")
})[S.indicator];
const signalHelp=()=>note(indicatorRule()+" "+t("Compare with the same period one year earlier. Exactly on a boundary counts as stable.","ההשוואה היא מול התקופה המקבילה שנה קודם. ערך בדיוק על הסף נחשב יציב."));
function scorecard(r){
  const counts=histories().filter(isGraded), rows=Object.entries(controls()).map(([key,title])=>{
    const v=metric(S.indicator,key);
    return [title, pair(v.paired,v.attempted),num(v.graded),hitLabel(v.hits,v.graded),hitLabel(v.control_hits,v.graded,"blue"),pp(v.gain),
      historyLink(t("Cases","מקרים"),"all",key)];
  });
  const title=t("Identical observations within each row","אותן תצפיות בכל שורה");
  return h2(title)+
    table(title,[t("Control","כלל השוואה"),t("Paired / total","שתיהן זמינות מתוך הכול"),t("Graded","דורגו"),t("Latest change","שינוי אחרון"),t("Control hits","הצלחות הבסיס"),t("Gain · points","הפרש בנקודות"),t("Inspect","בדיקה")],rows)+
    note(t("A match means the predicted class equals the observed class. Shared coverage can change across rows. Each full bar means 100%.","התאמה מתקבלת כשהסיווג החזוי זהה לזה שנמדד. הכיסוי המשותף עשוי להשתנות בין השורות. עמודה מלאה מציינת 100%."))+
    commonRows()+h2(t("Inspect one comparison","בחינת השוואה אחת"))+
    filters(selectControl())+note(baseExplanation())+
    panel(h3(t("From eligibility to grading","מתנאי ההכללה ועד לדירוג"))+
      split(
        line(t("Candidate issued / opportunities","תחזיות השינוי האחרון מתוך ההזדמנויות"),pair(r.issued,r.attempted))+
        line(t("Control issued / opportunities","תחזיות הבסיס מתוך ההזדמנויות"),pair(r.control_issued,r.attempted))+
        line(t("Both issued","שתיהן ניתנו"),num(r.paired))+
        line(t("Both issued, outcome unavailable","שתיהן ניתנו, התוצאה חסרה"),historyLink(num(r.paired-r.graded),"unknown")),
        line(t("Only the latest change right","רק השינוי האחרון צדק"),historyLink(num(r.wins),"win"))+
        line(t("Only the control right","רק כלל ההשוואה צדק"),historyLink(num(r.losses),"loss"))+
        line(t("Both right","שתיהן צדקו"),historyLink(num(+r.hits-r.wins),"both"))+
        line(t("Both wrong","שתיהן טעו"),historyLink(num(+r.graded-r.hits-r.losses),"neither"))
      )+links([historyLink(t("Explore all graded comparisons","לכל ההשוואות שדורגו"),"graded"),historyLink(t("Include ungraded records","כולל המקרים שלא דורגו"))]))+
    (+r.graded?errors(r,counts):tip(t("No eligible pairs for this comparison. Choose a different control to inspect errors or review the missing records.","אין זוגות מתאימים להשוואה זו. אפשר לבחור כלל אחר לבדיקת טעויות או לעיין ברשומות החסרות.")));
}
function errors(r,graded){
  const keys=Object.keys(classes()),event=binary()?"adverse":"down";
  const mistakes=(method,alarm)=>graded.filter(x=>alarm?(x[method]===event&&x.actual!==event):(x[method]!==event&&x.actual===event)).length;
  const title=t("What did each rule miss?","במה טעה כל כלל?");
  const metrics=[
    [t("Exact matches","התאמות מלאות"),pct(r.accuracy,2),pct(r.control_accuracy,2)],
    [t("Balanced accuracy","דיוק מאוזן"),pct(r.balanced,2),pct(r.control_balanced,2)],
    [t("Macro F1","ממוצע F1 לכל הסיווגים"),pct(r.macro_f1,2),pct(r.control_macro_f1,2)],
    [t("False alarms","התרעות שווא"),num(mistakes("call",true)),num(mistakes(S.control,true))],
    [t("Missed declines","הרעות שלא נחזו"),num(mistakes("call",false)),num(mistakes(S.control,false))]
  ];
  if(!binary())metrics.push([t("Opposite direction","כיוון הפוך"),historyLink(num(r.severe),"severe"),num(r.control_severe)]);
  const matrix=(m,label)=>h3(label)+table(label,[t("Prediction / actual","תחזית בשורה · תוצאה בעמודה"),...keys.map(k=>classes()[k])],keys.map(k=>[outcome(k),...keys.map(a=>num(graded.filter(x=>x[m]===k&&x.actual===a).length))]));
  return h2(title)+table(title,[t("Measure","מדד"),t("Latest change","שינוי אחרון"),controlName()],metrics)+
    note(t("Balanced accuracy averages each class’s recall equally. Macro F1 averages how well each class balances precision and recall. Alarms refer to the adverse class.","דיוק מאוזן נותן משקל שווה לשיעור הזיהוי של כל סיווג. מדד F1 ממוצע מאזן בכל סיווג בין שיעור הזיהוי לבין שיעור התחזיות הנכונות עבורו. התרעה מציינת תחזית להרעה."))+
    fold("matrix",t("Predicted and observed classes","הסיווג החזוי מול התוצאה בפועל")+" · "+num(r.graded),
      split(matrix("call",t("Latest change","שינוי אחרון")),matrix(S.control,controlName()))+
      note(binary()?t("A binary rule has no separate severe reversal measure.","בכלל בינארי אין מדד נפרד לטעות בכיוון ההפוך."):t("A severe reversal means predicting up when the actual change was down, or vice versa.","טעות חמורה היא תחזית לעלייה כאשר בפועל נמדדה ירידה, או להפך.")));
}
function uncertainty(r){
  if(!+r.graded)return "";
  const title=t("Does the gain survive shared risks?","האם היתרון נשמר כשמתחשבים בסיכונים משותפים?");
  const span=plotRange([r],Object.keys(axes()));
  return h2(title)+
    note(t("The estimate uses the same ","האומדן נשען על אותם ")+num(r.graded)+t(" comparisons. Positive gain favors the latest change. An interval spanning zero leaves the ranking uncertain."," מקרים. הפרש חיובי מצביע על יתרון לשינוי האחרון. כשהטווח כולל את האפס, סדר העדיפויות עדיין אינו ברור."))+
    table(title,[t("Resampling unit","יחידת הדגימה"),t("Groups","קבוצות"),t("Gain · points","הפרש בנקודות"),t("95% interval · points","טווח 95% בנקודות")],
      Object.entries(axes()).map(([k,title])=>[title,k==="cross"?b(fmt(r.linked)+" × "+fmt(r.year)):num(r[k]),pp(r.gain),forest(r,k,span)]))+
    intervalKey(span)+
    note(t("Resample whole companies, industries or years. The linked groups merge shared prediction inputs. The crossed check resamples these groups and years separately. Few years can make intervals unstable.","דוגמים חברות, ענפים או שנים בשלמותם. הקבוצות המקושרות מאחדות תחזיות שחולקות נתוני חברות. בבדיקה המשולבת דוגמים בנפרד קבוצות ושנים. מספר קטן של שנים עלול לערער את יציבות הטווחים."))+
    tip(t("Missing outcomes can change the ranking only where predictions differ. Unresolved disagreements ","תוצאות חסרות משנות את הדירוג רק כשהתחזיות חלוקות. מספר המחלוקות ללא תוצאה ")+num(r.unknown_disagreements)+
      t(". Possible gain across all issued pairs, in percentage points ",". טווח היתרון האפשרי בכל הזוגות שניתנו, בנקודות אחוז ")+intervalText(r.worst_gain,r.best_gain)+".");
}
function diagnostics(r){
  const c=D.calibration.find(x=>x.indicator===S.indicator&&x.horizon===S.horizon);
  const lab=t("How well did early hit rates transfer?","באיזו מידה שיעורי ההצלחה המוקדמים נשמרו?");
  const rows=[[t("By predicted class","לפי הסיווג החזוי"),num(c.n),num(c.brier,4),pct(c.ece,2)],
    [t("Single earlier rate","שיעור קודם אחיד"),num(c.n),num(c.constant_brier,4),pct(c.constant_gap,2)]];
  const splitLab=t("Separate test of the original peer-relative signals","בדיקה נפרדת של המדדים המקוריים ביחס לחברות ההשוואה");
  const names={relative_sales:t("Relative sales growth","צמיחת הכנסות יחסית"),relative_margin:t("Relative net margin","שיעור רווח נקי יחסי"),joint:t("Joint direction","כיוון משולב")};
  return h2(lab)+
    (!+c.n?tip(t("No eligible early sample. Neither the modal forecast nor a calibration estimate is available.","אין מדגם מוקדם מתאים. אין תחזית לפי השכיח ואין אומדן כיול.")):"")+
    table(lab,[t("Prior calibration","כיול מוקדם"),t("Matched cases","מקרים משותפים"),t("Brier loss","הפסד ברייר"),t("Calibration gap","פער כיול")],rows)+
    note(t("The Brier loss averages squared errors when estimating whether the call matched. The gap measures the absolute distance between earlier and observed hit rates, weighted by class size. Lower is better. Neither estimates a particular company’s success.","הפסד ברייר הוא השגיאה הריבועית הממוצעת באומדן ההתאמה בין התחזית לתוצאה. פער הכיול מודד את המרחק המוחלט בין שיעור ההצלחה הקודם לזה שנצפה, בשקלול גודל הקבוצות. ערך נמוך עדיף. אין כאן אומדן להצלחת חברה מסוימת."))+
    (S.horizon==="q1"?fold("relative",splitLab,
      p(t("Cycle 8 used sales growth and net margin relative to fixed peers. Each row here has its own Q1 outcome. Read across a row to see how each signal compared with reusing the joint Q3 forecast or the most frequent earlier class.","במחזור 8 נמדדו צמיחת המכירות ושיעור הרווח הנקי ביחס לחברות השוואה קבועות. לכל שורה תוצאה משלה ברבעון הראשון. השוו בתוך כל שורה בין המדד היחיד, התחזית המשולבת לרבעון השלישי והסיווג השכיח בעבר."))+
      table(splitLab,[t("Outcome","תוצאה"),t("Own hits","התאמות המדד"),t("Joint hits","התאמות המשולב"),t("Earlier mode","השכיח בעבר"),t("Balanced · own / joint","דיוק מאוזן · מדד ומשולב"),t("Reversals · own / joint","היפוכים · מדד ומשולב")],
        D.split.map(x=>[names[x.indicator],pair(x.hits,x.n),pair(x.proxy_hits,x.n),pair(x.mode_hits,x.n),pct(x.balanced)+" · "+pct(x.proxy_balanced),pair(x.severe,x.proxy_severe)]))):"");
}
function results(){
  const r=metric();
  return filters(switchH(),selectIndicator())+signalHelp()+historicalNote()+
    scorecard(r)+uncertainty(r)+reversal()+diagnostics(r)+sensitivity()+dashes()+
    links([historyLink(t("Examine individual cases","בדיקת מקרים בודדים")),go("limits",t("Review acceptance rules","תנאי קבלה"))]);
}

// Hold even the controls to one common outcome set before comparing all of them.
const inScope=x=>x.indicator===S.indicator&&x.horizon===S.horizon;
function commonRows(){
  const available=D.common.filter(inScope);
  const full=available.filter(r=>r.with_mode==="1");
  const use=+full[0].n?full:available.filter(r=>r.with_mode==="0");
  const name=t("Compare every method on one common sample","השוואת כל השיטות על מדגם משותף אחד");
  const labels={call:t("Latest change","שינוי אחרון"),...controls()};
  const noSeason=+use[0].n===0;
  const titles=[t("Method","שיטה"),t("Hits","התאמות"),t("Accuracy","דיוק"),t("Balanced","דיוק מאוזן"),t("Macro F1","ממוצע F1")];
  if(!binary())titles.push(t("Reversals","היפוכים"));
  return fold("common",name,
    (noSeason?tip(t("No annual interest observations have a seasonal benchmark. A common sample cannot be formed.","אין תצפיות ריבית שנתיות עם בסיס עונתי. אי אפשר ליצור מדגם משותף.")):
      note(+full[0].n?t("All five rules are available on every outcome below.","כל חמש השיטות זמינות לכל התוצאות בטבלה."):t("Four methods share these outcomes. No early interest observations support the modal control.","ארבע השיטות חולקות תוצאות אלו. אין תצפיות מוקדמות בריבית לביסוס כלל השכיחות."))+
      table(name,titles,use.map(v=>[labels[v.method],pair(v.hits,v.n),pct(v.accuracy,2),pct(v.balanced,2),pct(v.macro_f1,2),...(binary()?[]:[num(v.severe)])]))));
}
function sensitivity(){
  const strict=D.strict.find(inScope);
  const name=t("Seasonal comparison by origin and industry","השוואה עונתית לפי שנת התחזית והענף");
  const cols=[S.breakdown==="year"?t("Year","שנה"):t("Industry code","קוד ענף"),t("Graded / total","דורגו מתוך הכול"),t("Latest hits","התאמות השינוי האחרון"),t("Seasonal hits","התאמות עונתיות"),t("Gain · points","הפרש בנקודות")];
  const rows=D.subgroups.filter(x=>inScope(x)&&x.axis===S.breakdown);
  const training=D.training.filter(x=>inScope(x)&&x.level!=="all");
  const levels=D.levels.filter(inScope);
  const rates=t("Earlier and later matches by predicted class","התאמות בעבר ובהמשך לפי הסיווג החזוי");
  return fold("groups",name,
    note(t("The seasonal rule is the only benchmark in this breakdown. Small subsets can change sharply after a single result. A dash indicates no graded pair.","בפירוט זה כלל ההשוואה הוא עונתי בלבד. תוצאה אחת עלולה לשנות מאוד מדגם קטן. קו מציין שאין זוג מדורג."))+
    pills("breakdown",name,{year:t("Origin year","שנת התחזית"),sic:t("Industry","ענף")})+
    table(name,cols,rows.map(x=>[b(x.level),pair(x.graded,x.attempted),+x.graded?num(x.hits):na(),+x.graded?num(x.control_hits):na(),pp(x.gain)]))+
    h3(t("Stricter reporting check","בדיקה מחמירה של הדיווח"))+
    note(t("Keep only observations with the latest, seasonal and realized figures corroborated against prior originals. The stricter check changes coverage.","כאן נדרשת התאמה לדוחות קודמים מקוריים עבור השינוי האחרון, העונתי והתוצאה. הבדיקה המחמירה משנה את הכיסוי."))+
    (+strict.graded?line(t("Latest hits","התאמות השינוי האחרון"),pair(strict.hits,strict.graded))+line(t("Seasonal hits","התאמות עונתיות"),pair(strict.control_hits,strict.graded))+line(t("Gain · points","הפרש בנקודות"),pp(strict.gain)):note(t("No eligible results","אין תוצאות מתאימות"))))+
    fold("rates",rates,table(rates,[t("Class","סיווג"),"2012–2018",t("Early rate","שיעור מוקדם"),years(),t("Later rate","שיעור מאוחר")],levels.map(x=>{
      const z=training.find(v=>v.level===x.level);
      return [outcome(x.level),+z.n?pair(z.hits,z.n):na(),pct(x.early_rate),+x.n?pair(x.hits,x.n):na(),pct(x.observed)];
    }))+note(t("These are all known outcomes with a prediction. Calibration uses only classes with earlier observations.","כאן נכללות כל התוצאות הידועות שיש להן תחזית. הכיול משתמש רק בסיווגים שיש להם תצפיות מוקדמות.")));
}

function reversal(){
  const v=D.reversal.find(inScope);
  const title=t("What if the seasonal change reverses?","מה קורה כשהשינוי העונתי מתהפך?");
  const label=t("Exploratory · after seeing results","בדיקת המשך לאחר חשיפת התוצאות");
  const row=(key,name)=>[name,hitLabel(v[key+"hits"],v.graded,key?"blue":""),pct(v[key+"balanced"],2),pct(v[key+"macro_f1"],2),num(v[key+"severe"])];
  return h2(title)+tag(label,"warn")+
    p(t("Successive Q1 changes share a base year. After examining the original results, we tested the opposite of the last seasonal change. Stable stays stable. For the joint warning the two classes switch. This check cannot change a registered prediction.","שינויים ברבעונים ראשונים עוקבים חולקים שנת בסיס. לאחר בדיקת התוצאות המקוריות בדקנו את הכיוון ההפוך לשינוי העונתי האחרון. יציבות נשארת יציבות, ובאזהרה המשולבת מחליפים בין שתי הקבוצות. הבדיקה אינה משנה אף תחזית שנרשמה."))+
    (+v.graded?
      table(title,[t("Method","שיטה"),t("Matches","התאמות"),t("Balanced","דיוק מאוזן"),t("Macro F1","ממוצע F1"),t("Reversals","היפוכים")],
        [row("",t("Latest change","שינוי אחרון")),row("control_",t("Seasonal reversed","היפוך עונתי"))])+
      split(line(t("Gain · points","יתרון בנקודות"),pp(v.gain)),line(t("95% · firms × years","95% · חברות ושנים"),intervalText(v.cross_low,v.cross_high))):
      note(t("The seasonal control has no eligible outcomes.","לכלל העונתי אין תוצאות כשירות.")));
}
