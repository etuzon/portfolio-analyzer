// Unchanged research calls originating in cycles 2–12.
const model=k=>({
  v6:t("Annual v6","גרסה שנתית 6"),third:t("Q3 alone","רבעון 3 לבדו"),
  nine:t("Nine months","תשעה חודשים"),persistence:t("Repeat prior year","חזרה על השנה הקודמת"),
  neutral:t("Always neutral","תמיד ניטרלי"),previous:t("Q2 alone","רבעון 2 לבדו"),
  growth:t("v6 + Q3 growth","גרסה 6 וצמיחה ברבעון 3"),margin:t("v6 + Q3 margin","גרסה 6 ורווחיות ברבעון 3"),
  both:t("v6 + both signals","גרסה 6 ושני המדדים"),accel:t("Sales acceleration","האצת הצמיחה במכירות"),
  strict:t("Group profit for all","רווח מאוחד לכולם")
})[k];
const pendingRows=[...D.prior,...D.forward];
const oldPanels=()=>({
  "annual-original":t("Original annual","שנתי מקורי"),"annual-screened":t("Screened annual","שנתי מסונן"),
  "guidance-software":t("Software guidance","תחזיות תוכנה"),"guidance-holiday":t("Holiday guidance","תחזיות חגים"),
  "q1-original":t("Original Q1","רבעון 1 מקורי"),"q1-screened":t("Screened Q1","רבעון 1 מסונן"),
  "q2-original":t("Original Q2","רבעון 2 מקורי"),"q2-screened":t("Screened Q2","רבעון 2 מסונן"),
  Q1_US:t("US Q1 · 11","רבעון 1 ארה״ב · 11"),Q2_US:t("US Q2 · 11","רבעון 2 ארה״ב · 11"),
  Q1_mixed:t("Mixed Q1 · 11","רבעון 1 מעורב · 11"),Q2_mixed:t("Mixed Q2 · 11","רבעון 2 מעורב · 11"),
  forward:t("US Q1 · 10","רבעון 1 ארה״ב · 10"),forwardExt:t("Q1 extension · 10","רבעון 1 הרחבה · 10"),forwardMix:t("Mixed Q1 · 10","רבעון 1 מעורב · 10")
});
function panelLabel(k){
  if(oldPanels()[k])return oldPanels()[k];
  const r=D.panels.find(v=>v.panel===k);
  const names={
    c10_forwardExt:t("10 extension","10 הרחבה"),c10_forwardMix:t("10 mixed","10 מעורב"),c10_forward:t("10 US","10 ארה״ב"),
    c11_Q1_US:t("11 US Q1","11 ארה״ב ר1"),c11_Q2_US:t("11 US Q2","11 ארה״ב ר2"),
    c11_Q1_mixed:t("11 mixed Q1","11 מעורב ר1"),c11_Q2_mixed:t("11 mixed Q2","11 מעורב ר2"),"c8_q1-screened":t("8 screened","8 מסונן"),
    "foreign_ifrs-full_USD":"IFRS · USD","foreign_us-gaap_USD":"US GAAP · USD","foreign_us-gaap_CNY":"US GAAP · CNY",
    new:t("New 10-K","10-K חדש"),wide_forwardExt:t("Wide extension","פער בהרחבה"),wide_forwardMix:t("Wide mixed","פער במעורב"),
    wide_forward:t("Wide US","פער בארה״ב"),"wide_q1-original":t("Wide original","פער במקורי"),"wide_q1-screened":t("Wide screened","פער במסונן")
  };
  return names[k.slice(0,-r.horizon.length-1)]+" · "+periodName(r.horizon);
}
const waveLabel=r=>r.cohort?t("Cycle 12","מחזור 12"):t("Before cycle 12","לפני מחזור 12");
const cohortNames=()=>({c8:t("Cycle 8","מחזור 8"),c10:t("Cycle 10","מחזור 10"),c11:t("Cycle 11","מחזור 11"),new:t("New 10-K","דוחות 10-K חדשים"),foreign:t("International","בינלאומיות"),wide:t("Wide spread","פער גודל ניכר")});
const callName=k=>({second:model("previous"),agreement:t("Agreement only","רק בהסכמה")})[k]||model(k);
function timeline(){
  const windowStart=k=>D.forward.find(r=>r.horizon===k).open.split("/").reverse().join("");
  const steps=unique(D.forward.map(r=>r.horizon)).sort((a,c)=>windowStart(a).localeCompare(windowStart(c))||a.localeCompare(c));
  const title=t("Cycle 12 filing windows","מועדי הדיווח של מחזור 12");
  return h2(title)+
    note(t("Select a period to inspect forecasts registered in Cycle 12. Counts are for planning. A disagreement means different predictions. Both can be wrong. Derived Q4 and annual results overlap.","בחרו תקופה לבדיקת התחזיות ממחזור 12. המניינים משמשים לתכנון. אי הסכמה מציינת תחזיות שונות, ושתיהן עלולות להיות שגויות. הרבעון הרביעי המחושב והתוצאה השנתית חופפים."))+
    table(title,[t("Period","תקופה"),t("Opens","פתיחה"),t("Deadline","מועד אחרון"),t("Calls","תחזיות"),t("Disagreements","אי הסכמות"),t("Share","שיעור")],steps.map(k=>{
      const rows=D.forward.filter(r=>r.horizon===k),v=rows[0],n=rows.filter(r=>r.primary!==r.benchmark).length;
      return [`<button data-period="${k}">${periodName(k)}</button>`,b(v.open),b(v.deadline),num(rows.length),num(n),bar(n/rows.length,"blue")];
    }))+
    fold("prior",t("15 earlier panels and deadlines","15 קבוצות קודמות ומועדים"),
      note(t("Review six sales announcements by 31/03/2027, then their filings by 30/04/2027. Keep 95 original and 50 screened annual calls separate through 06/03/2028.","יש לבדוק שש הודעות מכירות עד 31/03/2027 ואחר כך את הדוחות עד 30/04/2027. יש לשמור בנפרד את 95 התחזיות השנתיות המקוריות ו־50 המסוננות עד 06/03/2028."))+
      table(t("Earlier forecasts","תחזיות קודמות"),[t("Panel","קבוצה"),t("Period","תקופה"),t("Calls","תחזיות"),t("Filing deadline","מועד דיווח אחרון")],Object.entries(oldPanels()).map(([k,v])=>{
        const rows=D.prior.filter(r=>r.panel===k);return [v,periodName(rows[0].horizon),num(rows.length),b(rows[0].deadline)];
      })))+
    fold("rules",t("How outcomes will be judged","כיצד ייבחנו התוצאות"),
      p(t("Quarterly tests compare Q3 2026 with the nine months through September. For US annual filings compare nine months with FY2025 for 2026, then reverse the comparison for 2027. Foreign annual tests compare FY2025 with neutral, separately by currency and accounting standard.","המבחנים הרבעוניים משווים את רבעון 3 של 2026 לתשעת החודשים עד ספטמבר. בדוחות השנתיים האמריקאיים משווים את תשעת החודשים לשנת 2025 עבור 2026 והופכים את סדר ההשוואה עבור 2027. בדוחות השנתיים הזרים משווים את 2025 לתחזית ניטרלית, בנפרד לפי מטבע ותקן."))+
      p(t("An independent reviewer must confirm the first original statements for every member, dates, control, currency, reporting scope and continuity. A missing or unresolved comparison is ungraded. No substitutions or automated follow-up. Only 19 of 127 new panel and horizon combinations could reach 30 observations. All share one origin, so acceptance across independent origins is impossible.","בודק בלתי תלוי צריך לאמת את הדוחות המקוריים הראשונים לכל החברות, המועדים, השליטה, המטבע, היקף הדיווח והרציפות. השוואה חסרה או לא פתורה נשארת ללא ציון. אין החלפות או מעקב אוטומטי. רק 19 מתוך 127 צירופי קבוצה ותקופה יכולים להגיע ל־30 תצפיות. לכולם מועד תחזית יחיד ולכן אינם יכולים לעמוד בדרישה למועדים בלתי תלויים.")));
}
function pendingRecord(r){
  const guidance=r.midpoint_m?D.guidance[r.cik]:null;
  const method=r.primary_method|| (r.third?"third":"v6");
  const first=r.midpoint_m?b("USD "+fmt(r.midpoint_m,2)+" × 10⁶"):direction(r.primary||r[method]);
  const members=[r.cik,...ids(r.peers),...ids(r.alternate)];
  const label=r.cohort?cohortNames()[r.cohort]:oldPanels()[r.panel];
  return fold("f"+r.panel+r.cik,row(b(r.name),waveLabel(r),periodName(r.horizon),first),
    note(label+" · "+b("CIK "+r.cik)+(r.sic?" · "+b("SIC "+r.sic):"")+" · "+status(r.screen))+
    (r.start?line(t("Target period","תקופת היעד"),b(r.start+" – "+r.end)):"")+
    (guidance?line(t("Target period","תקופת היעד"),date(guidance.start)+" – "+(guidance.end?date(guidance.end):t("Q1 FY2027 · extra week, end unconfirmed","רבעון 1 בשנת הכספים 2027 · שבוע נוסף, הסיום טרם אומת")))+
      line(t("Sales range · USD millions","טווח מכירות · מיליוני דולר"),b(fmt(guidance.low)+" – "+fmt(guidance.high)))+
      links([fileLink(guidance.url,t("Management announcement","הודעת ההנהלה")+" · "+date(guidance.date))]):"")+
    (r.announcement?line(t("First announcement by","הודעה ראשונה עד"),b(r.announcement)):"")+
    line(t("Filing deadline","מועד דיווח אחרון"),b(r.deadline))+
    (r.midpoint_m?line(t("Management midpoint · USD millions","אמצע טווח ההנהלה · מיליוני דולר"),num(r.midpoint_m,2)):
      line((r.cohort?t("Primary","ראשית"):t("Earlier forecast","תחזית קודמת"))+" · "+model(method),first)+
      (r.cohort?line(t("Reference","בסיס")+" · "+model(r.benchmark_method),direction(r.benchmark)):""))+
    (r.alternate?line(t("Alternate","חלופה"),groupNames(r.alternate)):"")+
    (r.peers?line(t("Original peers","השוואה מקורית"),groupNames(r.peers)):"")+
    (r.cohort?line(t("Panel identifier","מזהה קבוצה"),b(r.panel)):"")+
    split(h3(t("Member checks","בדיקות חברי הקבוצה"))+tests(r.checks),
      (r.midpoint_m?"":h3(t("Recorded comparisons","השוואות שנרשמו"))+
        ["third","nine","persistence","v6","second","accel","strict","agreement","neutral","growth","margin","both"].filter(k=>r[k]&&![method,r.benchmark_method].includes(k)).map(k=>line(callName(k),direction(r[k]))).join("")))+
    (r.conditional?h3(t("Conditional research rules","כללי מחקר מותנים"))+[t("Evidence","ראיות"),t("Support","תמיכה"),t("Both","שתיהן")].map((k,i)=>line(k,r.conditional[i]?t("Retain","לשמור"):t("Withhold","להימנע"))).join(""):"")+
    D.relationships.filter(x=>x.target===r.cik&&members.includes(x.member)&&members.includes(x.other)).map(x=>tip(tr(x))).join("")+
    
    h3(t("Reference filings","דוחות ייחוס"))+
    members.map(k=>{
      const c=D.companies[k],m=r.cohort?D.members[k]:null;
      return h3(firm(k)+" · "+ref(k))+noteText(c)+(D.post[k]?tip(noteText(D.post[k])):"")+
        links([fileLink(c.url,b(c.end)),...(m?[fileLink(m.annual_url!==c.url?m.annual_url:"",t("Annual","שנתי")),fileLink(m.q2_url,t("Q2","רבעון 2")),fileLink(m.q3_url!==c.url?m.q3_url:"",t("Q3","רבעון 3"))]:[]),q13(k),financeLink(k),peerLink(k)]);
    }).join(""));
}
function pending(){
  const isNew=r=>S.wave==="all"||((S.wave==="new")===!!r.cohort);
  const isPeriod=r=>S.period==="all"||r.horizon===S.period;
  const frames=allPlus(options(unique(pendingRows.filter(r=>isNew(r)&&isPeriod(r)).map(r=>r.panel)),panelLabel));
  if(!Object.hasOwn(frames,S.panel))S.panel="all";
  return lead(t("All 2,111 original forecasts await results. The indicator study leaves every call, comparison group and deadline intact. Across the two registrations there are 755 targets or grading peers plus 29 alternates. Of 202 groups in Cycle 12, 64 use entirely new companies. The other 138 extend earlier groups to different periods.","כל 2,111 התחזיות המקוריות ממתינות לתוצאות. מחקר המדדים משאיר את התחזיות, קבוצות ההשוואה והמועדים ללא שינוי. בשני הרישומים יחד יש 755 חברות יעד או השוואה ועוד 29 חלופות. מתוך 202 קבוצות במחזור 12, 64 מבוססות על חברות חדשות בלבד. 138 הנותרות מרחיבות קבוצות קודמות לתקופות נוספות."))+
    stats([[num(409),t("Earlier calls","תחזיות קודמות")],[num(1702),t("Cycle 12","מחזור 12")],[num(1325),t("Cycle 12 · fully future","מחזור 12 · עתידיות במלואן")],[num(377),t("Cycle 12 · already underway","מחזור 12 · התקופה החלה")]])+
    note(t("Among the 1,702 forecasts in Cycle 12, 1,306 pass the evidence screen, 1,319 pass the separate support test and 990 pass both. These conditional rules add no forecasts and have no measured accuracy yet.","מתוך 1,702 התחזיות ממחזור 12, 1,306 עוברות את בדיקת הראיות, 1,319 עוברות את בדיקת התמיכה הנפרדת ו־990 עוברות את שתיהן. הכללים המותנים אינם מוסיפים תחזיות וטרם נמדד הדיוק שלהם."))+
    tip(t("At most 242 observations can avoid reusing a company. Shared reporting dates and ownership may reduce independence further. No prospective accuracy is available.","לכל היותר 242 תצפיות יכולות להימנע משימוש חוזר באותה חברה. מועדי דיווח משותפים וקשרי בעלות עלולים לצמצם עוד את העצמאות. עדיין אין מדידת דיוק על תוצאות חדשות."))+
    note(t("A check of 149 SEC filing histories for 151 earlier forecasts found no qualifying result. Other reporting windows had yet to open.","בדיקת היסטוריית הדיווח של 149 מנפיקים ברשות ניירות הערך האמריקאית עבור 151 תחזיות קודמות לא העלתה תוצאה כשירה. חלונות הדיווח האחרים טרם נפתחו."))+
    timeline()+
    `<h2 id="ledger" tabindex="-1">${t("Forecast register","מרשם התחזיות")}</h2>`+
    note(t("Search targets, peers and alternates. The panel codes identify the original registrations. Evidence flags describe the reference filings, which can differ from the original prediction inputs.","אפשר לחפש חברות יעד, חברות השוואה וחלופות. קודי הקבוצות מזהים את הרישומים המקוריים. ההתרעות מתארות את דוחות הייחוס שעשויים להיות שונים מנתוני התחזית המקוריים."))+
    filters(select("wave",t("Registration","רישום"),allPlus({old:t("Earlier","קודם"),new:t("Cycle 12","מחזור 12")})),select("period",t("Period","תקופה"),allPlus(options(unique(pendingRows.map(r=>r.horizon)),periodName))),select("panel",t("Panel","קבוצה"),frames),select("screen",t("Screen","בדיקה"),allPlus(statuses())),search("open"),reset("open"))+
    list("open",()=>pendingRows.filter(r=>isNew(r)&&isPeriod(r)&&(S.panel==="all"||S.panel===r.panel)&&(S.screen==="all"||S.screen===r.screen)&&
      match("open",r.name,r.sic,r.cik,r.peers,r.alternate,...[r.cik,...ids(r.peers),...ids(r.alternate)].map(k=>D.companies[k].name))),pendingRecord);
}
