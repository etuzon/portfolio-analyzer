function planning(){
  const title=t("How many independent pairs?","כמה זוגות בלתי תלויים דרושים?");
  const rows=D.power.filter(x=>x.horizon===S.horizon&&x.pp===S.effect);
  return h2(title)+
    note(t("Each pair means both methods graded on one outcome. The calculation assumes independent pairs. Cases where exactly one method was right inform the design. Attrition and common shocks can raise recruitment needs.","זוג הוא שתי שיטות שנבדקו על אותה תוצאה. החישוב מניח אי־תלות בין הזוגות ומתבסס על מקרים שבהם רק שיטה אחת צדקה. נשירה וזעזועים משותפים עלולים להגדיל את המדגם הדרוש."))+
    filters(switchH(),field(t("Gain · percentage points","שיפור בנקודות אחוז"),pills("effect",t("Effect size","גודל השיפור"),{"1":"1","3":"3","5":"5","10":"10"})))+
    table(title,[t("Indicator","מדד"),t("One correct / graded","אחת צדקה מתוך המדורגות"),t("Approximate pairs","אומדן זוגות"),t("Exact pairs","חישוב מדויק"),t("Holm · first step","הולם · שלב ראשון"),t("Paired now","זוגות כעת"),t("Origins at full yield","מועדים בכיסוי מלא")],
      rows.map(x=>[indicatorLink(x.indicator),+x.n?pair(x.discordant,x.n):na(),num(x.approx),num(x.exact),num(x.initial_holm),num(x.paired_pending),num(x.origins_if_full_yield)]))+
    note(t("Plan for 80% power. The exact paired test uses 5% two-sided significance, reduced to 2.5% in the first Holm step. The origin count assumes the current number of new, independent pairs every time, all graded. Only operating margin is a primary forecast. The other rows are scenarios.","התכנון מכוון לעוצמה של 80%. המבחן המדויק לזוגות משתמש במובהקות דו־צדדית של 5%, ובשלב הראשון של תיקון הולם ב־2.5%. מספר המועדים מניח שבכל מועד יתקבל אותו מספר של זוגות חדשים ובלתי תלויים וכולם ידורגו. רק שיעור הרווח התפעולי נבחן כתחזית ראשית. יתר השורות הן תרחישים."))+dashes();
}
function simulation(){
  const title=t("Synthetic checks","בדיקות מדומות");
  const tests=D.simulation.reduce((n,x)=>n+Number(x.n),0);
  const passed=D.simulation.reduce((n,x)=>n+Number(x.passed),0);
  const faults={
    clean:t("Complete inputs","נתונים מלאים"),scope:t("Conflicting scope","סתירה בהיקף הדיווח"),
    recast:t("Changed comparative","שינוי נתוני השוואה"),missing:t("Missing cash","חסר תזרים"),
    interest:t("Negative expense","הוצאה שלילית"),liquidity:t("Zero liabilities","התחייבויות אפס"),
    period:t("Wrong period","תקופה שגויה"),basis:t("Reporting basis","בסיס דיווח"),
    nonfinite:t("Nonfinite value","מספר שאינו סופי"),sales:t("Invalid sales","הכנסות לא תקינות"),
    history:t("Incomplete history","עבר חסר"),conflicting:t("Mixed changes","שינויים מנוגדים")
  };
  const matrix=table(title,[t("Check","בדיקה"),t("Normal","רגיל"),t("Adverse","שלילי"),t("Extreme","קיצוני")],
    Object.entries(faults).map(([key,label])=>[label,...["normal","adverse","extreme"].map(regime=>{
      const x=D.simulation.find(item=>item.fault===key&&item.regime===regime);
      return pair(x.passed,x.n);
    })]));
  return h2(title)+p(pair(passed,tests)+" · "+t("checks passed","בדיקות שעברו")+" · "+num(D.simCount.distinct)+" "+t("distinct inputs","צירופי נתונים שונים"))+
    fold("simulation",t("Passed out of attempted, by test","בדיקות שעברו מתוך הניסיונות לכל סוג"),matrix)+
    note(t("Synthetic data can test arithmetic, thresholds and handling of missing information. They provide no evidence of forecasting accuracy.","נתונים מדומים מאפשרים לבדוק את החישובים, ערכי הסף והטיפול בנתונים חסרים. הם אינם מספקים ראיות לדיוק תחזיות."));
}
function limits(){
  return lead(t("No historical observation in this study qualifies as unseen evidence. Reusing a target or its filing across indicators does not create a new independent outcome.","אף תצפית עבר במחקר אינה נחשבת ראיה שטרם נחשפה. שימוש חוזר בחברת יעד או בדוח עבור כמה מדדים אינו יוצר תוצאה עצמאית נוספת."))+
    panel(h2(t("When to continue","מתי להמשיך"))+
      p(t("For each horizon require at least 30 independently verified pairs, a gain of at least three percentage points over the seasonal rule on identical coverage and superiority to the simple constants. All paired 95% lower bounds must be positive across multiple origins.","לכל אופק נדרשים לפחות 30 זוגות שאומתו באופן בלתי תלוי, יתרון של שלוש נקודות אחוז לפחות מול הכלל העונתי בכיסוי זהה ויתרון על הכללים הקבועים. כל הגבולות התחתונים של טווחי 95% להפרש צריכים להיות חיוביים על פני כמה מועדים."))+
      p(t("Reject additional severe reversals or losses over one point in balanced accuracy or macro F1. Check industry and year samples. Use the Holm adjustment at 5% for the two prospective primary operating-margin tests. Count incomplete tests as unsuccessful.","אין לקבל עלייה במספר ההיפוכים החמורים או ירידה של יותר מנקודה אחת בדיוק מאוזן או בממוצע F1. בודקים את גודל המדגמים לפי שנים וענפים. בשני המבחנים העתידיים המרכזיים לרווחיות תפעולית משתמשים בתיקון הולם ברמת 5%. מבחן שלא הושלם נחשב ככזה שלא עבר.")))+
    panel(h2(t("When to stop","מתי לעצור"))+
      p(t("Pause work on a direction without credible advantage. Keep its recorded predictions. Retiring it permanently requires two independent, adequately powered reviews across multiple origins with upper bounds below three points, or repeated harm.","משהים פיתוח שיטה שלא הראתה יתרון מהימן. שומרים את התחזיות שנרשמו. ויתור קבוע מצריך שתי בדיקות בלתי תלויות בעלות עוצמה מספקת על פני כמה מועדים, עם גבולות עליונים מתחת לשלוש נקודות, או נזק שחזר על עצמו."))+
      p(t("The annual model’s existing gate still requires 30 eligible current-model results, at least 75% matches and a 95% Wilson lower bound of at least 75%. A switch also requires independent replication and approval.","הדרישות הקיימות למודל השנתי נשמרות. דרושות 30 תוצאות כשירות של המודל הנוכחי, לפחות 75% התאמות וגבול תחתון של 75% לפחות ברווח וילסון של 95%. שינוי מחייב גם שחזור בלתי תלוי ואישור.")))+
    planning()+simulation()+
    D.content.limits.map(x=>panel(h3(heading(x))+p(tr(x)))).join("")+
    h2(t("Sources and scope","מקורות והיקף"))+
    note(t("Company records link to the dated filings. External references open in another tab and need a connection. The report itself runs offline.","ברשומות של החברות מופיעים קישורים לדוחות המקוריים. מקורות חיצוניים נפתחים בלשונית נוספת ודורשים חיבור לרשת. הדוח עצמו פועל גם ללא חיבור."))+
    links(D.content.sources.map(r=>link(r.url,tr(r))));
}
