const groups={
  core:["v6","third","normalized","peer","combined","nine","persistence","neutral","agree"],
  accounts:["normalized","strict","continuing","debtBasis"],
  economic:["peer","business","customer","geography","recurring","size","lagSales","capital","structure","maturity","profitability","trend","owners","two","three","five"],
  additions:["third","v6","growth","margin","both","nine","accel","net","operating","cash","debt","stability","industry"],
  withhold:["accounting","events","floor","comparable","agree","allChecks","stable"]
};
function subset(s,key){
  const family=state[key];
  if(s.metrics.length<10||family==="all")return s.metrics;
  const order=[...new Set([s.base,...groups[family]])];
  return order.map(id=>s.metrics.find(r=>r.id===id)).filter(Boolean);
}
function familySelect(s,key){
  if(s.metrics.length<10)return "";
  const options={
    core:t("Main comparisons","השוואות מרכזיות"),
    accounts:t("Accounting basis","בסיס חשבונאי"),
    economic:t("Peer selection","בחירת חברות השוואה"),
    additions:t("Quarterly additions","תוספות רבעוניות"),
    withhold:t("Abstention tests","בדיקות הימנעות מחיזוי"),
    all:t("All methods","כל השיטות")
  };
  return '<div class="filters family">'+select(key,t("Methods","שיטות"),options)+
    '<span>'+t("Showing ","מוצגות ")+pair(subset(s,key).length,s.metrics.length)+'</span></div>';
}
function bindFamily(key){
  if(!el(key))return;
  el(key).onchange=e=>{
    state[key]=e.target.value;
    render();
    el(key).focus({preventScroll:true});
  };
}
function calibration(s){
  const cells=s.bands.filter(r=>!absent(r.brier));
  if(!cells.length)return "";
  const title=t("Probability calibration in the known sample","כיול הסתברויות במדגם הידוע");
  const mean=field=>cells.reduce((sum,row)=>sum+row[field]*row.n,0)/cells.reduce((sum,row)=>sum+row.n,0);
  return fold("calibration",title,note(t("Estimate each level from 2012–2018 outcomes. Compare with a constant forecast equal to overall earlier accuracy. The Brier score averages squared probability errors for a correct forecast. Lower is better. The calibration gap weights the absolute difference between predicted and observed rates by graded count.",
      "אומדן כל רמה מבוסס על תוצאות 2012–2018. ההשוואה היא לתחזית קבועה בגובה הדיוק הכולל בתקופה המוקדמת. ציון ברייר הוא ממוצע ריבועי השגיאה בהסתברות להצלחה. ציון נמוך יותר עדיף. פער הכיול משקלל את ההפרש המוחלט בין התחזית לשיעור שנצפה לפי מספר התוצאות בכל רמה."))+
    table(title,[t("Level","רמה"),t("Earlier grades","תוצאות מוקדמות"),t("Later grades","תוצאות מאוחרות"),
      t("Brier by agreement","ברייר לפי הסכמה"),t("Brier for constant","ברייר לתחזית קבועה"),t("Absolute gap in points","פער מוחלט בנקודות אחוז")],
      [...cells.map(r=>({cells:[num(r.tier),num(r.train_n),num(r.n),num(r.brier,4),num(r.brier_constant,4),num(100*r.abs_gap,2)]})),
       {cls:"chosen",cells:[t("Overall","בסך הכול"),num(cells.reduce((n,r)=>n+r.train_n,0)),num(cells.reduce((n,r)=>n+r.n,0)),
         num(mean("brier"),4),num(mean("brier_constant"),4),num(100*mean("abs_gap"),2)]}]));
}
function dependence(metrics){
  const title=t("What if connected observations move together?","מה קורה כשתצפיות קשורות משתנות יחד?");
  const bounds=(r,key)=>num(r[key+"_n"])+" · "+
    (absent(r[key+"_lo"])?missing():b(sign(100*r[key+"_lo"])+" … "+sign(100*r[key+"_hi"])));
  return fold("clusters",title,
    note(t("Each cell shows a cluster count and a separate 95% interval for the paired accuracy gain in points. The calculation resamples complete clusters 5,000 times. Fewer than two clusters cannot yield a range. Connected companies include both original and proposed peers.",
      "בכל תא מוצגים מספר האשכולות ורווח סמך נפרד של 95% להפרש בדיוק בין זוגות, בנקודות אחוז. בכל אחת מ־5,000 הדגימות נבחרים אשכולות שלמים. אין אפשרות לאמוד טווח בפחות משני אשכולות. הקשרים בין החברות כוללים את חברות ההשוואה המקוריות והמוצעות."))+
    table(title,[t("Method","שיטה"),t("Target","חברה נבדקת"),t("Linked","קבוצות קשורות"),
      t("Industry","ענף"),t("Year","שנה"),t("Largest linked group","גודל הקבוצה המקושרת הגדולה ביותר")],
      metrics.map(r=>({cells:[model(r.id),...["cik","linked","sic","year"].map(k=>bounds(r,k)),num(r.largest)]}))));
}
function turnover(s){
  const methods=s.metrics.filter(r=>["peer","capital","business","customer","geography","recurring","size","lagSales",
    "structure","maturity","profitability","trend","owners","two","three","five","combined"].includes(r.id));
  if(!methods.length)return "";
  const title=t("What changes with different peers?","מה משתנה כשהעמיתות מתחלפות?");
  const qualifier=s.id==="annual"||s.id==="q1"?
    t("The main proposal compares product and market vocabulary in dated annual filings. Separate tests focus on individual topics, scale or earlier financial ratios. Terminology and asset ratios cannot establish common ownership, customers or pricing exposure.",
      "ההצעה העיקרית משווה מונחי מוצר ושוק בדוחות השנתיים שהיו זמינים במועד התחזית. הבדיקות הנפרדות מתמקדות בנושאים מסוימים, בגודל או ביחסים פיננסיים קודמים. מונחים ויחסי נכסים אינם מוכיחים בעלות משותפת, זהות לקוחות או חשיפה זהה למחירים."):
    t("The proposed pair is closest on earlier property, plant and equipment as a share of assets. The original pair is retained for evaluating every outcome.",
      "הזוג המוצע הוא הקרוב ביותר לפי שיעור הרכוש הקבוע מתוך הנכסים בתקופה הקודמת. תוצאת כל ההשוואות נשענת על הזוג המקורי.");
  return fold("turnover",title,note(qualifier)+
    note(t("Each line compares issued calls on the same graded cases. Peer changes count different sets of companies, irrespective of order. A call can change while both models still miss.",
      "כל שורה משווה תחזיות לאותם מקרים עם תוצאות. שינוי בעמיתות משמעו שינוי בזהות החברות בלי קשר לסדר שלהן. גם אחרי שינוי התחזית שתי השיטות עלולות לטעות."))+
    table(title,[t("Method","שיטה"),t("Paired","זוגות"),t("Peer changes","שינוי בהרכב"),t("Changed calls","שינוי בתחזית"),
      t("Wins","תיקונים"),t("Losses","הרעות"),t("Gain in points","הפרש בנקודות אחוז")],
      methods.map(r=>({cells:[model(r.id),num(r.n),num(r.changed_peers),num(r.changed),num(r.wins),num(r.losses),diff(r.delta)]}))));
}
