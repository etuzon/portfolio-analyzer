"""Bilingual decisions, reviewed case evidence, bibliography and information limits."""

import json

from checkpoint12 import D, read


def txt(en, he):
    return dict(en=en, he=he)


def decision(en, he, b, e, c, r):
    return dict(**txt(en, he), benefit=b, evidence=e, effort=c, risk=r)


decisions = [
    decision(
        "Retain annual v6 as a benchmark. It trails simple alternatives on known results.",
        "להשאיר את המודל השנתי בגרסה 6 כבסיס להשוואה. בחינה של תוצאות מוכרות מצאה יתרון לחלופות פשוטות.",
        3,
        3,
        1,
        1,
    ),
    decision(
        "Verify original statements, control and fiscal periods before grading.",
        "לאמת את הדוחות המקוריים, השליטה ותקופות הדיווח לפני הערכה.",
        3,
        3,
        2,
        1,
    ),
    decision(
        "Keep normalization reversible. Reconcile each adjustment to the notes.",
        "לשמור על אפשרות לחזור לנתונים המקוריים ולבסס כל התאמה על הביאורים.",
        3,
        3,
        3,
        2,
    ),
    decision(
        "Continue prospective tests across independent groups and new reporting seasons.",
        "להמשיך בבדיקות שנרשמו מראש בין קבוצות עצמאיות ובתקופות דיווח נוספות.",
        3,
        3,
        3,
        1,
    ),
    decision(
        "Use specific evidence warnings. Keep numerical quality ratings out of forecasts.",
        "להציג התרעות לפי הבעיה שנמצאה ולהימנע מציון מספרי לאיכות הראיות.",
        3,
        2,
        2,
        1,
    ),
    decision(
        "Withhold unsupported calls for individual firms until identity, periods and amounts reconcile.",
        "להפסיק לפרסם תחזית לחברה שאין לה בסיס מספק עד לאימות הזהות, התקופות והסכומים.",
        3,
        3,
        2,
        1,
    ),
    decision(
        "Develop a separate quarterly study using standalone Q3 at this origin.",
        "להמשיך במחקר רבעוני נפרד על בסיס הרבעון השלישי לבדו במועד זה.",
        2,
        2,
        2,
        2,
    ),
    decision(
        "Review economic peers manually. Defer automatic replacement.",
        "לבדוק ידנית התאמה כלכלית של חברות ההשוואה ולדחות החלפה אוטומטית.",
        2,
        2,
        3,
        2,
    ),
    decision(
        "Restrict by comparable reporting and business model. Avoid a sector whitelist.",
        "להגביל לפי התאמת הדיווח והמודל העסקי ולהימנע מרשימה סגורה של ענפים.",
        2,
        2,
        2,
        2,
    ),
    decision(
        "Test broader abstention against its missed opportunities before adoption.",
        "לבדוק מה מפסידים כשנמנעים מתחזיות נוספות לפני אימוץ הכלל.",
        2,
        2,
        2,
        2,
    ),
    decision(
        "Defer public confidence percentages until independent calibration succeeds.",
        "לדחות פרסום אחוזי ביטחון עד לאימות הכיול במדגם עצמאי.",
        1,
        1,
        3,
        3,
    ),
]
mistakes = read(D / "failures.csv")


def case(k, name, en, he):
    return dict(
        name=name,
        **txt(en, he),
        urls=[r["url"] for r in mistakes if r["target"] == k and r["cik"] == k],
    )


cases = [
    case(
        "0001958086",
        "Core Laboratories",
        "Positive in Q3 2024, negative in Q1 2025. The growth gap fell from +8.97 to −10.54 points and the margin gap from +3.05 to −0.57. January sanctions disrupted assay demand and suspended a February shipment. Parent loss was $154,000. The margin gap cleared the reversal threshold by just 0.07 points. The shock and unequal business mix are competing explanations.",
        "ברבעון השלישי של 2024 הכיוון היה חיובי וברבעון הראשון של 2025 התוצאה הייתה שלילית. פער הצמיחה ירד מ־8.97 ל־‎−10.54 נקודות אחוז ופער הרווחיות מ־3.05 ל־‎−0.57. העיצומים בינואר שיבשו את הביקוש לבדיקות ומשלוח שתוכנן לפברואר הושהה. ההפסד המיוחס לבעלים היה 154 אלף דולר. הפער עבר את סף ההיפוך ב־0.07 נקודות בלבד. גם ההבדל בתמהיל העסקים עשוי להסביר את התוצאה.",
    ),
    case(
        "0001062231",
        "American Axle",
        "Neutral in Q3 2024, negative in Q1 2025. Management had already disclosed lower volumes. Q3 sales fell from $1,551.9m to $1,504.9m but still beat peer growth by 3.33 points. Q1 sales of $1,411.3m and income of $7.1m left both gaps negative. A relative rule masked absolute weakness.",
        "ברבעון השלישי של 2024 התחזית הייתה ניטרלית וברבעון הראשון של 2025 התוצאה הייתה שלילית. ההנהלה כבר דיווחה על ירידה בכמויות. המכירות ברבעון השלישי ירדו מ־1,551.9 ל־1,504.9 מיליון דולר ועדיין פער הצמיחה מול קבוצת ההשוואה היה חיובי ב־3.33 נקודות אחוז. מכירות של 1,411.3 מיליון דולר ורווח של 7.1 מיליון דולר ברבעון הראשון הותירו שני פערים שליליים. ההשוואה היחסית הסתירה חולשה במכירות.",
    ),
    case(
        "0000884219",
        "Viad / Pursuit",
        "Neutral in Q3 2024, negative in Q1 2025. The $535m agreement to sell GES was disclosed before forecasting. Closing on 31/12/2024 shifted GES into discontinued operations. Seasonal tourism then had $37.579m in Q1 sales against $37.231m on the recast basis. The −96.14 point margin gap spans a changed business. Retain the original miss.",
        "ברבעון השלישי של 2024 התחזית הייתה ניטרלית וברבעון הראשון של 2025 התוצאה הייתה שלילית. ההסכם למכירת GES תמורת 535 מיליון דולר פורסם לפני התחזית. עם השלמת העסקה ב־31/12/2024 עברה הפעילות לסעיף פעילויות שהופסקו. המכירות בעסקי התיירות העונתיים היו 37.579 מיליון דולר מול 37.231 מיליון בהשוואה שהוצגה מחדש. פער הרווחיות של ‎−96.14 נקודות אחוז משקף גם שינוי בפעילות. הטעות המקורית נשמרה.",
    ),
]


def source(url, en, he):
    return dict(url=url, **txt(en, he))


sources = [
    source(
        "https://www.sec.gov/search-filings/edgar-application-programming-interfaces",
        "SEC filing histories and company facts",
        "רשות ניירות הערך של ארה״ב · דיווחים ונתונים",
    ),
    source(
        "https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets",
        "SEC extracts and their limits",
        "נתוני הדוחות בארה״ב ומגבלותיהם",
    ),
    source(
        "https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/financial-analysis-techniques",
        "CFA Institute · comparing financial statements",
        "מכון CFA · השוואת דוחות כספיים",
    ),
    source(
        "https://www.ifrs.org/projects/completed-projects/2022/principal-versus-agent-software-reseller-ifrs-15/tentative-agenda-decision-and-comment-letters/",
        "IFRS 15 · principal and agent",
        "תקן דיווח כספי בינלאומי 15 · ספק עיקרי או סוכן",
    ),
    source(
        "https://www.nber.org/papers/w15991",
        "Hoberg and Phillips · product markets",
        "הוברג ופיליפס · שוקי מוצרים",
    ),
    source(
        "https://www.nber.org/papers/t0327",
        "Cameron, Gelbach and Miller · shared shocks",
        "קמרון, גלבך ומילר · תלות בין קבוצות",
    ),
    source(
        "https://filings.xbrl.org/docs/api",
        "XBRL International · annual filing indexes",
        "מפתח דוחות שנתיים בינלאומיים",
    ),
    source(
        "https://www.esma.europa.eu/issuer-disclosure/electronic-reporting",
        "ESMA · European reporting format",
        "רשות ניירות הערך האירופית · דיווח דיגיטלי",
    ),
]
findings = [
    txt(
        "At most 50 unused SEC triples remained under the previous screen. Across 2021–24, the international index gave 1,091 distinct entities with timely authority dates and no recorded errors or inconsistencies. That allows at most 363 triples before peer and control checks. No untouched historical result was opened. The 500-case objective remains unmet.",
        "בבדיקה הקודמת נותרו לכל היותר 50 שלשות בארה״ב. במפתח הבינלאומי לשנים 2021–2024 נמצאו 1,091 ישויות עם תאריך מתאים של הרשות וללא שגיאות או סתירות רשומות. נותרו לכל היותר 363 שלשות לפני בדיקת ענף ושליטה. לא נפתחו תוצאות היסטוריות שמורות. היעד של 500 מקרים עדיין לא הושג.",
    ),
    txt(
        "Matched annual tags gave 140/304 hits versus 193/419 outside that screen. Q3 predicting Q1 gave 299/512 versus 159/232. Different populations preclude a causal reading. A financial check can catch a real error without improving prediction.",
        "בהתאמה בין התגים לדוח השנתי התקבלו 140 הצלחות מתוך 304 לעומת 193 מתוך 419 מחוץ לקבוצה. בתחזית לרבעון הראשון לפי השלישי התקבלו 299 מתוך 512 לעומת 159 מתוך 232. ההבדלים באוכלוסיות מונעים הסקה סיבתית. בדיקה חשבונאית עשויה לאתר שגיאות גם בלי לשפר את התחזית.",
    ),
    txt(
        "The strict joint check left no eligible expert sample. A later review reconciled sales rounding and debt definitions. With Select Water’s explicit zero debt, annual matches rose from 9 to 10 of 12, but a new severe reversal appeared. On implied Q4 reviewed peers matched 6/11 against 10/11, on Q1 both matched 9/12, on Q2 both 5/12. All were known outcomes.",
        "אחרי הבדיקה המחמירה לא נותר מדגם לשילוב הבחירה המקצועית עם בדיקת הדוחות. בדיקה נוספת הסבירה הפרשי עיגול והגדרות חוב. אישור מפורש של אפס חוב בחברת סלקט ווטר הרחיב את המדגם. ההצלחות בשנה עלו מ־9 ל־10 מתוך 12, אך נוסף היפוך חמור. ברבעון הרביעי המחושב ההשוואה המקצועית הצליחה ב־6 מתוך 11 לעומת 10 מתוך 11 במקור. ברבעון הראשון שתיהן הצליחו ב־9 מתוך 12 ובשני ב־5 מתוך 12. כל התוצאות היו מוכרות.",
    ),
    txt(
        "The two reviewers agreed on suitability in 14 of 18 pairs. Disagreements concentrated in enterprise software. An order visibility proxy improved Q1 hits from 13 to 20 on only 38 outcomes and fell behind on annual results. Neither result warrants automation.",
        "שני הבודקים הסכימו על התאמה ב־14 מתוך 18 זוגות. המחלוקות התרכזו בתוכנה לארגונים. שימוש בהתחייבויות ביצוע שנותרו העלה את מספר ההצלחות ברבעון הראשון מ־13 ל־20 מתוך 38 תוצאות בלבד ונחלש בבחינה השנתית. אין בסיס להחלטה אוטומטית.",
    ),
    txt(
        "Use management’s midpoint for sales only. Earlier corrections helped in some panels, but company-specific history did not consistently outperform a correction based on other firms. A revenue range cannot establish a margin outcome.",
        "להשאיר את אמצע טווח ההנהלה כבסיס למכירות בלבד. התאמות קודמות עזרו בחלק מהקבוצות, אך היסטוריית החברה לא גברה בעקביות על התאמה לפי חברות אחרות. טווח מכירות אינו קובע את שיעור הרווח.",
    ),
    txt(
        "Before any model change require the original validation gates, a matched gain of at least three percentage points with positive lower bounds across independent periods and linked firms, no additional severe reversals, successful replication and explicit approval.",
        "לפני שינוי מודל יש לעמוד בדרישות האימות המקוריות, להראות שיפור של שלוש נקודות אחוז לפחות באותם מקרים עם גבול תחתון חיובי בתקופות עצמאיות ובקבוצות חברות קשורות, למנוע עלייה בהיפוכים חמורים, לשחזר את התוצאה ולקבל אישור מפורש.",
    ),
]
overlap = []
for row in read(D / "overlap.csv")[:4]:
    en, he = {
        "old": ("Existing panels", "קבוצות קיימות"),
        "new": ("New registrations", "תחזיות חדשות"),
        "combined": ("All pending", "כל התחזיות הממתינות"),
        "first_time": ("New companies only", "חברות חדשות בלבד"),
    }[row["sample"]]
    overlap.append(
        dict(
            sample=row["sample"],
            n=int(row["rows"]),
            max=int(row["max_without_company_reuse"]),
            ess=round(float(row["ess_medium"]), 1),
            en=en,
            he=he,
        )
    )
if __name__ == "__main__":
    (D / "content.json").write_text(
        json.dumps(
            dict(
                decisions=decisions,
                cases=cases,
                sources=sources,
                findings=findings,
                overlap=overlap,
            ),
            ensure_ascii=False,
            indent=1,
        )
        + "\n"
    )
