const tests13=()=>({maturity:t("Debt maturities","פירעונות חוב"),interest:t("Gross interest","ריבית ברוטו"),cash:t("Operating cash flow","תזרים מפעילות שוטפת")});
const selections=()=>({alert:t("Flagged","עם התרעה"),clear:t("No flag","ללא התרעה"),absent:t("Tag missing","תג חסר")});
const decisions=()=>({mismatch:t("Mismatch","אי התאמה"),supported:t("Supported","נתמך"),unresolved:t("Unresolved","טרם הוכרע")});
const finding=r=>tag(decisions()[r.decision],({supported:"good",mismatch:"warn"})[r.decision]);
const financeIndex=new Set(D.reviews.map(r=>r.cik));
const financeLink=k=>financeIndex.has(k)?lookup("finance","notes",k,t("Statement check","בדיקת הדוח")):"";
const question=k=>({
  maturity:t("Principal due between 01/10/2026 and 30/09/2027","קרן לפירעון מ־01/10/2026 עד 30/09/2027"),
  interest:t("Gross nonoperating interest, January–September 2026","הוצאות ריבית ברוטו מחוץ לפעילות, ינואר–ספטמבר 2026"),
  cash:t("Net operating cash flow, January–September 2026","תזרים נטו מפעילות שוטפת, ינואר–ספטמבר 2026")
})[k];
function financeRecord(r){
  return fold("review"+r.cik+r.control,row(b(r.name),tests13()[r.control],finding(r)),
    note(ref(r.cik)+" · "+selections()[r.selection]+" · "+date(r.filed))+
    h3(question(r.control))+
    line(t("Original tagged value · USD","ערך מתויג מקורי · דולר"),num(r.amount))+
    line(t("Separate supported amount · USD","סכום נפרד הנתמך בדוח · דולר"),num(r.alternative))+
    line(t("Basis of the decision","בסיס ההחלטה"),financeReasons()[r.reason])+
    (r.control==="maturity"?schedule(D.schedules[r.cik]):"")+
    p(noteText(r))+
    links([fileLink(r.url),q13(r.cik,r.control==="maturity"?"":r.control),peerLink(r.cik),inRegister(r.cik)]));
}
function finance(){
  const title=t("Checks by selection group","בדיקות לפי אופן הבחירה");
  const header=[t("Test","בדיקה"),t("Selection","בחירה"),t("Reviewed / available","נבדקו מתוך הזמינות"),
    t("Supported","נתמכו"),t("Mismatch","אי התאמה"),t("Unresolved","טרם הוכרעו")];
  const rows=D.yields.map(x=>[tests13()[x.control],selections()[x.selection],pair(x.reviewed,x.population),num(x.supported),num(x.mismatch),num(x.unresolved)]);
  return lead(t("For 86 of 88 tagged debt schedules, the period differed from the twelve months after 30/09/2026. Of these, 83 used 2027 and three covered part of 2026. Only two matched the rolling window.","ב־86 מתוך 88 לוחות פירעון מתויגים התקופה הייתה שונה מ־12 החודשים שלאחר 30/09/2026. מתוכם 83 התייחסו לשנת 2027 ושלושה לחלק משנת 2026. רק שניים תאמו את חלון הבדיקה."))+
    panel(h2(t("A fiscal-year figure can answer a different question","נתון לשנת כספים עשוי לענות על שאלה אחרת"))+
      p(t("The accounting definition specifies the next fiscal year. A mismatch with the rolling window does not establish a filing error or an incorrect amount. Keep the original facts and any supported alternative separate.","ההגדרה החשבונאית מתייחסת לשנת הכספים הבאה. אי התאמה לחלון המתגלגל אינה מוכיחה שגיאה בדיווח או בסכום. נתוני המקור וכל חלופה מבוססת מוצגים בנפרד."))+
      links([link(D.taxonomy,t("2026 US GAAP definitions","הגדרות התקינה האמריקאית לשנת 2026"))]))+
    note(t("The schedule amounts differed in five cases. Seventeen matched or covered the exact rolling window, one had a date conflict and 65 could not be resolved. These checks cover the disclosed schedules only.","בחמישה מקרים הסכום בלוח היה שונה. ב־17 מקרים הסכום התאים או שהלוח כיסה את התקופה המדויקת, במקרה אחד התאריכים סתרו זה את זה וב־65 מקרים לא ניתן היה להכריע. הבדיקות מוגבלות ללוחות שפורסמו."))+
    h2(title)+
    note(t("One record per company and test. The same company can appear in several rows. For missing cash tags, support means the cash flow statement supplies the amount. Selected checks cannot establish the error rate for all filings.","יחידת הבדיקה היא חברה ומבחן. חברה יכולה להופיע בכמה שורות. בתג תזרים חסר, תמיכה פירושה שהסכום נמצא בדוח התזרים. אין להסיק מהבדיקות הנבחרות את שיעור הטעויות בכל הדוחות."))+
    table(title,header,rows)+
    note(t("One interest mismatch surfaced in 40 unflagged checks. Only 255 of 572 cash statements supported the standard arithmetic check. Missing inputs prevented 317 checks. The Thryv alert involved exchange effects on discontinued operations. Its cash flow was supported.","בין 40 בדיקות ריבית ללא התרעה נמצאה אי התאמה אחת. רק 255 מתוך 572 דוחות תזרים אפשרו את הבדיקה החשבונית הרגילה. ב־317 חסרו נתונים. ההתרעה בחברת תרייב נבעה מהפרשי מטבע בפעילות שהופסקה. התזרים מפעילות שוטפת אומת."))+
    h2(t("Review the statements","עיון בדוחות"))+
    note(t("Read the original 10-Q for the period ended 30/09/2026. The tests cannot determine the ability to refinance. All registered forecast inputs stay unchanged.","עיינו בדוח 10-Q המקורי לתקופה שהסתיימה ב־30/09/2026. הבדיקות אינן קובעות את היכולת למחזר חוב. כל נתוני התחזיות שנרשמו נשארים ללא שינוי."))+dashes()+
    filters(select("basis",t("Test","בדיקה"),allPlus(tests13())),select("selection",t("Selection","בחירה"),allPlus(selections())),select("decision",t("Finding","ממצא"),allPlus(decisions())),
      search("notes",t("Company or CIK","חברה או מזהה חברה")),reset("notes"))+
    list("notes",()=>D.reviews.filter(x=>filter("basis",x.control)&&filter("selection",x.selection)&&filter("decision",x.decision)&&match("notes",x.name,x.cik)),financeRecord);
}

const financeReasons=()=>({
  schedule_2026:t("Remainder of 2026","יתרת 2026"),
  schedule_2027:t("Fiscal year 2027","שנת הכספים 2027"),
  schedule_rolling:t("Rolling twelve months","12 חודשים מתגלגלים"),
  statement:t("Matches cash flow statement","תואם לדוח התזרים"),
  expense:t("Standalone expense","הוצאה נפרדת"),
  net_basis:t("Unresolved net amount","סכום נטו שטרם הוסבר"),
  offset:t("Offset against another amount","קיזוז מול סכום אחר"),
  after_capitalization:t("After capitalization","לאחר היוון"),
  before_capitalization:t("Before capitalization","לפני היוון"),
  split:t("Explicit continuing and discontinued flows","פירוט פעילות נמשכת ומופסקת"),
  other_costs:t("Other costs included","נכללו עלויות אחרות"),
  income:t("Income instead of expense","הכנסה במקום הוצאה"),
  component:t("One component only","רכיב יחיד בלבד"),
  income_separate:t("Income shown separately","הכנסה מוצגת בנפרד"),
  immaterial_not_zero:t("Immaterial, amount unknown","סכום לא מהותי שאינו ידוע"),
  sign_conflict:t("Conflicting sign","סתירה בסימן הסכום"),
  cash_flow_item:t("Cash flow item","סעיף תזרים מזומנים"),
  issuance_costs:t("Issuance costs","עלויות הנפקה"),
  limited_scope:t("Limited reporting scope","היקף דיווח מוגבל"),
  negative_net:t("Negative net value","ערך נטו שלילי"),
  discontinued_fx:t("Currency effect on discontinued operations","השפעת מטבע בפעילות שהופסקה"),
  paid:t("Cash interest paid","ריבית ששולמה במזומן"),
  royalty_reassessment:t("Royalty remeasurement","מדידה מחדש של תמלוגים")
});
function schedule(r){
  const result={
    same:t("Same amount","סכום זהה"),different:t("Different amount","סכום שונה"),
    unknown:t("Insufficient timing detail","אין פירוט מועדים מספיק"),
    unresolved:t("Conflicting years","סתירה בין השנים")
  };
  return h3(t("Disclosed payment schedule · USD","לוח תשלומים מדווח · דולר"))+
    split(line(t("Rest of 2026","יתרת 2026"),num(r.remainder_2026))+
      line(t("Full 2027","כל שנת 2027"),num(r.year_2027)),
      line(t("Lower amount","חסם תחתון"),num(r.lower))+line(t("Upper amount","חסם עליון"),num(r.upper)))+
    line(t("Effect on amount","השפעה על הסכום"),result[r.amount_check])+
    note(t("Use the remainder of 2026 as a floor and add all of 2027 for the ceiling unless the exact schedule is known. These bounds cover only disclosed items, which can include fees, leases or other obligations.","יתרת 2026 היא החסם התחתון. הוספת כל 2027 נותנת את החסם העליון, אלא אם ידוע לוח מדויק. הגבולות מתייחסים רק לפריטים שפורסמו, שעשויים לכלול עמלות, חכירות או התחייבויות אחרות."));
}
