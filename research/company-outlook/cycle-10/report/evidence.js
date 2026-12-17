function connected(rows){
  const chain=new Map();
  function first(cik){
    if(!chain.has(cik))chain.set(cik,cik);
    if(chain.get(cik)!==cik)chain.set(cik,first(chain.get(cik)));
    return chain.get(cik);
  }
  for(const r of rows)for(const peer of r.peers)chain.set(first(peer),first(r.cik));
  return new Set(rows.map(r=>first(r.cik))).size;
}
function precision(){
  const names=labels(), k=state.test;
  set("precisionIntro",t("Compare two methods on the same historical cases. Select a full sample here. Company, industry and year filters on the results page do not apply.",
    "ההשוואה בין שתי השיטות נעשית על אותם מקרים היסטוריים. כאן בוחרים מדגם מלא. מסנני החברה, הענף והשנה מעמוד התוצאות אינם חלים כאן."));
  fill("group",t("Full sample","מדגם מלא"),samples());
  fill("test",t("Quarterly method","שיטה רבעונית"),variants.map(m=>[m,names[m]]));
  const group=archive.filter(r=>r.sample===state.group);
  const valid=baseline.filter(m=>group.some(r=>graded(r,k)&&graded(r,m)));
  if(!valid.includes(state.reference))state.reference=valid[0]||"";
  const ref=state.reference;
  fill("reference",t("Reference","שיטת השוואה"),valid.length?valid.map(m=>[m,names[m]]):[["",missing()]]);
  el("reference").disabled=!valid.length;
  const rows=group.filter(r=>graded(r,k)&&graded(r,ref));
  const record=study.contrasts.find(c=>c.sample===state.group&&c.model===k&&c.reference===ref);
  const n=rows.length;
  const winning=rows.filter(r=>r.actual===r.calls[k]&&r.actual!==r.calls[ref]).length;
  const losing=rows.filter(r=>r.actual!==r.calls[k]&&r.actual===r.calls[ref]).length;
  const gain=(winning-losing)/n;
  if(n) html("paired",`<div class="recap"><div>${t("Accuracy difference","הפרש הדיוק")} <strong>${b(sign(gain*100))} ${t("percentage points","נקודות אחוז")}</strong>
    <br>${names[k]} ${b(hits(rows,k)+" / "+n)} · ${names[ref]} ${b(hits(rows,ref)+" / "+n)}</div>
    <div>${t(`The quarterly method corrected ${winning} errors and lost ${losing} correct calls.`,`השיטה הרבעונית תיקנה ${winning} טעויות ואיבדה ${losing} תחזיות נכונות.`)}
    ${t("Positive differences favor the quarterly method.","הפרש חיובי משמעו יתרון לשיטה הרבעונית.")}</div></div>`);
  else set("paired",t("No usable paired results. Try a different sample or method.","אין תוצאות משותפות זמינות. אפשר לבחור מדגם או שיטה אחרים."));
  el("interval").hidden=!(record&&n);
  const caution=t("95% paired intervals use 5,000 resamples of whole groups for each row. An interval spanning zero leaves the direction of the difference uncertain. Fewer than two groups cannot support an interval. Shared peers connect groups across years. These separate checks cannot remove all dependence or account for every comparison.",
    "רווחי הסמך של 95% מבוססים על 5,000 דגימות חוזרות של קבוצות שלמות בכל שורה. כשהרווח כולל אפס אין ודאות לגבי כיוון ההפרש. נדרשות לפחות שתי קבוצות לרווח סמך. חברות השוואה משותפות מקשרות בין קבוצות גם לאורך השנים. הבדיקות הנפרדות אינן מבטלות את כל התלות ואינן מתקנות לריבוי השוואות.");
  if(!record||!n){
    set("caveats",n?t("No interval was recorded for this comparison.","אין רווח סמך להשוואה זו."):"");
    return;
  }
  set("caveats",caution);
  const size=attr=>new Set(rows.map(r=>r[attr])).size;
  const units=[["issuer",t("Target company","חברה נבדקת"),size("cik")],
    ["linked",t("Shared companies","חברות משותפות"),connected(rows)],
    ["sic",t("Industry","ענף"),size("sic")],["year",t("Forecast year","שנת התחזית"),size("year")]];
  const limit=5*Math.max(1,Math.ceil(Math.max(Math.abs(gain),...units.flatMap(([key])=>
    [Math.abs(record[key+"_low"]||0),Math.abs(record[key+"_high"]||0)]))*20));
  const pos=v=>50+50*v*100/limit;
  const axis=`<div class="ticks" aria-hidden="true"><span>−${limit}</span><b>0</b><span>+${limit}</span></div>`;
  const unit=t("Percentage points","נקודות אחוז");
  const headers=[t("Grouped by","קיבוץ לפי"),t("Groups","קבוצות"),unit+axis,t("95% interval","רווח סמך של 95%")];
  html("interval",table(t("Paired differences in accuracy","הפרשי דיוק בהשוואה זוגית"),headers,
    units.map(([key,label,total])=>{
      const a=record[key+"_low"], z=record[key+"_high"], shown=Number.isFinite(a)&&Number.isFinite(z);
      const drawing=shown?axis+`<div class="range" aria-hidden="true"><i style="left:${pos(a)}%;width:${pos(z)-pos(a)}%"></i><b style="left:${pos(gain)}%"></b></div>`:missing();
      return `<tr><th scope="row">${label}</th>${cell(headers[1],count(total))}${cell(unit,drawing)}
        ${cell(headers[3],shown?b("["+sign(100*a)+", "+sign(100*z)+"]"):missing())}</tr>`;
    })));
}
function planning(){
  const max=Math.max(...study.power.map(i=>i.n));
  const title=t("How large should the sample be?","מהו גודל המדגם הדרוש?");
  const heads=[t("Gain to detect","שיפור שרוצים לזהות"),t("Exactly one method correct","רק שיטה אחת נכונה"),t("Independent paired observations","תצפיות מזווגות בלתי תלויות")];
  const ordered=[...study.power].sort((a,b)=>a.gain-b.gain||a.discordance-b.discordance);
  html("planning",`<h2>${title}</h2><p>${t("These planning estimates assume 80% power and a two-sided 5% test. The required sample grows when more pairs split between a hit and a miss. A pair means both methods judged against the same company and result.",
    "האומדנים לתכנון המחקר מניחים עוצמה של 80% ומבחן דו־צדדי ברמת מובהקות של 5%. ככל ששכיחים יותר המקרים שבהם שיטה אחת צודקת והשנייה טועה, נדרש מדגם גדול יותר. כל זוג הוא שתי תחזיות שנבדקות מול אותה חברה ואותה תוצאה.")}</p>
    <div id="power" class="panel collapse">${table(title,heads,ordered.map(r=>
      `<tr><th scope="row">${b(sign(100*r.gain))} ${t("points","נקודות אחוז")}</th>${cell(heads[1],pct(r.discordance))}
        ${cell(heads[2],bar(r.n/max,count(r.n)),"barcell")}</tr>`))}</div>
    <p class="note">${t(`Bars range from zero to ${max} independent observations. These are hypothetical requirements. Repeated firms, related issuers and shared economic periods can increase them. The new groups cover only one quarter.`,
      `העמודות נעות בין אפס ל־${max} תצפיות בלתי תלויות. המספרים הם אומדנים לתכנון בלבד. חברות חוזרות, מנפיקים קשורים ותקופות כלכליות משותפות עשויים להגדיל את המדגם הנדרש. הקבוצות החדשות מתייחסות לרבעון אחד בלבד.`)}
    ${external("https://www.stata.com/manuals/pss-2powerpairedproportions.pdf",t("Paired proportions","השוואת שיעורים מזווגים"))}</p>`);
}
function guidance(preserve=false){
  const companies={4:t("Software","תוכנה"),5:t("Memory and equipment","זיכרון וציוד"),
    6:t("Digital platforms","פלטפורמות דיגיטליות"),7:t("Industrial and automotive chips","שבבים לתעשייה ולרכב")};
  const methods={raw:t("Midpoint","אמצע הטווח"),issuer:t("Own history","היסטוריית החברה"),
    donor:t("Other firms","חברות אחרות")};
  const title=t("Do companies repeat their guidance errors?","האם חברות חוזרות על טעויות בתחזיות שלהן?");
  set("guideHeader",title);
  set("guideNote",t("Known next-quarter sales only. Compare mean absolute percentage errors on identical dates. Lower is better. In three panels, using the other two companies’ errors worked at least as well as the issuer’s own record. Keep the original midpoint as a benchmark.",
    "נתוני מכירות מוכרים לרבעון העוקב בלבד. משווים ממוצעי שגיאה מוחלטת באחוזים באותם מועדים. עדיפה שגיאה קטנה יותר. בשלוש קבוצות השימוש בטעויות של שתי החברות האחרות הניב תוצאה טובה לפחות כמו השימוש בהיסטוריה של החברה. כדאי לשמור על אמצע הטווח המקורי כבסיס להשוואה."));
  const heads=[t("Industry","ענף"),t("Cases","מקרים"),...Object.values(methods)];
  html("guideTable",table(title,heads,Object.entries(companies).map(([k,name])=>{
    const subset=study.guidance.filter(r=>r.cycle===k);
    const values=Object.keys(methods).map(m=>pct(subset.reduce((s,r)=>s+r[m+"_ape"],0)/subset.length/100));
    return dataRow(name,heads,[count(subset.length),...values]);
  })));
  const symbols=[...new Set(study.guidance.map(r=>r.symbol))].sort();
  fill("guide",t("Compare reported sales · USD millions","השוואת מכירות בפועל · מיליוני דולרים"),symbols.map(x=>[x,x]));
  const before=new Set(preserve?[...el("guideList").querySelectorAll("details[open]")].map(d=>d.dataset.id):[]);
  html("guideList",study.guidance.filter(r=>r.symbol===state.guide).map(r=>{
    const label=r.symbol+" · "+r.end;
    const numbers=[quick(methods.raw,b(fmt(r.raw_m))),quick(methods.issuer,b(fmt(r.issuer_m))),
      quick(t("Reported","בפועל"),b(fmt(r.actual_m)))].join("");
    const amounts=Object.entries(methods).map(([k,name])=>row(name,b(fmt(r[k+"_m"]))+pct(r[k+"_ape"]/100))).join("");
    const links=[["original",t("Guidance","תחזית ההנהלה"),"issue"],["announced",t("Results","פרסום התוצאות"),"result"],
      ["report",t("Filing","הדוח המקורי"),"filed"]].map(([k,name,date])=>row(name,external(r[k],b(r[date])))).join("");
    const body=`<div><h3>${t("Estimate and absolute error","אומדן ושגיאה מוחלטת")}</h3>${amounts}
      ${row(t("Reported","בפועל"),b(fmt(r.actual_m)))}</div><div><h3>${companies[r.cycle]}</h3>${links}
      ${r.deduct?external(r.deduct,t("Nine months deducted","דוח תשעת החודשים שנוכו")):""}</div>`;
    return entry(r.symbol+r.end,label,numbers,body,before);
  }).join(""));
}
function stories(){
  const notes=[
    ["Amplify Energy",t("Asset sales weakened the comparison","מכירת נכסים שינתה את בסיס ההשוואה"),
      t("The Q3 report already described divestitures. An improving growth gap moved a negative forecast to neutral. In Q1, reported production fell from 17.9 to 6.4 thousand barrels of oil equivalent per day. Sales fell from $72.05 million to $37.46 million. Both gaps were negative.",
        "בדוח הרבעון השלישי כבר תוארו מכירות נכסים. השיפור בפער הצמיחה הפך תחזית שלילית לניטרלית. ברבעון הראשון ירדה התפוקה המדווחת מ־17.9 ל־6.4 אלפי חביות שווה ערך נפט ביום. המכירות ירדו מ־72.05 ל־37.46 מיליון דולר. שני הפערים היו שליליים."),
      [["https://www.sec.gov/Archives/edgar/data/1533924/000110465925107056/ampy-20250930x10q.htm",t("Q3 report","דוח רבעון 3")],
       ["https://www.sec.gov/Archives/edgar/data/1533924/000110465926058661/ampy-20260331x10q.htm",t("Q1 report","דוח רבעון 1")]],"0001533924"],
    ["Aclaris Therapeutics",t("A small base distorted peer growth","בסיס קטן עיוות את צמיחת החברות להשוואה"),
      t("Peer Cytokinetics reported Q2 sales of $66.769 million against $0.249 million a year earlier, largely from licensing and milestones. The two-peer median growth reached 13,365%. As it fell, the gap improved sharply even though Aclaris Q3 sales shrank 24%. The positive call reversed to negative in Q1.",
        "חברת ההשוואה סייטוקינטיקס דיווחה ברבעון השני על מכירות של 66.769 מיליון דולר לעומת 0.249 מיליון שנה קודם לכן, בעיקר בזכות רישוי ואבני דרך. חציון הצמיחה של שתי החברות הגיע ל־13,365%. ירידתו שיפרה את פער הצמיחה אף שמכירות אקלריס ברבעון השלישי ירדו ב־24%. התחזית הייתה חיובית והתוצאה ברבעון הראשון שלילית."),
      [["https://www.sec.gov/Archives/edgar/data/1061983/000095017025105108/cytk-20250630.htm",t("Peer’s Q2","רבעון 2 בחברת ההשוואה")],
       ["https://www.sec.gov/Archives/edgar/data/1557746/000110465925107788/acrs-20250930x10q.htm",t("Q3 report","דוח רבעון 3")],
       ["https://www.sec.gov/Archives/edgar/data/1557746/000110465926057202/acrs-20260331x10q.htm",t("Q1 report","דוח רבעון 1")]],"0001557746"],
    ["Supernus",t("Acquired sales changed the direction","מכירות שנוספו בעקבות רכישה שינו את הכיוון"),
      t("The Q3 filing disclosed the Sage acquisition. In Q1, $27.643 million of the $57.881 million sales increase came from the acquired collaboration. Supernus lost $2.293 million but still exceeded its peers’ median net margin by 4.78 points. The forecast was negative and the outcome positive.",
        "בדוח הרבעון השלישי דווח על רכישת סייג׳. ברבעון הראשון הגיעו 27.643 מיליון דולר מתוך תוספת של 57.881 מיליון דולר למכירות משיתוף הפעולה שנרכש. החברה הפסידה 2.293 מיליון דולר, אך שיעור הרווח הנקי שלה עדיין היה גבוה מחציון חברות ההשוואה ב־4.78 נקודות אחוז. התחזית הייתה שלילית והתוצאה חיובית."),
      [["https://www.sec.gov/Archives/edgar/data/1356576/000135657625000071/supn-20250930.htm",t("Q3 report","דוח רבעון 3")],
       ["https://www.sec.gov/Archives/edgar/data/1356576/000135657626000022/supn-20260331.htm",t("Q1 report","דוח רבעון 1")]],"0001356576"],
    ["N-able",t("A correction in the comparison period","תיקון בנתוני התקופה המקבילה"),
      t("This peer in a new group revised prior Q3 sales from $131.710 million to $131.058 million. The new panels have 22 groups with at least one changed or unresolved comparison. Some differences reflect rounding. Each needs review before a future result can count.",
        "בדוח של חברת השוואה בקבוצה חדשה תוקנו המכירות ברבעון השלישי של השנה הקודמת מ־131.710 מיליון דולר ל־131.058 מיליון דולר. ב־22 קבוצות חדשות נמצא לפחות שינוי או חוסר בנתוני ההשוואה. חלק מהפערים נובעים מעיגול. יש לבדוק כל מקרה לפני שימוש בתוצאה עתידית."),
      [["https://www.sec.gov/Archives/edgar/data/1834488/000183448826000058/nabl-20260930.htm",t("Quarter to 30/09/2026","רבעון שהסתיים ב־30/09/2026")]]],
    ["Micron",t("An adjustment that overshot","תיקון שהרחיק מהתוצאה"),
      t("Management put quarterly sales at $8,700 million at the midpoint. Applying the company’s previous errors lifted the estimate to $9,157.70 million. Reported sales were $8,709 million. The adjustment increased the absolute error from 0.10% to 5.15%.",
        "אמצע טווח תחזית ההנהלה למכירות הרבעון היה 8,700 מיליון דולר. תיקון לפי טעויות קודמות העלה את התחזית ל־9,157.70 מיליון דולר. המכירות בפועל היו 8,709 מיליון דולר. התיקון הגדיל את השגיאה המוחלטת מ־0.10% ל־5.15%."),
      [["https://www.sec.gov/Archives/edgar/data/723125/000072312524000023/a2024q4ex991-pressrelease.htm",t("Guidance","תחזית ההנהלה")],
       ["https://www.sec.gov/Archives/edgar/data/723125/000072312524000047/mu-20241128.htm",t("Quarter to 28/11/2024","רבעון שהסתיים ב־28/11/2024")]]],
    ["Vulcan Materials",t("Acquired sales and organic growth","מכירות שנרכשו וצמיחה אורגנית"),
      t("In the earlier Q1 study, reported sales grew 44.22% after the purchase of U.S. Concrete. Using the company’s pro forma prior-year base instead gives 14.51% growth and would change the outcome from positive to neutral. The original result stands. A pro forma figure alone cannot isolate organic growth.",
        "בבדיקה קודמת לרבעון הראשון צמחו המכירות המדווחות ב־44.22% לאחר רכישת החברה. לפי בסיס ההשוואה פרופורמה שפרסמה החברה לשנה הקודמת, הצמיחה הייתה 14.51% והכיוון היה משתנה מחיובי לניטרלי. התוצאה המקורית נשמרה. נתוני פרופורמה לבדם אינם מבודדים צמיחה אורגנית."),
      [["https://www.sec.gov/Archives/edgar/data/1396009/000139600922000017/vmc-20220331x10q.htm",t("Quarter to 31/03/2022","רבעון שהסתיים ב־31/03/2022")]]]
  ];
  html("examples",notes.map(([name,title,body,links,id])=>
    `<div class="review"><h2><bdi>${safe(name)}</bdi> · ${title}</h2><p>${body}</p>${links.map(([url,text])=>external(url,text)).join("")}
    ${id?`<button data-issuer="${id}">${t("Inspect forecast","בדיקת התחזית")}</button>`:""}</div>`).join(""));
}
function method(preserve){
  const headings=[
    [t("Which results can count?","אילו תוצאות נכללות?"),
      t("Freeze one company and its peers on 12 December of each historical year. Use the first original US quarterly report for January–March or July–September of the following year. Check the same period a year earlier within the same report. A missing or conflicting value for any member prevents a grade. Never replace a peer or use a later amendment.",
        "ב־12 בדצמבר בכל שנה היסטורית מקבעים חברה וחברות להשוואה. משתמשים בדוח הרבעוני האמריקאי המקורי הראשון של ינואר–מרץ או יולי–ספטמבר בשנה הבאה. בודקים את התקופה המקבילה שנה קודם לכן באותו דוח. נתון חסר או סותר בחברה כלשהי מונע בדיקה. אין להחליף חברה או להשתמש בתיקון מאוחר."),
      t("Early forecasts cover 2012–2019. The final period begins in 2020. New Q1 history tests companies with incomplete annual inputs. The Q3 comparison holds earlier eligible groups fixed through 2024. The familiar Q1 comparison reuses the previous study’s results. Earlier filings and overlapping periods can reveal part of an outcome even without an explicit quarterly amount.",
        "התחזיות המוקדמות הן מהשנים 2012–2019. המדגם הסופי מתחיל בשנת 2020. הבדיקה ההיסטורית החדשה לרבעון הראשון עוסקת בחברות עם נתונים שנתיים חלקיים. בהשוואה לרבעון השלישי נשמרו הקבוצות הקודמות עד שנת 2024. המדגם המוכר של הרבעון הראשון משתמש בתוצאות המחקר הקודם. דוחות קודמים ותקופות חופפות עלולים לחשוף חלק מהתוצאה גם ללא מספר רבעוני מפורש."),
      external("https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets",t("SEC financial statements","דוחות כספיים ברשות האמריקאית"))+
      external("https://www.sec.gov/search-filings/edgar-application-programming-interfaces",t("Filings and reported facts","דיווחים ונתונים כספיים"))],
    [t("How much evidence was previously visible?","כמה מהמידע הופיע בעבר?"),
      t("Of 1,293 final Q1 grades, the original inventory found 1,010 with no explicit quarterly sales or earnings amount for any group member. The financial audit included more evidence and found 1,009. The filter uses this wider check on graded cases. Ungraded cases retain their original flags.",
        "מתוך 1,293 תוצאות ברבעון הראשון במדגם הסופי, לפי הרשימה המקורית ב־1,010 לא הופיעו בעבר נתוני מכירות או רווח רבעוני מפורשים לאף חברה בקבוצה. בבדיקה הכספית המורחבת נותרו 1,009. המסנן משתמש בבדיקה המורחבת במקרים שיש להם תוצאה ובסימון המקורי במקרים האחרים."),
      t("The strict screen covers stored extracts only. After accounting for recoverable amounts and overlapping inputs there, it retained 154 grades from one forecast year. Acceleration got 89 right and Q3 alone got 91. The goal of 500 genuinely unexposed historical evaluations was missed. Even these cases use retrospectively assembled archives.",
        "הסינון המחמיר חל על הקבצים השמורים בלבד. לאחר בדיקה של סכומים שאפשר לשחזר ושל נתוני קלט חופפים בקבצים האלה נותרו 154 תוצאות משנת תחזית אחת. לפי ההאצה היו 89 הצלחות ולפי הרבעון השלישי לבדו 91. היעד של 500 בדיקות היסטוריות ללא חשיפה קודמת לא הושג. גם המקרים האלה מבוססים על ארכיונים שנאספו בדיעבד."),
      t("Recruitment also examined 2026 Q2, Q3 and nine-month data in memory, including applicants left out of the new groups. These values can reveal Q1 by subtraction. The additional check drops every group linked to any of the 1,184 screened issuers. Select “Plus interim checks” on final Q1 to see the 12 remaining calls. Five lack a result. The other seven give both methods five hits and no disagreements. This sensitivity check was added after grading. No original result changed.",
        "בבחירת חברות חדשות נבדקו בזיכרון גם נתוני הרבעון השני, הרבעון השלישי ותשעת החודשים של 2026, לרבות חברות שלא נבחרו. חיסור בין נתוני התקופות עשוי לחשוף את תוצאות הרבעון הראשון. בבדיקה הנוספת הוסרה כל קבוצה הכוללת חברה מבין 1,184 המנפיקים שנבדקו. בוחרים במדגם הסופי של הרבעון הראשון ובמסנן ״כולל בדיקות הביניים״ כדי לראות את 12 התחזיות שנותרו. לחמש מהן אין תוצאה. בשבע האחרות היו חמש הצלחות לכל שיטה ולא היו הבדלים בין התחזיות. בדיקת רגישות זו נוספה לאחר בחינת התוצאות ולא שינתה אף תוצאה מקורית.")],
    [t("How is direction assigned?","איך נקבע הכיוון?"),
      t("Compare year-over-year sales growth and net income as a percentage of sales with their respective peer medians. Positive requires gaps above 1 and 0.5 percentage points. Negative requires both below −1 and −0.5 points. All other complete pairs are neutral. A value within 10⁻¹⁰ point of a boundary counts as equal.",
        "משווים את שיעור הצמיחה במכירות מול התקופה המקבילה ואת שיעור הרווח הנקי מהמכירות לחציונים המתאימים בחברות ההשוואה. כיוון חיובי מתקבל בפערים גדולים מנקודת אחוז ומחצי נקודת אחוז בהתאמה. כיוון שלילי מתקבל כששני הפערים נמוכים ממינוס נקודה וממינוס חצי נקודה בהתאמה. יתר הצמדים המלאים ניטרליים. הפרש של עד 10⁻¹⁰ נקודה מהסף נחשב לשוויון."),
      t("Q3 repeats July–September. Nine months uses January–September. Annual persistence repeats the last full year. Annual v6 scores seven measures out of 45 points. Adding quarterly growth, margin or both raises the denominator to 57, 55 or 67. Scores are scaled to 100. Below 35 is negative, 35 to below 65 neutral and 65 or more positive. Annual v6 is a different-horizon benchmark wherever its data are complete.",
        "שיטת הרבעון השלישי חוזרת על הכיוון ביולי–ספטמבר. תשעה חודשים מבוססים על ינואר–ספטמבר. השיטה השנתית הפשוטה חוזרת על הכיוון בשנה המלאה האחרונה. גרסה 6 השנתית מנקדת שבעה מדדים מתוך 45 נקודות. הוספת צמיחה רבעונית, שיעור רווח נקי או שניהם מעלה את המכנה ל־57, 55 או 67. הציון מומר לסולם של 100. פחות מ־35 הוא שלילי, מ־35 עד פחות מ־65 ניטרלי ו־65 ומעלה חיובי. גרסה 6 היא בסיס להשוואה לטווח אחר כשהנתונים מלאים.")],
    [t("Which signals were tested separately?","אילו מדדים נבדקו בנפרד?"),
      ...variants.map(k=>`<strong>${labels()[k]}.</strong> ${describe(k)}`),
      t("Cash uses operating cash flow less net income divided by sales. Interest coverage divides operating income by positive non-operating interest expense. Both cover nine months. Liquidity uses current assets divided by positive current liabilities on 30 September. A missing input gives no forecast. These tests cannot establish solvency.",
        "מדד התזרים הוא תזרים מפעילות שוטפת בניכוי רווח נקי, חלקי המכירות. כיסוי הריבית הוא הרווח התפעולי חלקי הוצאות ריבית שאינן תפעוליות, כשהן חיוביות. שני המדדים מתייחסים לתשעה חודשים. היחס השוטף הוא נכסים שוטפים חלקי התחייבויות שוטפות חיוביות ב־30 בספטמבר. נתון חסר מונע תחזית. אין בבדיקות אלו כדי לקבוע כושר פירעון."),
      external("https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/company-analysis-forecasting",t("CFA Institute on forecasting","מכון CFA על חיזוי"))],
    [t("Do industry conditions change the result?","האם תנאי הענף משנים את התוצאה?"),
      t("A separate check used the Federal Reserve’s first September production figures available by each December forecast. Among US manufacturers in the final Q1 sample, acceleration matched 144 of 276 results when output had fallen year over year. Q3 alone got 140. With output flat or rising, acceleration got 165 of 323 and Q3 got 175. Six origin years cannot establish a reliable rule.",
        "בדיקה נפרדת השתמשה בפרסום הראשון של הבנק המרכזי האמריקאי על התפוקה בספטמבר שהיה זמין במועד התחזית בדצמבר. בקרב יצרנים בארה״ב במדגם הסופי לרבעון הראשון נרשמו 144 הצלחות מתוך 276 לפי האצה כשהתפוקה ירדה לעומת השנה הקודמת, לעומת 140 לפי הרבעון השלישי לבדו. כשהתפוקה נותרה יציבה או עלתה, היו 165 הצלחות מתוך 323 לפי האצה ו־175 לפי הרבעון השלישי. שש שנות תחזית אינן מספיקות לביסוס כלל אמין."),
      external("https://www.federalreserve.gov/releases/g17/20201016/","16/10/2020")+
      external("https://www.federalreserve.gov/releases/g17/20211018/","18/10/2021")+
      external("https://www.federalreserve.gov/releases/g17/20221018/","18/10/2022")+
      external("https://www.federalreserve.gov/releases/g17/20231017/","17/10/2023")+
      external("https://www.federalreserve.gov/releases/g17/20241017/","17/10/2024")+
      external("https://www.federalreserve.gov/releases/g17/20251203/","03/12/2025")],
    [t("When should the forecast be withheld?","מתי כדאי להימנע מתחזית?"),
      t("One test withholds a forecast when Q3 and nine months disagree. A separate comparability test withholds it for discontinued earnings, acquisition payments or disposal proceeds above 5% of nine-month sales, or inability to reconcile first-half sales plus Q3 to nine months within 0.1% in either year. The absence of a transaction tag cannot exclude an acquisition.",
        "בדיקה אחת נמנעת מתחזית כשיש פער בכיוון בין הרבעון השלישי לתשעת החודשים. בדיקה נפרדת נמנעת מתחזית אם יש רווח או הפסד מפעילות שהופסקה, אם תשלומי רכישה או תקבולי מכירת פעילות עולים על 5% ממכירות תשעת החודשים, או אם אין אפשרות להתאים את מכירות המחצית הראשונה בתוספת הרבעון השלישי למכירות תשעת החודשים בטווח של 0.1% באחת השנים. היעדר סימון עסקה אינו שולל רכישה."),
      t("Neutral still counts as a forecast. Withholding one reduces coverage. Compare both methods on retained cases before interpreting a higher hit rate.",
        "ניטרלי נחשב לתחזית. הימנעות מתחזית מפחיתה את הכיסוי. לפני שמפרשים שיפור בשיעור ההצלחה, יש להשוות את השיטות במקרים שנותרו.")],
    [t("What can guidance explain?","מה אפשר להסיק מתחזיות הנהלה?"),
      t("For the separate sales check, divide the original midpoint by the median of four earlier midpoint-to-result ratios settled before the forecast date. Compare it with the same method using four observations from each of two other companies. Absolute percentage error divides the absolute dollar error by reported sales. The dated sales panels lack a common forecast of net margin and sales across the fixed peers.",
        "בבדיקת המכירות הנפרדת מחלקים את אמצע הטווח המקורי בחציון של ארבעה יחסים קודמים בין אמצע הטווח לתוצאה שפורסמה לפני תאריך התחזית. משווים לשימוש בארבע תצפיות מכל אחת משתי החברות האחרות. השגיאה המוחלטת באחוזים מחושבת מחלוקת הפער המוחלט בדולרים במכירות המדווחות. בקבוצות אלה חסרה תחזית משותפת למכירות ולשיעור רווח נקי אצל כל חברות ההשוואה."),
      external("https://onlinelibrary.wiley.com/doi/full/10.1111/1911-3838.12294",t("Research on management guidance","מחקר על תחזיות הנהלה"))],
    [t("What did the primary test establish?","מה הראתה הבדיקה העיקרית?"),
      t("Acceleration corrected 61 misses and lost 75 correct calls against Q3 alone. Opposite-direction misses rose from 76 to 77. Even if acceleration won all 59 unresolved disagreements, its gain across all 1,753 calls would be 2.57 percentage points, below the required 3. Keep Q3 as the quarterly benchmark.",
        "לפי ההאצה תוקנו 61 טעויות לעומת הרבעון השלישי לבדו, אך אבדו 75 תחזיות נכונות. מספר ההיפוכים עלה מ־76 ל־77. אפילו אם ההאצה תצליח בכל 59 המקרים שטרם הוכרעו שבהם השיטות חלוקות, היתרון על פני 1,753 התחזיות יגיע ל־2.57 נקודות אחוז בלבד. הדרישה היא 3 נקודות. כדאי להמשיך להשתמש ברבעון השלישי כבסיס להשוואה."),
      t("Requiring agreement with nine months retained 926 of 1,293 final results. It left out 180 correct Q3 calls and 27 reversals. Interest coverage helped in a subset of only 29. A selective method needs separate validation of both coverage and errors.",
        "דרישת הסכמה עם תשעת החודשים הותירה 926 מתוך 1,293 תוצאות במדגם הסופי. היא השאירה בחוץ 180 תחזיות נכונות לפי הרבעון השלישי ו־27 היפוכים. בדיקת כיסוי הריבית עזרה במדגם של 29 מקרים בלבד. יש לאמת בנפרד את הכיסוי ואת הטעויות של שיטה שנמנעת מחלק מהתחזיות.")],
    [t("What would justify further research?","מה יצדיק בדיקה נוספת?"),
      t("Only the acceleration test on final Q1 cases without complete annual coverage governs this decision. Require equal coverage, at least 30 grades without earlier explicit amounts, a gain of at least 3 percentage points over Q3, more hits than every available benchmark, positive lower confidence bounds, no extra reversals and limited deterioration by metric, year and industry. A missing test prevents a pass.",
        "רק בדיקת ההאצה במדגם הסופי של הרבעון הראשון ללא כיסוי שנתי מלא קובעת בהחלטה זו. נדרשים כיסוי זהה, לפחות 30 תוצאות ללא סכומים מפורשים במחקר קודם, שיפור של 3 נקודות אחוז לפחות לעומת הרבעון השלישי, יותר הצלחות מכל בסיס השוואה זמין, גבולות סמך תחתונים חיוביים, ללא תוספת היפוכים ותוך הגבלת ההרעה לפי מדד, שנה וענף. בדיקה חסרה מונעת עמידה בתנאים."),
      t("Each new panel must be evaluated separately, including a comparison against v6 where available. A single period cannot establish stability over time. Annual validation still needs 30 eligible prospective cases, at least 75% accuracy and a Wilson 95% lower bound of at least 75%. Historical cases and controlled simulations add no prospective credit.",
        "כל קבוצה חדשה תיבדק בנפרד, כולל מול גרסה 6 כשהיא זמינה. תקופה אחת אינה יכולה לבסס יציבות לאורך זמן. לאימות השנתי עדיין דרושות 30 תצפיות עתידיות מתאימות, דיוק של 75% לפחות וגבול תחתון של 75% לפחות ברווח סמך של 95% לפי וילסון. תוצאות היסטוריות והדמיות מבוקרות אינן נכללות באימות העתידי.")]];
  const open=new Set(preserve?[...el("methods").querySelectorAll("details[open]")].map(d=>d.dataset.key):[]);
  html("methods",headings.map(([title,...paras],i)=>`<details data-key="${i}" ${open.has(String(i))?"open":""}><summary>${title}</summary>
    <div class="inside">${paras.map(para=>`<p>${para}</p>`).join("")}</div></details>`).join(""));
}
