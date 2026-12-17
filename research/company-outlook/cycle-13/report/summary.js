const indicators=()=>({
  acceleration:t("Revenue acceleration","האצה בצמיחת ההכנסות"),
  operating:t("Operating margin","שיעור רווח תפעולי"),
  net:t("Net margin","שיעור רווח נקי"),
  cash:t("Operating cash flow / sales","תזרים מפעילות שוטפת ביחס למכירות"),
  interest:t("Interest burden","נטל הריבית"),
  liquidity:t("Current ratio","יחס שוטף"),
  deterioration:t("Joint deterioration","הרעה משולבת")
});
const controls=()=>({
  season:t("Same season","תקופה מקבילה"),
  flat:t("Stable / other","יציבות או היעדר הרעה"),
  mode:t("Most common earlier class","התוצאה השכיחה בעבר"),
  combined:t("Q3 peer signal","מול חברות ההשוואה ברבעון 3")
});
const horizons=()=>({q1:t("Following Q1","הרבעון הראשון הבא"),fy:t("Following year","השנה הבאה")});
const years=()=>S.horizon==="q1"?"2020–2025":"2020–2024";
const axes=()=>({
  cross:t("Firms × years","חברות ושנים"),issuer:t("Company","חברה"),sic:t("Industry","ענף"),
  year:t("Year","שנה"),linked:t("Linked firms","חברות קשורות במדגם")
});
const indicator=()=>indicators()[S.indicator];
const controlName=()=>controls()[S.control];
const field=(k,input)=>`<div class="field"><span>${k}</span>${input}</div>`;
const switchH=()=>field(t("Horizon","אופק התחזית"),pills("horizon",t("Horizon","אופק התחזית"),horizons()));
const selectControl=()=>select("control",t("Comparison","בסיס ההשוואה"),controls());
const selectIndicator=()=>select("indicator",t("Indicator","מדד"),indicators());
const selectAxis=()=>select("axis",t("Uncertainty by","אי־ודאות לפי"),axes());
const metric=(i=S.indicator,c=S.control,h=S.horizon)=>D.metrics.find(r=>r.horizon===h&&r.indicator===i&&r.control===c);
const heading=r=>tr(r,"title_");
const primaryTest=()=>S.horizon==="q1"&&S.indicator==="operating"&&S.control==="season";
const indicatorLink=(i,title=indicators()[i])=>`<a href="#results" data-indicator="${i}">${title}</a>`;
const historyLink=(title,result="all",control=S.control)=>`<a href="#history" data-indicator="${S.indicator}" data-control="${control}" data-result="${result}">${title}</a>`;
const baseExplanation=()=>({
  season:t("Use Q1 of the forecast year or the previous full year. Adjacent Q1 changes share a base year with opposite signs, which can weaken this comparison.","משתמשים ברבעון הראשון של שנת התחזית או בשנה המלאה שקדמה לה. שינויים ברבעונים ראשונים עוקבים חולקים שנת בסיס בסימנים מנוגדים, והדבר עלול להחליש את ההשוואה."),
  flat:t("Always predict stability. For joint deterioration, always predict the event will be absent.","מניחים תמיד יציבות. במדד המשולב מניחים תמיד שלא תהיה הרעה משולבת."),
  mode:t("Use the most frequent observed class in 2012–2018, separately for each indicator and horizon. The 2019 gap separates estimation from comparison.","משתמשים בתוצאה השכיחה בשנים 2012–2018 לכל מדד ואופק בנפרד. שנת 2019 מפרידה בין תקופת האמידה לתקופת ההשוואה."),
  combined:t("Map the Q3 peer-relative sales and margin signal to up, stable or down. For joint deterioration only the negative signal counts as adverse. This proxy has a different original purpose.","ממירים את אות המכירות והרווחיות של רבעון 3 מול חברות ההשוואה לעלייה, יציבות או ירידה. רק אות שלילי מסמן הרעה משולבת. המדד המקורי נועד לשאלה אחרת.")
})[S.control];
const historicalNote=()=>note(t(
  "Origin years "+years()+". Each target period starts the following year. The results were already accessible. These match rates cannot establish future reliability.",
  "שנות התחזית "+b(years())+". תקופת היעד מתחילה בשנה שלאחר התחזית. התוצאות כבר היו נגישות. שיעורי ההתאמה האלה אינם מעידים על אמינות עתידית."
));
const plotRange=(rows,axes)=>Math.max(5,Math.ceil(Math.max(...rows.flatMap(r=>axes.flatMap(a=>[r[a+"_low"],r[a+"_high"],r.gain])).filter(v=>!miss(v)).map(v=>Math.abs(v)*100))/5)*5);
function forest(r,axis,span){
  const lo=r[axis+"_low"], hi=r[axis+"_high"];
  if(miss(lo)||miss(hi)||miss(r.gain))return na();
  const offset=x=>50+x*5000/span;
  return `<span class="estimate"><span class="interval" aria-hidden="true"><i style="left:${offset(lo)}%;width:${offset(hi)-offset(lo)}%"></i><b style="left:${offset(r.gain)}%"></b></span>${intervalText(lo,hi)}</span>`;
}
const rangeLabel=n=>b("−"+fmt(n)+"  ·  0  ·  +"+fmt(n));
const intervalKey=n=>note(t("Gain in percentage points. The diamond marks the observed gain. The line shows the middle 95% of 5,000 paired resamples. Scale ","תוספת דיוק בנקודות אחוז. המעוין מסמן את ההפרש שנמדד. הקו מציג את 95% האמצעיים מתוך 5,000 דגימות חוזרות בזוגות. קנה מידה ")+rangeLabel(n)+".");
function hitLabel(h,n,color=""){
  if(+n===0)return t("No grades","אין תוצאות");
  return `<span class="hits">${n>0?pct(h/n):na()} ${pair(h,n)}${n>0?track(h/n,color):""}</span>`;
}
function comparisonChart(){
  const title=t("Can the latest change beat a simple rule?","האם השינוי האחרון גובר על כלל פשוט?");
  const rows=Object.keys(indicators()).map(k=>metric(k));
  const span=plotRange(rows,[S.axis]);
  const cols=[t("Indicator","מדד"),t("Latest change","שינוי אחרון"),controlName(),t("Gain · points","הפרש בנקודות"),t("95% interval · points","טווח 95% בנקודות")];
  const records=rows.map(r=>{
    const primary=r.indicator==="operating"&&S.horizon==="q1"&&S.control==="season";
    return [indicatorLink(r.indicator)+(primary?`<small>${t("Primary test","מבחן ראשי")}</small>`:""),
      hitLabel(r.hits,r.graded),hitLabel(r.control_hits,r.graded,"blue"),
      `<strong class="effect">${pp(r.gain)}</strong>`,forest(r,S.axis,span)];
  });
  return h2(title)+
    filters(switchH(),selectControl(),selectAxis())+
    note(baseExplanation())+
    `<div class="comparison">${table(title,cols,records)}</div>`+
    intervalKey(span)+
    (rows.some(r=>!r[S.axis+"_low"])?note(t("A missing interval means one or fewer groups were available. No grades means no eligible matched outcomes.","טווח חסר מציין שהייתה לכל היותר קבוצה אחת. בהיעדר תוצאות לא נמצאו זוגות כשירים להשוואה.")):"")+
    note(t("Each pair of bars starts at zero and ends at 100% at full width. Both rules use the same graded cases in each row. Open an indicator to examine eligibility, errors and sensitivity.","לכל זוג עמודות אותו סולם מאפס עד 100%. בשני הכללים נבדקים אותם מקרים בכל שורה. בחרו מדד לבדיקת תנאי ההכללה, הטעויות ורגישות התוצאות."))+
    historicalNote();
}
function summary(){
  const base=metric("operating","season","q1"),challenge=D.reversal.find(x=>x.horizon==="q1"&&x.indicator==="operating");
  return lead(tr(D.content.decision))+
    h2(t("Q1 operating margin · correct forecasts","שיעור רווח תפעולי ברבעון 1 · תחזיות נכונות"))+
    stats([[num(base.graded),t("Matched outcomes","תוצאות משותפות")],
      [num(base.hits),t("Latest change","השינוי האחרון")],
      [num(base.control_hits),t("Same season","אותה תקופה בשנה הקודמת")],
      [num(challenge.control_hits),t("Season reversed · post hoc","היפוך עונתי · בדיעבד")]])+
    note(t("The reverse rule was tested after the results were known. All historical outcomes were accessible. None earns independent validation credit. ","כלל ההיפוך נבדק לאחר חשיפת התוצאות. כל תוצאות העבר היו נגישות ואין בהן אימות עצמאי. ")+go("pending",t("2,111 earlier forecasts await results.","2,111 תחזיות קודמות ממתינות לתוצאות.")))+
    comparisonChart()+warning()+
    h2(t("Where to stop and what to keep testing","היכן לעצור ומה להמשיך לבדוק"))+
    panel(`<div class="rank">${D.content.recommendations.map(r=>`<article><div><strong>${heading(r)}</strong>${p(tr(r))}</div></article>`).join("")}</div>`)+
    links([go("finance",t("Check source values","בדיקת נתוני המקור")),go("peers",t("Inspect peer selection","בחינת חברות ההשוואה")),go("forecasts",t("Explore the 2027 indicator study","בדיקת תחזיות המדדים לשנת 2027"))]);
}

function warning(){
  const title=t("Does a combined warning help?","האם אזהרה משולבת מועילה?");
  const header=[t("Horizon","אופק"),t("Warning rule hits","התאמות הכלל"),t("Never warn","ללא התרעות"),
    t("False alarms","התרעות שווא"),t("Missed declines","הרעות שהוחמצו"),t("Gain · points","הפרש בנקודות"),t("95% · firms × years","95% · חברות ושנים")];
  return h2(title)+
    p(t("A warning requires at least two declines among revenue acceleration, operating margin and operating cash flow relative to sales. All three must be observed. The rule gained 18 matches for Q1 and lost 53 for the full year against never warning. These results do not justify a general score.","אזהרה מתקבלת אם יש לפחות שתי ירידות מתוך שלושה מדדים, האצת צמיחת ההכנסות, שיעור הרווח התפעולי ויחס התזרים מפעילות שוטפת למכירות. כל השלושה נדרשים. מול כלל שאינו מתריע לעולם נוספו 18 התאמות ברבעון הראשון ואבדו 53 בשנה המלאה. התוצאות אינן מצדיקות ציון כולל."))+
    table(title,header,D.alerts.map(x=>{
      const m=metric("deterioration","flat",x.horizon);
      return [`<a href="#results" data-indicator="deterioration" data-control="flat" data-horizon="${x.horizon}">${horizons()[x.horizon]}</a>`,
        pair(m.hits,m.graded),pair(m.control_hits,m.graded),num(x.fp),num(x.fn),pp(m.gain),intervalText(m.cross_low,m.cross_high)];
    }));
}
