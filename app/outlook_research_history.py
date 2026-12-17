"""Public historical summaries only. No forecasts, membership or live grades.

Sources under research/company-outlook/cycle-22/loop:
comparison-history.md, the archived QA and Director decisions returned by
`run.py compare`, and campaign/renewal/{independent.md,decision.json}.
The objective identifies the main question when a cycle covered several.
"archived" marks an absent controller verdict, never an inferred approval.
"""


def _entry(cycle, objective, en, he, *, qa="archived", decision="archived"):
    return dict(cycle=cycle, objective=objective, qa=qa, decision=decision, en=en, he=he)


HISTORY = [
    _entry(
        1, "D",
        "Annual v6 got 41 of 92 directions right. Always predicting neutral got 45. Only 7% of attempts qualified.",
        "גרסה 6 חזתה נכון את הכיוון השנתי ב־41 מתוך 92 מקרים. תחזית ניטרלית קבועה הצליחה ב־45. רק 7% מהמקרים עמדו בתנאי הבדיקה.",
    ),
    _entry(
        2, "D",
        "Requiring net margin to confirm the signal corrected 15 calls and spoiled seven. The gain of 2.37 percentage points fell short of the three required.",
        "דרישה לאישור האות לפי שיעור הרווח הנקי תיקנה 15 תחזיות ופגעה בשבע. השיפור של 2.37 נקודות אחוז היה נמוך מהסף של שלוש נקודות.",
    ),
    _entry(
        3, "D",
        "Free cash flow confirmation got 211 of 414 right, ahead of v6 by 14 and behind repeating last year by seven. Sales definitions varied.",
        "אימות לפי תזרים מזומנים חופשי הניב 211 תחזיות נכונות מתוך 414, 14 יותר מגרסה 6 ושבע פחות מחזרה על כיוון השנה הקודמת. הגדרות המכירות השתנו בין החברות.",
    ),
    _entry(
        4, "D",
        "Selecting peers by margin similarity got 144 of 347 right versus 149 by sales. Excluding related companies left a tie.",
        "בחירת חברות להשוואה לפי שיעור הרווח הניבה 144 תחזיות נכונות מתוך 347, לעומת 149 בבחירה לפי מכירות. לאחר הוצאת חברות קשורות התוצאות היו שוות.",
    ),
    _entry(
        5, "D",
        "Checking cash before repeating last year corrected 17 calls and spoiled 16. It got 116 of 297 right versus 123 for v6 and 139 for neutral.",
        "בדיקת התזרים לפני חזרה על כיוון השנה הקודמת תיקנה 17 תחזיות ופגעה ב־16. מתוך 297 מקרים היא הצליחה ב־116, לעומת 123 לגרסה 6 ו־139 לתחזית ניטרלית.",
    ),
    _entry(
        6, "D",
        "Checking the margin trend got 17 of 38 right. Repeating last year and predicting neutral each got 20. A separate quarterly gain reversed in 2025.",
        "בדיקת המגמה בשיעור הרווח הצליחה ב־17 מתוך 38 מקרים. חזרה על כיוון השנה הקודמת ותחזית ניטרלית הצליחו כל אחת ב־20. יתרון בבדיקה רבעונית נפרדת התהפך בשנת 2025.",
    ),
    _entry(
        7, "D",
        "Q3 beat nine months by 383 to 347 on 676 forecasts for the following Q2. For the year underway, nine months led by 346 to 285 on 410.",
        "בתחזיות לרבעון השני הבא, נתוני הרבעון השלישי הובילו עם 383 הצלחות לעומת 347 לפי תשעת החודשים מתוך 676. בשנה השוטפת הובילו תשעת החודשים עם 346 לעומת 285 מתוך 410.",
    ),
    _entry(
        8, "E",
        "Adding Q3 sales and margin to v6 raised correct Q1 calls from 304 to 346 of 744 and cut opposite errors from 81 to 34. Q3 alone got 458 right.",
        "הוספת המכירות ושיעור הרווח ברבעון השלישי לגרסה 6 העלתה את מספר התחזיות הנכונות לרבעון הראשון מ־304 ל־346 מתוך 744. טעויות בכיוון ההפוך ירדו מ־81 ל־34. הרבעון השלישי לבדו הניב 458 הצלחות.",
    ),
    _entry(
        9, "E",
        "The publication check found all 271 calls across eight groups still pending. Accuracy could not yet be measured.",
        "בבדיקת מועדי הפרסום נמצא שכל 271 התחזיות בשמונה קבוצות עדיין המתינו לתוצאות. טרם היה אפשר למדוד דיוק.",
    ),
    _entry(
        10, "E",
        "With incomplete annual inputs, extrapolating sales growth got 702 of 1,293 Q1 calls right versus 716 for Q3. Even favorable missing outcomes could not meet the required gain.",
        "כשהנתונים השנתיים היו חלקיים, הארכת מגמת המכירות הניבה 702 תחזיות נכונות לרבעון הראשון מתוך 1,293, לעומת 716 לפי הרבעון השלישי. גם בתרחיש מיטבי לתוצאות החסרות לא הושג השיפור הנדרש.",
    ),
    _entry(
        11, "D",
        "Changing both profit definitions and peer selection cost 19 correct annual calls against v6 on 574 cases and 25 Q1 calls against Q3 on 619.",
        "שינוי הגדרת הרווח ובחירת החברות להשוואה גרע 19 תחזיות שנתיות נכונות לעומת גרסה 6 מתוך 574, ו־25 תחזיות נכונות לרבעון הראשון לעומת הרבעון השלישי מתוך 619.",
    ),
    _entry(
        12, "E",
        "Reconciling statements corrected 13 inputs without changing any of 14 directions. Averaging three quarters lost 58 correct Q1 calls against Q3 alone on 665 cases.",
        "התאמת הנתונים לדוחות תיקנה 13 נתוני קלט בלי לשנות את הכיוון באף אחת מ־14 ההשוואות. ממוצע שלושה רבעונים גרע 58 תחזיות נכונות לרבעון הראשון לעומת הרבעון השלישי לבדו מתוך 665 מקרים.",
    ),
    _entry(
        13, "A",
        "For the company’s own operating margin, Q3 led a reversal rule by 324 to 319 on 636 Q1 outcomes. For the next full year, repeating the annual direction led Q3 by 215 to 195 on 509.",
        "בחיזוי שיעור הרווח התפעולי של החברה עצמה לרבעון הראשון, הרבעון השלישי הוביל על כלל היפוך הכיוון עם 324 הצלחות לעומת 319 מתוך 636. בשנה המלאה הבאה הובילה חזרה על הכיוון השנתי עם 215 לעומת 195 מתוך 509.",
    ),
    _entry(
        14, "E",
        "Using finished goods inventory to override Q3 avoided five opposite errors but lost 15 correct Q1 calls relative to peers on 238 cases.",
        "שינוי תחזית הרבעון השלישי לפי מלאי התוצרת הגמורה מנע חמש טעויות בכיוון ההפוך אך גרע 15 תחזיות נכונות לרבעון הראשון ביחס לחברות ההשוואה מתוך 238 מקרים.",
    ),
    _entry(
        15, "A",
        "Only 32 of 781 cases had inventory, margin and contract data. None quantified how much inventory was tied to orders for the forecast period.",
        "רק ב־32 מתוך 781 מקרים היו נתונים על מלאי, שיעור רווח וחוזים. באף מקרה לא היה אפשר לכמת את המלאי שיועד להזמנות לתקופת התחזית.",
    ),
    _entry(
        16, "D",
        "On 723 years underway, v7 gained one correct call over nine months. Against Q3 it lost 16 correct calls for Q1, 20 for the next full year and ten for the year after that.",
        "בשנה השוטפת גרסה 7 הוסיפה תחזית נכונה אחת לעומת תשעת החודשים מתוך 723 מקרים. בהשוואה לרבעון השלישי היא איבדה 16 הצלחות ברבעון הראשון, 20 בשנה המלאה הבאה ועשר בשנה שאחריה.",
    ),
    _entry(
        17, "A",
        "On 508 decisions, trailing margins through September caught 96 of 202 declines, six fewer than the last annual trend, and added 27 false alarms.",
        "מתוך 508 החלטות, שיעורי הרווח ב־12 החודשים עד ספטמבר זיהו 96 מתוך 202 ירידות, שש פחות מהמגמה השנתית האחרונה, והוסיפו 27 התרעות שווא.",
    ),
    _entry(
        18, "A",
        "Revenue recognized from opening contract balances got 41 of 69 decisions right versus 38 for Q3. It caught only three serious declines versus seven for Q3.",
        "הכנסות שהוכרו מיתרות חוזים בתחילת התקופה הניבו 41 החלטות נכונות מתוך 69 לעומת 38 לפי הרבעון השלישי. כך זוהו רק שלוש ירידות חמורות לעומת שבע.",
    ),
    _entry(
        19, "A",
        "Adding an industry warning to the company signals caught 40 more declines, eight serious, and added 48 false alarms on 665 US decisions.",
        "הוספת התרעה ענפית לאותות של החברה זיהתה עוד 40 ירידות, מהן שמונה חמורות, והוסיפה 48 התרעות שווא ב־665 החלטות בארצות הברית.",
    ),
    _entry(
        20, "A",
        "Warnings based on earlier quarters caught 26 more declines and added 51 false alarms on 665 decisions. Separately, clearing warnings after three strong quarters lost a serious detection.",
        "התרעות לפי רבעונים קודמים זיהו עוד 26 ירידות והוסיפו 51 התרעות שווא ב־665 החלטות. בבדיקה נפרדת, ביטול התרעות אחרי שלושה רבעונים חזקים החמיץ ירידה חמורה.",
    ),
    _entry(
        21, "A",
        "Requiring continuing sales or gross margin weakness for extra warnings caught 11 more declines than the combined rule, including three serious cases, at a cost of 20 extra false alarms.",
        "התניית ההתרעה הנוספת בהמשך החולשה במכירות או בשיעור הרווח הגולמי זיהתה עוד 11 ירידות לעומת הכלל המשולב, מהן שלוש חמורות, במחיר של 20 התרעות שווא נוספות.",
    ),
    _entry(
        22, "A",
        "Gross profit removed four false alarms but lost five detections, including two serious cases. A separate two-alarm saving in Shanghai vanished when counting each issuer once.",
        "שימוש ברווח גולמי חסך ארבע התרעות שווא אך החמיץ חמש ירידות, מהן שתיים חמורות. בבדיקה נפרדת בשנגחאי נחסכו שתי התרעות שווא, אך היתרון נעלם כשכל חברה נספרה פעם אחת.",
    ),
    _entry(
        23, "A",
        "The review found missing evidence on timing and rework. A separate corrected test for the year underway got 233 of 404 right versus 295 for nine months. It could not justify clearing a next-year warning.",
        "בביקורת חסרו ראיות על העיתוי ועל עבודות התיקון. בבדיקה מתוקנת נפרדת לשנה השוטפת התקבלו 233 תחזיות נכונות מתוך 404 לעומת 295 לפי תשעת החודשים. אין בכך הצדקה לבטל התרעה לשנה הבאה.",
        qa="rejected",
    ),
    _entry(
        24, "A",
        "The evidence distinguished collection delays from repair spending. The net cash cost of retaining workers for rework remained unknown.",
        "הראיות הבחינו בין עיכובים בגבייה להוצאות תיקון. העלות התזרימית נטו של שימור העובדים לצורך התיקונים נותרה לא ידועה.",
        qa="rejected",
    ),
    _entry(
        25, "A",
        "Conflicting accounts of grant recognition and the treatment of invoices as payments prevented a reliable estimate of the cash impact.",
        "סתירות בדיווח על ההכרה במענקים וההתייחסות לחשבוניות כאל תשלומים מנעו אומדן אמין של ההשפעה על התזרים.",
        qa="rejected",
    ),
    _entry(
        26, "A",
        "Separating grant receipts from accounting recognition resolved part of the dispute. Unsupported production claims and gaps in the documents remained. The investigation closed.",
        "ההפרדה בין קבלת כספי המענק להכרה החשבונאית בו יישבה חלק מהמחלוקת. נותרו טענות לא מבוססות על הייצור ופערים במסמכים. הבדיקה הסתיימה.",
        qa="rejected", decision="stop",
    ),
    _entry(
        27, "A",
        "On ten cases, guidance revisions matched the existing rule’s four detections and four false alarms but traded one true detection for another. A later correction left the grades unchanged.",
        "בעשרה מקרים, עדכוני תחזית ההנהלה הניבו ארבעה זיהויים וארבע התרעות שווא כמו הכלל הקיים. ירידה אחת זוהתה במקום ירידה אחרת. תיקון מאוחר יותר לא שינה את התוצאות.",
        qa="rejected", decision="correct",
    ),
    _entry(
        28, "A",
        "Both selected serious declines remained undetected. Available funding could not be verified for either borrower. With no unaffected cases, the study could not measure false alarms.",
        "שתי הירידות החמורות שנבחרו לבדיקה נותרו ללא התרעה. לא היה אפשר לאמת את מקורות המימון הזמינים של אף אחד מהלווים. בהיעדר מקרים ללא ירידה לא היה אפשר למדוד התרעות שווא.",
        qa="passed", decision="redirect",
    ),
    _entry(
        29, "B",
        "The filings could not separate price effects from changes in product mix or establish comparable additional capital. No cases qualified for a paired forecast test.",
        "הדוחות לא אפשרו להפריד את השפעת המחיר משינויים בתמהיל המוצרים או להשוות את תוספת ההון שהושקעה. אף מקרה לא עמד בתנאי ההשוואה בין התחזיות.",
        qa="passed", decision="redirect",
    ),
    _entry(
        30, "C",
        "Using prior gross margin to forecast operating profit reduced bias but raised mean absolute error by 3.69 percentage points of prior sales on 332 known outcomes. Both authorized attempts were used.",
        "שימוש בשיעור הרווח הגולמי הקודם לחיזוי הרווח התפעולי צמצם את ההטיה אך הגדיל את השגיאה המוחלטת הממוצעת ב־3.69 נקודות אחוז ממכירות השנה הקודמת ב־332 תוצאות ידועות. שני הניסיונות שאושרו מוצו.",
        qa="passed", decision="stop",
    ),
]


ASSESSMENTS = [
    {
        "objective": "A",
        "en": (
            "Keep the combined rule as the baseline. For investigations, the pressure reminder caught 215 of 262 declines "
            "versus 204, including 51 of 53 serious cases versus 48. False alarms rose from 312 to 332. "
            "On 665 decisions the accuracy difference was −1.35 percentage points (95% interval −4.49 to +1.50). "
            "A replacement must cut false alarms against both rules while preserving every serious detection, total detections and warning lead time."
        ),
        "he": (
            "הכלל המשולב נשאר בסיס ההשוואה. לצורך בירור, תזכורת על המשך חולשה זיהתה 215 מתוך 262 ירידות לעומת 204, "
            "ובהן 51 מתוך 53 ירידות חמורות לעומת 48. התרעות השווא עלו מ־312 ל־332. "
            "ב־665 החלטות ירד הדיוק ב־1.35 נקודות אחוז (רווח סמך של 95% מירידה של 4.49 עד עלייה של 1.50). "
            "חלופה צריכה לצמצם התרעות שווא לעומת שני הכללים בלי לוותר על אף זיהוי חמור, להפחית את סך הזיהויים או לקצר את זמן ההתרעה."
        ),
    },
    {
        "objective": "B",
        "en": (
            "Keep annual and nine-month operating results together for screening. On 506 cases, adding nine months detected 83 of 148 failures "
            "versus 56 but raised false alarms from 27 to 49. Accuracy gained 0.99 percentage points (95% interval −5.04 to +6.53). "
            "Annual alone won by eight correct calls on 435 separate cash cases. Require both future years to verify operating failures "
            "and evidence of reinvestment, financing and dilution before inferring sustainable cash per share."
        ),
        "he": (
            "לסינון ראשוני כדאי לשלב את התוצאות התפעוליות השנתיות עם נתוני תשעת החודשים. ב־506 מקרים השילוב זיהה 83 מתוך 148 כשלים "
            "לעומת 56, אך התרעות השווא עלו מ־27 ל־49. הדיוק השתפר ב־0.99 נקודות אחוז (רווח סמך של 95% מירידה של 5.04 עד עלייה של 6.53). "
            "ב־435 בדיקות תזרים נפרדות הנתון השנתי לבדו הוסיף שמונה הצלחות. לאימות כשל תפעולי דרושות תוצאות לשתי השנים הבאות. "
            "הערכת תזרים בר־קיימא למניה דורשת גם נתונים על השקעה חוזרת, מימון ודילול."
        ),
    },
    {
        "objective": "C",
        "en": (
            "Keep unchanged operating profit as the benchmark for size. On 332 of 781 cases, prior gross margin raised mean absolute error "
            "from 20.28 to 23.97 percentage points of prior sales (95% interval for the increase 1.75 to 6.35). "
            "It won 122 comparisons and lost 210 despite lower bias. No outcome was flat. Require lower errors on independent matched cases "
            "and test direction separately against a directional benchmark."
        ),
        "he": (
            "תחזית של רווח תפעולי ללא שינוי נשארת בסיס ההשוואה לגודל השינוי. ב־332 מתוך 781 מקרים, שימוש בשיעור הרווח הגולמי הקודם הגדיל את השגיאה "
            "המוחלטת הממוצעת מ־20.28 ל־23.97 נקודות אחוז ממכירות השנה הקודמת (רווח סמך של 95% לגידול מ־1.75 עד 6.35). "
            "למרות צמצום ההטיה, השגיאה קטנה ב־122 מקרים וגדלה ב־210. בכל המקרים הרווח השתנה. נדרשות שגיאות קטנות יותר בהשוואה עצמאית על אותם מקרים "
            "ובדיקה נפרדת של הכיוון מול תחזית כיוון."
        ),
    },
    {
        "objective": "D",
        "en": (
            "Keep v6 for annual sales growth and net margin relative to frozen peers. On 414 cases, repeating last year got 218 right, "
            "cash confirmation 211 and v6 197. On a separate 337, margin confirmation gained 2.37 percentage points over v6 "
            "(95% interval −0.31 to +5.22), below the three-point requirement. Wait for independent first annual reports and a robust gain over simple controls."
        ),
        "he": (
            "גרסה 6 נשארת בתוקף לחיזוי צמיחת המכירות ושיעור הרווח הנקי השנתיים ביחס לחברות ההשוואה שנקבעו מראש. מתוך 414 מקרים, חזרה על כיוון השנה הקודמת "
            "הצליחה ב־218, אימות לפי תזרים ב־211 וגרסה 6 ב־197. ב־337 מקרים נפרדים, אימות לפי שיעור הרווח שיפר את הדיוק לעומת גרסה 6 ב־2.37 נקודות אחוז "
            "(רווח סמך של 95% מירידה של 0.31 עד עלייה של 5.22), פחות משלוש הנקודות הנדרשות. יש להמתין לדוחות השנתיים המקוריים במדגם עצמאי וליתרון עקבי על שיטות פשוטות."
        ),
    },
    {
        "objective": "E",
        "en": (
            "Keep Q3 alone as the research benchmark for the following Q1. On 744 of 850 cases it got 458 right versus 442 for v7, "
            "with 66 gains and 50 losses. Opposite errors fell from 35 to 29. The 2.15 percentage point advantage remains uncertain "
            "(95% interval −3.77 to +8.62). Reassess each original group separately using first eligible filings from 01/04/2027 through 30/06/2027."
        ),
        "he": (
            "הרבעון השלישי לבדו נשאר בסיס ההשוואה במחקר לחיזוי הרבעון הראשון הבא. ב־744 מתוך 850 מקרים הוא הניב 458 תחזיות נכונות לעומת 442 לגרסה 7. "
            "הוא תיקן 66 תחזיות ופגע ב־50. טעויות בכיוון ההפוך ירדו מ־35 ל־29. היתרון של 2.15 נקודות אחוז עדיין אינו ודאי "
            "(רווח סמך של 95% מירידה של 3.77 עד עלייה של 8.62). יש לבחון כל קבוצה מקורית בנפרד לפי הדוחות הראשונים שעומדים בתנאים מ־01/04/2027 עד 30/06/2027."
        ),
    },
]


# Selected historical examples only. Match the horizon as well as the issuer
# and origin. Driver tags describe the evidence, not estimated causal effects.
# The first seven pairs of filings are cited in cycle-16/failures.md, the last
# two in cycle-22/loop/campaign/renewal/README.md, under "What the filings added".
CASE_NOTES = {
    ("annual", "0001370637", 2021): {  # Etsy
        "before": {
            "en": "In Q3, purchase value fell 8% among new buyers and rose 23% among existing buyers. Revenue grew 17.93%, "
                  "but the illustrative comparison including Depop and Elo7 showed 12.53% growth. These figures challenged the assumption that rapid growth would persist.",
            "he": "ברבעון השלישי ירד שווי הרכישות של קונים חדשים ב־8% ועלה ב־23% בקרב קונים קיימים. ההכנסות צמחו ב־17.93%, "
                  "אך בהשוואה המדמה את הכללת שתי החברות שנרכשו גם בתקופה הקודמת הצמיחה הייתה 12.53%. נתונים אלה עוררו ספק לגבי המשך הצמיחה המהירה.",
        },
        "after": {
            "en": "In 2022 sales grew 10.18% versus a peer median of 22.36%. Net margin was −27.06%. Even adding back the full goodwill impairment "
                  "with taxes held fixed would give 13.67%, below the peer median of 16.93%. The impairment alone cannot explain the miss.",
            "he": "בשנת 2022 צמחו המכירות ב־10.18% לעומת חציון של 22.36% בחברות ההשוואה. שיעור הרווח הנקי היה שלילי ועמד על ‎−27.06%. "
                  "גם בביטול מלוא ירידת הערך של המוניטין, בלי לשנות את המסים, הוא היה מגיע ל־13.67%, מתחת לחציון של 16.93%. ירידת הערך לבדה אינה מסבירה את הטעות.",
        },
        "drivers": ["demand", "acquisitions", "peers"],
    },
    ("annual", "0001274494", 2022): {  # First Solar
        "before": {
            "en": "The company expected eligible US production to qualify for tax credits. Contracts covered 50 gigawatts through 2027. "
                  "Neither the value of the credits nor the timing of sales could be inferred from the order total.",
            "he": "החברה צפתה זיכויי מס על ייצור שיעמוד בתנאים בארצות הברית. החוזים כיסו 50 גיגה־ואט עד 2027. "
                  "מהיקף ההזמנות לבדו לא היה אפשר להסיק מה יהיה סכום הזיכויים או מתי יירשמו המכירות.",
        },
        "after": {
            "en": "In 2023 sales rose 26.70% while the peer median fell 9.94%. Credits reduced cost of sales by $659.7 million. "
                  "Removing that benefit alone with taxes fixed lowers net margin from 25.03% to 5.16%, below the peer median of 17.00%. Sales still outgrew peers.",
            "he": "בשנת 2023 עלו המכירות ב־26.70% לעומת ירידה חציונית של 9.94% בחברות ההשוואה. הזיכויים הפחיתו את עלות המכירות ב־659.7 מיליון דולר. "
                  "בניכוי ההטבה בלבד, בלי לשנות את המסים, שיעור הרווח הנקי יורד מ־25.03% ל־5.16%, מתחת לחציון של 17.00%. היתרון בצמיחת המכירות נשאר בעינו.",
        },
        "drivers": ["policy", "capacity", "peers"],
    },
    ("annual", "0000866829", 2021): {  # Helix Energy Solutions
        "before": {
            "en": "Vessel rates and utilization fell in the Gulf of Mexico and Brazil after long contracts expired. Both Q3 and nine months signaled weakness. "
                  "Version 7 expected a sales decline and a net loss but assumed peers would fare even worse.",
            "he": "עם סיום חוזים ארוכי טווח ירדו התעריפים וניצולת כלי השיט במפרץ מקסיקו ובברזיל. גם הרבעון השלישי וגם תשעת החודשים הצביעו על חולשה. "
                  "גרסה 7 חזתה ירידה במכירות והפסד נקי, אך הניחה שמצבן של חברות ההשוואה יהיה גרוע יותר.",
        },
        "after": {
            "en": "In 2022 sales grew 29.40%, below the peer median of 46.33%. Net margin was −10.05% versus 2.48%. "
                  "Substituting actual peer figures alone corrected the forecast in hindsight. Substituting only the company’s figures left a mixed signal.",
            "he": "בשנת 2022 גדלו המכירות ב־29.40%, פחות מחציון של 46.33% בחברות ההשוואה. שיעור הרווח הנקי היה ‎−10.05% לעומת 2.48%. "
                  "בדיעבד, הצבת תוצאות האמת של חברות ההשוואה בלבד תיקנה את התחזית. הצבת תוצאות החברה בלבד הותירה אות מעורב.",
        },
        "drivers": ["pricing", "capacity", "peers"],
    },
    ("long", "0000946563", 2022): {  # Retractable Technologies
        "before": {
            "en": "Domestic Q3 revenue fell 73%. The company reported no recent US government orders, reduced production and high finished goods inventories "
                  "after expanding capacity. The duration of customers’ excess stock was unknown.",
            "he": "ההכנסות בשוק המקומי ירדו ב־73% ברבעון השלישי. החברה דיווחה שלא קיבלה לאחרונה הזמנות מממשלת ארצות הברית, שצמצמה את הייצור "
                  "ושמלאי התוצרת הגמורה נותר גבוה לאחר הרחבת כושר הייצור. לא היה ברור מתי יאזלו עודפי המלאי אצל הלקוחות.",
        },
        "after": {
            "en": "In 2024 sales fell from $43.597 million to $33.050 million. Management said customers still held syringes from vaccination campaigns. "
                  "Sales growth trailed the peer median by 42.58 percentage points and net margin by 14.64 points.",
            "he": "בשנת 2024 ירדו המכירות מ־43.597 מיליון דולר ל־33.050 מיליון דולר. ההנהלה דיווחה שללקוחות נותרו מזרקים ממבצעי החיסונים. "
                  "צמיחת המכירות פיגרה ב־42.58 נקודות אחוז אחרי חציון חברות ההשוואה ושיעור הרווח הנקי פיגר ב־14.64 נקודות אחוז.",
        },
        "drivers": ["demand", "inventory", "capacity"],
    },
    ("q1", "0000884144", 2023): {  # Asure Software
        "before": {
            "en": "One-time work on employee retention tax credits accounted for most of the $3.557 million increase in services, hardware and other sales. "
                  "The US tax authority had paused new claims processing. Only part of the revenue line was temporary.",
            "he": "עבודה חד־פעמית בנושא זיכויי מס לשימור עובדים הסבירה את רוב הגידול של 3.557 מיליון דולר בהכנסות משירותים, חומרה וסעיפים אחרים. "
                  "רשות המסים האמריקאית השהתה את הטיפול בבקשות חדשות. רק חלק מההכנסות בסעיף זה היו זמניות.",
        },
        "after": {
            "en": "In the first quarter of 2024 recurring revenue rose $2.317 million, but services, hardware and other sales fell $3.729 million. "
                  "Total revenue fell $1.412 million. The projected growth lead of 19.63 percentage points became a 23.20-point shortfall versus peers.",
            "he": "ברבעון הראשון של 2024 גדלו ההכנסות החוזרות ב־2.317 מיליון דולר, אך ההכנסות משירותים, חומרה וסעיפים אחרים ירדו ב־3.729 מיליון דולר. "
                  "סך ההכנסות ירד ב־1.412 מיליון דולר. במקום יתרון חזוי של 19.63 נקודות אחוז בצמיחה, נרשם פיגור של 23.20 נקודות אחוז מול חברות ההשוואה.",
        },
        "drivers": ["nonrecurring", "policy", "mix"],
    },
    ("q1", "0001262823", 2023): {  # Westlake
        "before": {
            "en": "The company attributed the Q3 sales decline mainly to prices, down 20%, with volumes down 1%. Cheaper inputs could cushion the margin impact. "
                  "The price decline alone could not establish a lasting loss of competitive strength.",
            "he": "החברה ייחסה את הירידה במכירות ברבעון השלישי בעיקר לירידת מחירים של 20%. הכמות שנמכרה ירדה ב־1%. הוזלת חומרי הגלם הייתה עשויה לרכך את הפגיעה ברווחיות. "
                  "ירידת המחירים לבדה לא העידה בהכרח על שחיקה מתמשכת בכושר התחרות.",
        },
        "after": {
            "en": "In the first quarter of 2024 prices fell 19% while volumes rose 8%. Sales growth and net margin lagged peers by 10.49 and 2.19 percentage points. "
                  "Version 7 got the direction right but overstated the margin gap by 8.53 points.",
            "he": "ברבעון הראשון של 2024 ירדו המחירים ב־19% והכמות שנמכרה עלתה ב־8%. צמיחת המכירות ושיעור הרווח הנקי פיגרו אחרי חברות ההשוואה ב־10.49 וב־2.19 נקודות אחוז בהתאמה. "
                  "גרסה 7 צדקה בכיוון אך הפריזה בפער בשיעור הרווח ב־8.53 נקודות אחוז.",
        },
        "drivers": ["pricing", "demand", "costs"],
    },
    ("q1", "0001463101", 2024): {  # Enphase Energy
        "before": {
            "en": "Higher interest rates and California policy changes weighed on installations. Distributors were adjusting inventories, while battery shipments "
                  "measured in megawatt-hours rose 36% over nine months. The product lines were moving in different directions.",
            "he": "הריבית הגבוהה ושינויי המדיניות בקליפורניה הכבידו על ההתקנות. המפיצים התאימו את המלאי, ואילו קיבולת הסוללות שסופקו, "
                  "במגה־ואט שעה, גדלה ב־36% בתשעת החודשים. המגמות בקווי המוצרים היו שונות.",
        },
        "after": {
            "en": "In the first quarter of 2025 revenue rose 35.22% and battery shipments rose from 75.5 to 170.1 megawatt-hours. "
                  "A December agreement covered 54.3 megawatt-hours of US shipments. Its disclosure by the forecast date was unverified, so it cannot support the earlier decision.",
            "he": "ברבעון הראשון של 2025 עלו ההכנסות ב־35.22% וקיבולת הסוללות שסופקו עלתה מ־75.5 ל־170.1 מגה־ואט שעה. "
                  "הסכם מדצמבר כיסה 54.3 מגה־ואט שעה מהמשלוחים בארצות הברית. לא אומת שההסכם פורסם עד מועד התחזית ולכן אין להסתמך עליו בהערכת ההחלטה המקורית.",
        },
        "drivers": ["policy", "inventory", "mix"],
    },
    ("profit", "0000029002", 2020): {  # Diodes
        "before": {
            "en": "Nine-month sales fell 7.29%. Management linked higher unit costs to lower factory utilization. Applying the prior gross margin implied "
                  "an operating profit decline equal to 2.75% of prior sales, assuming sales trends and costs below gross profit held steady.",
            "he": "המכירות בתשעת החודשים ירדו ב־7.29%. ההנהלה ייחסה את העלייה בעלות ליחידה לניצולת נמוכה יותר במפעלים. לפי שיעור הרווח הגולמי הקודם, "
                  "המשך מגמת המכירות ללא שינוי בהוצאות שמתחת לשורת הרווח הגולמי היה מביא לירידה ברווח התפעולי בשיעור של 2.75% מהמכירות בשנה הקודמת.",
        },
        "after": {
            "en": "Operating profit rose from $134.332 million in 2020 to $275.985 million in 2021. The increase equaled 11.52% of 2020 sales. "
                  "The forecast missed the direction. These figures cannot isolate the contribution of factory utilization.",
            "he": "הרווח התפעולי עלה מ־134.332 מיליון דולר בשנת 2020 ל־275.985 מיליון דולר בשנת 2021. הגידול היה שווה ל־11.52% ממכירות 2020. "
                  "התחזית החמיצה את הכיוון. הנתונים אינם מאפשרים לבודד את תרומת ניצולת המפעלים לשינוי.",
        },
        "drivers": ["capacity", "costs"],
    },
    ("profit", "0001984060", 2024): {  # Atlas Energy Solutions
        "before": {
            "en": "Nine-month sales grew 65.94%. Services accounted for $292.939 million of the $311.797 million increase. The Hi-Crush acquisition changed "
                  "the business mix, weakening the basis for applying the previous gross margin to new sales.",
            "he": "המכירות בתשעת החודשים גדלו ב־65.94%. השירותים תרמו 292.939 מיליון דולר מתוך גידול של 311.797 מיליון דולר. רכישת היי־קראש שינתה "
                  "את תמהיל הפעילות, ולכן היה קשה להצדיק את החלת שיעור הרווח הגולמי הקודם על המכירות הנוספות.",
        },
        "after": {
            "en": "The rule implied a gain equal to 33.31% of 2024 sales. Instead, operating profit of $113.876 million in 2024 became a $10.910 million loss in 2025. "
                  "The decline equaled 11.82% of 2024 sales. The acquisition’s individual effect remains uncertain.",
            "he": "לפי הכלל היה צפוי גידול ברווח התפעולי בשווי 33.31% ממכירות 2024. בפועל, רווח תפעולי של 113.876 מיליון דולר בשנת 2024 הפך להפסד של 10.910 מיליון דולר בשנת 2025. "
                  "הירידה הייתה שווה ל־11.82% ממכירות 2024. השפעת הרכישה כשלעצמה נותרה לא ודאית.",
        },
        "drivers": ["acquisitions", "mix"],
    },
}
