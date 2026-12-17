function sharedCases(){
  const title=t("Neither change improved accuracy on the same cases","בשני הטווחים לא נמצא שיפור כשהשיטות נבדקו על אותם מקרים");
  const columns=[t("Forecast and reference","תחזית ושיטת בסיס"),t("Unchanged","ללא שינוי"),
    t("Group profit where available","רווח מאוחד כשזמין"),t("Peers by business description","עמיתות לפי תיאור הפעילות"),
    t("Both changes","שני השינויים")];
  const rows=[["annual",t("Current year · annual v6","השנה השוטפת · גרסה 6 שנתית")],
    ["q1",t("Next Q1 · repeat Q3","רבעון ראשון עוקב · חזרה על הרבעון השלישי")]].map(([key,label])=>{
    const group=data.common[key];
    return {cells:[label,...group.hits.map((hits,i)=>i===0?"<strong>"+pair(hits,group.n)+"</strong>":pair(hits,group.n))]};
  });
  return '<section>'+heading(title)+note(t(
    "Each row counts correct forecasts on known US outcomes where all four methods issued a forecast. The original peers determine the outcome throughout. The Accuracy section compares each method with its reference separately, so sample sizes may differ.",
    "בכל שורה נספרות התחזיות הנכונות מתוך התוצאות הידועות בארה״ב שבהן כל ארבע השיטות נתנו תחזית. התוצאה נקבעת תמיד לפי חברות ההשוואה המקוריות. בפרק הדיוק כל שיטה נבדקת בנפרד מול הבסיס ולכן גודל המדגם עשוי להשתנות."))+
    table(title,columns,rows)+'</section>';
}
function limitsOnReuse(){
  const limit=key=>pair(data.reuse[key].maximum,data.reuse[key].total);
  return flag(t("No prospective outcomes have been verified. Across years, the largest subsets using each company only once are ",
      "עדיין אין תוצאות מאומתות לתחזיות שנרשמו מראש. כשכל חברה משתתפת פעם אחת בלבד בכל שנות הבדיקה, מספר ההשוואות המרבי הוא ")+
    limit("foreign")+t(" for foreign annual reports and "," בדוחות השנתיים של חברות זרות ו־")+
    limit("standalone")+t(" for the separate Q2 to Q3 test. Even distinct firms can share economic shocks. The target of 500 independent comparisons remains unmet.",
      " בבדיקה הנפרדת מהרבעון השני לשלישי. גם חברות שונות עלולות להיחשף לאותם זעזועים כלכליים. היעד של 500 השוואות בלתי תלויות טרם הושג."));
}
function overview(){
  const earlier=data.foreign.filter(r=>r.y==="2024"&&r.actual);
  const hits=key=>earlier.filter(r=>r[key]===r.actual).length;
  const count=earlier.filter(r=>r.persistence!==r.normalized).length;
  const title=t("Research priorities","סדר העדיפויות למחקר");
  const rated=(n,k)=>k==="evidence"||k==="risk"?[null,t("Low","נמוך"),t("Medium","בינוני"),t("High","גבוה")][n]:
    [null,t("Low","נמוכה"),t("Medium","בינונית"),t("High","גבוהה")][n];
  const labels=[t("Rank and recommendation","דירוג והמלצה"),t("Expected benefit","תועלת צפויה"),
    t("Evidence strength","חוזק הראיות"),t("Complexity","מורכבות"),t("Financial risk","סיכון פיננסי")];
  const ranked=table(title,labels,data.recommendations.map((r,i)=>({
    cells:[b(i+1)+" · "+tr(r),...["benefit","evidence","cost","risk"].map(k=>rated(r[k],k))]})));
  const tests=t("The latest international sample","המדגם הבין־לאומי האחרון");
  const summary=t("The financial statements show why a comparison can mislead. Changing the profit figure alone rarely changed the direction. Keep the annual model in place and measure quarterly forecasts separately as original results arrive.",
    "הדוחות מראים מתי השוואה עלולה להטעות. שינוי בסיס הרווח לבדו שינה את כיוון התחזית רק לעיתים רחוקות. מומלץ להשאיר את המודל השנתי ולבדוק את התחזיות הרבעוניות בנפרד עם פרסום הדוחות המקוריים.");
  const diagnostic=t("In the 2024 group, using consolidated profit where available changed "+count+" of "+earlier.length+" graded calls. All three changes involve the same three shipping companies. One fewer forecast was correct. The outcome still uses the original peers and the earnings attributed to owners.",
    "בקבוצת 2024, שימוש ברווח מאוחד כשנתון זה היה זמין שינה "+count+" מתוך "+earlier.length+" תחזיות עם תוצאות. שלושת השינויים נוגעים לאותן שלוש חברות ספנות. מספר ההצלחות ירד באחת. התוצאה עדיין מבוססת על החברות המקוריות ועל הרווח המיוחס לבעלים.");
  const issue=t("Of 77 previously registered groups, 46 showed a difference between parent and consolidated earnings. Only one Q3 direction changed under the partial adjustment. Just five groups had explicit consolidated profit for all three members.",
    "ב־46 מתוך 77 הקבוצות שנרשמו בסבב הקודם נמצא פער בין הרווח המיוחס לחברה האם לרווח המאוחד. ההתאמה החלקית שינתה רק תחזית אחת לפי הרבעון השלישי. רק בחמש קבוצות היה רווח מאוחד מפורש לכל שלוש החברות.");
  const auditLink='<button data-audit="0002065708">'+t("See the Andersen example","לדוגמה של אנדרסן")+'</button>';
  const bars=table(tests,[t("Method","שיטה"),t("Correct","נכונות"),t("Accuracy","דיוק")],
    [["persistence",t("Repeat prior year","חזרה על השנה הקודמת")],["normalized",t("Partial adjustment","התאמה חלקית")],["neutral",t("Always neutral","תמיד ניטרלי")]].map(
      ([id,label])=>({cells:[label,pair(hits(id),earlier.length),bar(hits(id)/earlier.length)],cls:id==="persistence"?"chosen":""})));
  html("content",intro(summary)+'<div class="summary">'+
    stat(pair(data.foreign.filter(r=>r.actual).length,data.foreign.length),t("International historical outcomes","תוצאות עבר במדגם הבין־לאומי"),"international")+
    stat(num(auditRows.length),t("Groups audited","קבוצות שנבדקו"),"audit")+
    stat(num(outstanding.length),t("Pending forecasts","תחזיות פתוחות"),"forecasts")+
    stat(num(data.simulations),t("Arithmetic checks in simulations","בדיקות חישוב בהדמיות"))+'</div>'+
    limitsOnReuse()+sharedCases()+
    '<section class="split"><div>'+heading(tests)+note(diagnostic)+bars+
    '<p class="note"><a href="#results">'+t("Compare all methods by sample","להשוואת כל השיטות לפי מדגם")+'</a></p></div>'+
    '<div>'+heading(t("When does accounting change the call?","מתי הבסיס החשבונאי משנה את התחזית?"))+
    '<p>'+issue+'</p><p>'+t("At Andersen, a consolidated gain became a loss for the parent after allocation to other owners. Substituting group profit moves the call from negative to neutral. The registered call stays negative.",
      "באנדרסן, אחרי ייחוס הרווח לבעלים האחרים נותר לחברה האם הפסד למרות הרווח המאוחד. שימוש ברווח המאוחד מעביר את הכיוון משלילי לניטרלי. התחזית המקורית נשארת שלילית.")+'</p><p>'+auditLink+'</p></div></section>'+
    '<section>'+heading(t("What agreement leaves out","מה המחיר של דרישה להסכמה"))+
    '<p>'+t("On known following-Q1 outcomes, repeating Q3 matched 458 of 744. Requiring both earlier comparisons to agree retained 191 hits out of 296 graded calls. Withholding the rest avoided 24 severe reversals but also left 267 correct calls unused.",
      "בתוצאות הידועות לרבעון הראשון העוקב, חזרה על הרבעון השלישי הצליחה ב־458 מתוך 744 מקרים. דרישה ששתי ההשוואות האחרות יסכימו השאירה 191 הצלחות מתוך 296 תחזיות עם תוצאות. ההימנעות מיתר התחזיות חסכה 24 היפוכים חמורים, אך גם ויתרה על 267 תחזיות נכונות.")+'</p>'+
    '<p>'+t("For the calendar year already ending, nine months of reported performance are part of the result itself. Its accuracy cannot establish predictive power for a future quarter.",
      "כאשר אומדים את השנה שעומדת להסתיים, ביצועי תשעת החודשים שכבר דווחו כלולים בתוצאה עצמה. הדיוק באומדן הזה אינו מעיד על יכולת חיזוי לרבעון עתידי.")+'</p>'+
    '<p><a id="agreement" href="#confidence">'+t("Check the three agreement levels","לבדיקת שלוש רמות ההסכמה")+'</a></p></section>'+
    '<section>'+heading(title)+note(t("The order reflects research judgment. Benefit, evidence, complexity and financial risk are qualitative assessments. They are separate from the model’s scores.",
      "סדר העדיפויות משקף שיקול דעת מחקרי. הערכות התועלת, חוזק הראיות, המורכבות והסיכון הפיננסי הן איכותניות ונפרדות מציוני המודל."))+ranked+'</section>'+
    '<section>'+heading(t("Findings and limits","ממצאים ומגבלות"))+data.notes.filter(v=>!v[0].startsWith("The known Q1 replay")).map(v=>'<p>'+tr(v)+'</p>').join("")+'</section>');
  el("agreement").onclick=()=>{state.confSet="q1"};
  el("content").querySelector("[data-audit]").onclick=e=>openAudit(e.currentTarget.dataset.audit);
}
function stories(){
  const sec=(path,title)=>href("https://www.sec.gov/Archives/edgar/data/"+path,title);
  const prior=t("Before forecast","לפני התחזית"),settled=t("Result","תוצאה");
  const card=(title,summary,body,urls)=>'<div class="card"><h2>'+title+'</h2><p><strong>'+summary+'</strong></p><p>'+body+'</p>'+links(urls)+'</div>';
  const acquisition=card(t("Vulcan Materials · acquisition","וולקן מטיריאלס · רכישה"),
    t("Negative forecast, positive Q1 2022 result.","תחזית שלילית ותוצאה חיובית ברבעון הראשון של 2022."),
    t("The purchase of U.S. Concrete was known, but the input quarter included only part of its sales. Q1 revenue of $1,540.7 million grew 44.22% from the reported base of $1,068.3 million. Against the $1,345.5 million pro forma base in the later report, growth would be 14.51%, below the peer median of 22.16%. The later comparator cannot enter the forecast.",
      "הרכישה של יו־אס קונקריט הייתה ידועה, אך רבעון הבסיס כלל רק חלק ממכירותיה. ההכנסות ברבעון הראשון היו 1,540.7 מיליון דולר, עלייה של 44.22% לעומת 1,068.3 מיליון דולר שדווחו. לפי נתוני הפרופורמה בדוח המאוחר, בסיס של 1,345.5 מיליון דולר משקף צמיחה של 14.51%, פחות מחציון העמיתות שעמד על 22.16%. אין להשתמש בנתון המאוחר בתחזית."),
    [sec("1396009/000139600921000050/vmc-20210930x10q.htm",prior),sec("1396009/000139600922000017/vmc-20220331x10q.htm",settled)]);
  const pricing=card(t("Albemarle · pricing exposure","אלבמארל · חשיפה לשינויי מחיר"),
    t("Positive forecast, negative Q1 2024 result.","תחזית חיובית ותוצאה שלילית ברבעון הראשון של 2024."),
    t("The earlier filing described variable and index-based contracts. Energy storage volume added $598.8 million, while prices and product mix cost about $1.7 billion. Repeating the previous quarter missed that imbalance. A common industry code cannot capture the timing of price resets.",
      "הדוח הקודם תיאר חוזים במחיר משתנה וחוזים צמודי מדד. בתחום אגירת האנרגיה תרם נפח המכירות 598.8 מיליון דולר, אך המחיר ותמהיל המוצרים גרעו כ־1.7 מיליארד דולר. חזרה על הרבעון הקודם החמיצה את הפער. קוד ענפי משותף אינו משקף את מועדי עדכון המחירים."),
    [sec("915913/000091591323000180/alb-20230930.htm",prior),sec("915913/000091591324000100/alb-20240331.htm",settled)]);
  const discontinued=card(t("Callaway · discontinued operations","קלאוויי · פעילות שהופסקה"),
    t("Negative forecast, positive Q1 2026 result.","תחזית שלילית ותוצאה חיובית ברבעון הראשון של 2026."),
    t("The Topgolf agreement preceded the forecast. The later report put Topgolf and Jack Wolfskin into discontinued operations. Sales of $687.5 million versus a comparable $629.6 million mean 9.20% growth. The original $1,092.3 million included different businesses and would imply a misleading 37.06% decline.",
      "ההסכם למכירת טופגולף קדם לתחזית. הדוח המאוחר סיווג את טופגולף ואת ג׳ק וולפסקין כפעילות שהופסקה. מכירות של 687.5 מיליון דולר לעומת 629.6 מיליון דולר בבסיס אחיד משקפות צמיחה של 9.20%. הנתון המקורי של 1,092.3 מיליון דולר כלל פעילויות אחרות והיה מצביע בטעות על ירידה של 37.06%."),
    [sec("837465/000119312525286175/d55238d8k.htm",prior),sec("837465/000083746525000049/modg-20250331.htm",t("Earlier sales","מכירות קודמות")),sec("837465/000083746526000017/modg-20260331.htm",settled)]);
  const peer=data.new.find(r=>r.review.includes("alternate_scope"));
  const fourth=peer?.members.find(r=>r.role==="alternate");
  const mismatch=peer&&fourth?card(t("Peer selection · a warning","בחירת חברות השוואה · סימן אזהרה"),
    t("An open forecast can reveal a bad comparison before an outcome exists.","גם לפני פרסום התוצאה אפשר לזהות השוואה בעייתית."),
    t("The capital-intensity test for ","בדיקת עצימות ההון עבור ")+name(peer.name)+
    t(" selected "," בחרה בחברת ")+name(fourth.name)+t(", an aircraft charter business, for a medical-device comparison. The asset ratio misses the difference in customers, operations and sales contracts. The original outcome peers stay fixed.",
      ", שעוסקת בטיסות שכר, להשוואה בתחום הציוד הרפואי. יחס הנכסים מחמיץ הבדלים בלקוחות, בפעילות ובחוזי המכירה. חברות ההשוואה המקוריות לקביעת התוצאה נשארות קבועות."),
    [href(peer.members[0].q3_url,t("Target","חברה נבדקת")),href(fourth.q3_url,t("Alternate","חברה חלופית"))]):"";
  return '<div class="split">'+acquisition+pricing+discontinued+mismatch+'</div>';
}
function reading(){
  const explanations=[
    [t("Which result counts?","מהי התוצאה שנבדקת?"),
     t("For a company and the original peers, calculate sales growth from the same period a year earlier and net income divided by sales. Subtract each peer median. A positive result needs both gaps above 1 and 0.5 percentage points respectively. A negative result needs both below −1 and −0.5. Other complete results are neutral. Missing evidence leaves the case ungraded.",
       "מחשבים לכל חברה צמיחה במכירות לעומת התקופה המקבילה ורווח נקי ביחס למכירות. מפחיתים מכל מדד את חציון חברות ההשוואה המקוריות. לתוצאה חיובית דרושים פערים מעל 1 ומעל 0.5 נקודות אחוז בהתאמה. לתוצאה שלילית שני הפערים צריכים להיות מתחת למינוס 1 ולמינוס 0.5 בהתאמה. כל תוצאה מלאה אחרת היא ניטרלית. אם חסרים נתונים אין תוצאה להערכה.")],
    [t("What does annual v6 measure?","מה מודדת גרסה 6 השנתית?"),
     t("Annual v6 combines seven relative financial measures. All 45 weight units are required. Scores below 35 give negative, 65 and above positive, and the rest neutral. The scale describes relative strength. The 30 eligible live observations, 75% accuracy and 75% lower limit on a 95% Wilson interval remain unchanged. This study adds no live observations.",
       "גרסה 6 משלבת שבעה מדדים פיננסיים יחסיים ונדרשות כל 45 יחידות המשקל. ציון מתחת ל־35 נותן כיוון שלילי, מ־65 ומעלה חיובי וביתר המקרים ניטרלי. הסולם מבטא חוסן יחסי. תנאי האימות נשארו 30 תצפיות כשירות בפועל, דיוק של 75% וגבול תחתון של 75% ברווח סמך וילסון של 95%. המחקר אינו מוסיף תצפיות לאימות זה.")],
    [t("When should a forecast be withheld?","מתי כדאי להימנע מחיזוי?"),
     t("Insufficient required inputs or unsuitable peers block a supported call. An unresolved change of control, restatement, disposal or conflicting period needs a filing review. Disagreement between admissible indicators calls for caution. Track coverage, missed correct calls and reversals separately before adopting a new policy. Neutral is a prediction.",
       "כשחסרים נתונים הכרחיים או שאין חברות מתאימות להשוואה, אין בסיס לתחזית. שינוי שליטה, תיקון דוחות, מכירת פעילות או אי־התאמה בתקופות שלא יושבו מחייבים בדיקת דוחות. אי־הסכמה בין מדדים תקינים מחייבת זהירות. יש לעקוב בנפרד אחר הכיסוי, ההצלחות שהוחמצו והיפוכי הכיוון לפני אימוץ כלל חדש. גם כיוון ניטרלי נחשב לתחזית.")],
    [t("How should evidence quality be read?","איך לפרש את איכות הנתונים?"),
     t("A separate count of four checks covers sales bases of at least $1 million, consistency of comparative sales, explicit consolidated earnings and reported operating cash flow with income. It measures the evidence available for these checks only. Even consistent totals can conceal a correction. Confidence measures agreement and needs an independent check against outcomes.",
       "מדד נפרד סופר ארבע בדיקות של בסיסי מכירות בסך מיליון דולר לפחות, עקביות נתוני ההשוואה, רווח מאוחד מפורש ותזרים מדווח מפעילות שוטפת לצד רווח. הוא מעיד רק על המידע הזמין לבדיקות אלה. גם התאמה מלאה בין הסכומים עשויה להסתיר תיקון. רמת הביטחון מודדת הסכמה ודורשת בדיקה עצמאית מול התוצאות.")],
    [t("Which shortcuts were rejected?","אילו קיצורי דרך נפסלו?"),
     t("Do not infer organic sales from acquisition payments, remove expenses automatically, substitute later revisions, choose outcome peers after seeing results or treat a matching industry code as proof of independence. A different predictive peer cannot redefine success. The earlier cash and margin checks, quarterly additions and acceleration lack consistent support on independent outcomes.",
       "אין להסיק מכירות אורגניות מתשלומי רכישה, להסיר הוצאות אוטומטית, להחליף נתונים בתיקונים מאוחרים או לבחור חברות השוואה לפי התוצאות. קוד ענפי זהה אינו מבטיח עצמאות. החלפת עמיתה לצורך החיזוי אינה משנה את הגדרת ההצלחה. בדיקות התזרים והרווחיות, התוספות הרבעוניות ומדד ההאצה לא זכו לתמיכה עקבית בתוצאות בלתי תלויות.")],
    [t("What did the simulations check?","מה נבדק בהדמיות?"),
     t("The "+format(data.simulations)+" profiles vary sales scale, extreme growth and losses, noncontrolling interests, transactions and leverage. They check arithmetic boundaries and missing fields. They supply no accuracy observations, loss frequencies or economic probabilities.",
       format(data.simulations)+" התרחישים כוללים היקפי מכירות שונים, צמיחה והפסדים קיצוניים, זכויות מיעוט, עסקאות ומינוף. הם בוחנים את גבולות החישוב ואת הטיפול בחוסרים. הם אינם מספקים תצפיות לדיוק התחזית או אומדן של שכיחות ההפסד.")]];
  html("content",intro(t("Three known reversals illustrate different failure modes. These examples were selected after grading. The fourth comparison is still open. None changes a forecast or a grade.",
    "שלושה היפוכי כיוון ידועים ממחישים סיבות שונות לטעויות. הדוגמאות נבחרו אחרי בדיקת התוצאות. ההשוואה הרביעית עדיין פתוחה. התחזיות והתוצאות נשארות ללא שינוי."))+
    stories()+'<section>'+heading(t("Kodiak · a reporting error","קודיאק · שגיאה בדיווח"))+evidenceAlert(sample("q2011"))+'</section>'+
    '<section>'+heading(t("Definitions and limits","הגדרות ומגבלות"))+
    explanations.map(([title,text],i)=>fold("def-"+i,title,"<p>"+text+"</p>")).join("")+'</section>'+
    '<section>'+heading(t("Primary sources and research","מקורות ראשוניים ומחקרים"))+
    note(t("Each company record also links to its filing or original SEC accession. External links need internet access.",
      "לכל רשומת חברה מצורף גם קישור לדוח או לתיק הדיווח המקורי ברשות ניירות הערך האמריקאית. לפתיחת קישורים חיצוניים נדרש חיבור לאינטרנט."))+
    '<ul class="sources">'+data.sources.map(s=>'<li>'+href(s.url,tr(s))+'</li>').join("")+'</ul></section>');
}
