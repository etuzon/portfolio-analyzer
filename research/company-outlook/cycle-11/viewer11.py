"""Report inputs from immutable records and reviewer explanations."""

import json
from pathlib import Path

from inputs11 import ledger, read


def psv(n):
    return [r.split("|") for r in Path(n + ".psv").read_text().splitlines() if r]


def nums(r):
    return {
        k: (
            v
            if k in ("dataset", "id", "base", "measure")
            else None
            if v == ""
            else int(v)
            if v.isdigit()
            else float(v)
        )
        for k, v in r.items()
    }


def sets():
    allvals = [nums(r) for r in read("metrics.csv")]
    for ds in dict.fromkeys(r["dataset"] for r in allvals):
        metrics = [r for r in allvals if r["dataset"] == ds]
        m = metrics[0]
        if ds in ["annual", "q1"]:
            en, he = (
                ("US · Annual", "ארה״ב · שנתי")
                if ds == "annual"
                else ("US · Next Q1", "ארה״ב · רבעון ראשון")
            )
            conf = [
                "Count how often annual persistence and nine months agree with the reference. Rates estimated from 2012–18 are compared with 2020–25.",
                "נבדק כמה משתי השיטות, חזרה על השנה הקודמת ותשעה חודשים, מסכימות עם תחזית הבסיס. שיעורי הצלחה מהשנים 2012–2018 הושוו לתוצאות בשנים 2020–2025.",
            ]
            why = (
                [
                    "Known outcomes for the year already nearing its end on 12 December. Nine months are already included in the result. This is a same-year estimate.",
                    "תוצאות ידועות לשנה שכבר עמדה להסתיים ב־12 בדצמבר. נתוני תשעה חודשים כלולים בתוצאה השנתית. זהו אומדן לשנה השוטפת.",
                ]
                if ds == "annual"
                else [
                    "Known outcomes for January–March after the December forecast. The reference repeats Q3. Annual v6 is a cross-horizon comparison.",
                    "תוצאות ידועות לינואר–מרץ אחרי תחזית דצמבר. תחזית הבסיס חוזרת על הרבעון השלישי. המודל השנתי נועד לטווח אחר.",
                ]
            )
            why[0] += (
                " Proposed peers use similar business descriptions in annual reports. The original outcome group stays fixed."
            )
            why[1] += (
                " העמיתות המוצעות דומות בתיאור הפעילות בדוחות השנתיים. התוצאה נמדדת תמיד מול הקבוצה המקורית."
            )
        else:
            year = ds[1:]
            conf = [
                "Count how many of the two single-peer signals agree with the original pair. No probabilities were fitted.",
                "מספר ההשוואות מול עמיתה אחת שמסכימות עם התחזית מול השתיים יחד. לא נאמדו הסתברויות.",
            ]
            if ds.startswith("f"):
                en, he = "Global · FY" + year, "בין־לאומי · " + year
                why = [
                    f"Foreign issuers, FY{year} baseline to FY{int(year) + 1}. Historical results computed from isolated records. Currency and accounting taxonomy match within each group.",
                    f"חברות זרות, משנת הבסיס {year} לשנת {int(year) + 1}. תוצאות עבר חושבו מנתונים שהופרדו מראש. המטבע ושיטת הדיווח זהים בתוך כל קבוצה.",
                ]
            else:
                en, he = "Q2 → Q3 · " + year, "מרבעון שני לשלישי · " + year
                why = [
                    f"Additional historical test in {year}. The original Q2 represents April–June. The target is July–September. No eligible group remained in 2019. Small and highly selected.",
                    f"בדיקת עבר נוספת בשנת {year}. הרבעון השני כולל את אפריל–יוני והיעד הוא יולי–ספטמבר. בשנת 2019 לא נותרה קבוצה מתאימה. זהו מדגם קטן וסלקטיבי.",
                ]
            why[0] += (
                " Proposed peers match on prior net fixed assets relative to total assets. Each grade needs the original peers. These mechanical results require source review."
            )
            why[1] += (
                " העמיתות המוצעות נבחרו לפי היחס הקודם בין רכוש קבוע נטו לכלל הנכסים. התוצאה מחייבת את העמיתות המקוריות. החישובים דורשים בדיקה מול הדוחות."
            )
        yield dict(
            id=ds,
            base=m["base"],
            attempts=m["attempts"],
            graded=m["graded"],
            metrics=metrics,
            bands=[
                nums(r)
                for r in read("bands.csv")
                if r["dataset"] == ds and r["measure"] == "tier"
            ],
            why=why,
            confidence=conf,
            en=en,
            he=he,
        )


def index(cik, acc):
    return f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}/{acc}-index.htm"


def cases():
    inp = {(r["year"], r["cik"]): r for r in read("inputs.csv")}
    origins = {(r["year"], r["cik"]): r for r in ledger()}
    orig = {
        (m, r["year"], r["cik"]): r
        for m, cy in [("annual", 7), ("q1", 8)]
        for r in read(f"../cycle-{cy}/final-grades.csv")
    }
    samples = {(k, y, m): [en, he] for k, y, m, en, he in psv("examples")}
    sources = read("case-sources.csv")
    docs = {
        (r["year"], r["cik"]): r["url"]
        for r in read("documents.csv") + read("extra.csv")
    }
    q = [v for v in read("replay.csv") if v["year"] >= "2020"] + [
        v for v in read("calls.csv") if v["mode"] == "open"
    ]
    assert len(q) == 1777
    for r in sorted(q, key=lambda v: (v["cik"], v["year"], v["mode"]) not in samples):
        k, y, m = r["cik"], r["year"], r["mode"]
        rec = inp[y, k]
        old = orig.get((m, y, k))
        signed = origins[y, k]
        isann = m == "annual"
        refs = [docs[y, k], index(k, rec["q"])]
        if (k, y, m) in samples:
            why = samples[k, y, m][:]
            refs = [
                z["url"]
                for z in sources
                if z["target"] == k and z["year"] == y and z["mode"] == m
            ]
        elif old:
            why = (
                [
                    f"Annual v6 scored {signed['v6_score']} out of 100.",
                    f"ציון המודל השנתי היה {signed['v6_score']} מתוך 100.",
                ]
                if isann
                else [
                    f"Q3 growth and margin gaps were {float(signed['input_g3']):+.2f} and {float(signed['input_m3']):+.2f} percentage points.",
                    f"פערי הצמיחה והרווחיות ברבעון השלישי היו {float(signed['input_g3']):+.2f} ו־{float(signed['input_m3']):+.2f} נקודות אחוז.",
                ]
            )
        else:
            why = [
                "The proposal ranks annual business descriptions within the same industry. No replacement means insufficient text evidence for a full set.",
                "ההצעה מדרגת חברות באותו ענף לפי תיאור הפעילות בדוח השנתי. היעדר הצעה משמעו שאין תיאורים מתאימים לקבוצה מלאה.",
            ]
        if old and r["actual"]:
            p = "annual" if isann else "actual"
            g, a = float(old[p + "_growth"]), float(old[p + "_margin"])
            why[0] += (
                f" Outcome gaps versus the original peers were {g:+.2f} points for sales growth and {a:+.2f} for net margin."
            )
            why[1] += (
                f" בתוצאה מול העמיתות המקוריות היה פער של {g:+.2f} נקודות אחוז בצמיחת המכירות ושל {a:+.2f} נקודות אחוז בשיעור הרווח הנקי."
            )
            act = old["annual_filings" if isann else "q1_accessions"].split()[0]
            if (k, y, m) not in samples:
                refs.append(index(k, act))
        elif old:
            why[0] += (
                " The full original group lacks a comparable outcome. The call remains ungraded."
            )
            why[1] += " אין תוצאה בת השוואה לכל הקבוצה המקורית. התחזית נותרה ללא ציון."

        def names(key):
            return [inp[y, i]["name"] for i in r[key].split()]

        yield dict(
            dataset="forward" if m == "open" else m,
            name=r["name"],
            year=int(y),
            cik=k,
            sic=r["sic"],
            peers=names("peers"),
            proposed=names("proposed"),
            base=r["v6" if isann else "third"],
            normalized=r["normalized"] or None,
            peer=r["peer"] or None,
            combined=r["combined"] or None,
            actual=r.get("actual") or None,
            why=why,
            links=refs,
        )


notes = [
    [
        "A positive result requires growth and margin above the original medians by more than 1 and 0.5 percentage points. Both below the opposite limits give negative. All other complete results are neutral.",
        "תוצאה חיובית דורשת צמיחה ושיעור רווח מעל החציונים המקוריים ביותר מנקודת אחוז אחת וחצי נקודת אחוז בהתאמה. שני פערים שליליים מעבר לספים נותנים תוצאה שלילית. שאר התוצאות המלאות ניטרליות.",
    ],
    [
        "Partial normalization changes only explicit profit figures. Annual comparisons require both years. Missing group figures retain the original proxy. Tuya’s cash flow tag omitted a minus sign, so blindly preferring it made the forecast worse.",
        "בהתאמה החלקית מחליפים רווח רק כשהוא מופיע במפורש, ובדוחות שנתיים נדרשים נתונים לשתי השנים. אחרת נשמר הנתון המקורי. בתג התזרים של טויה נשמט סימן מינוס והעדפת התג החמירה את הטעות.",
    ],
    [
        "The known Q1 replay lost 25 correct calls with text peers and two with partial adjustment. Requiring full agreement avoided 24 reversals but left out 267 correct calls. No abstention earns credit.",
        "בבדיקת העבר לרבעון הראשון בחירת עמיתות לפי תיאור הפעילות הפחיתה 25 הצלחות וההתאמה החלקית הפחיתה שתיים. דרישה להסכמה מלאה מנעה 24 היפוכים אך ויתרה על 267 תחזיות נכונות. הימנעות אינה נחשבת הצלחה.",
    ],
    [
        "Cycle 10 suggested 915 independent pairs for a three-point gain. The US text tests suggest about 989 annual or 1,139 quarterly pairs. Changes in correctness under partial normalization were too rare to support that gain at the observed rates.",
        "בסבב 10 נאמד צורך ב־915 זוגות בלתי תלויים לשיפור של שלוש נקודות אחוז. בבדיקת בחירת העמיתות לפי תיאורי פעילות האומדן הוא 989 זוגות שנתיים או 1,139 רבעוניים. בהתאמת הרווח החלקית השתנתה נכונות התחזית לעיתים רחוקות מדי לשיפור כזה בשיעורים שנצפו.",
    ],
    [
        "New registration used the same economic period. The original and new targets and outcome peers do not overlap by SEC identifier. Industry links, shared owners and revisions can still undermine independence.",
        "התחזיות החדשות נרשמו באותה תקופה כלכלית. אין חפיפה במזהי החברות והעמיתות המקוריות בין הקבוצות החדשות לקודמות. קשרים ענפיים, בעלים משותפים ותיקונים בדוחות עדיין עלולים לפגוע באי־התלות.",
    ],
]
ranks = [
    (
        "Keep annual v6 and the current validation rules",
        "לשמור על המודל השנתי ועל כללי האימות הקיימים",
        3,
        3,
        1,
        1,
    ),
    (
        "Reconcile dates, ownership, sales and earnings before grading",
        "לבדוק תאריכים, בעלות, הכנסות ורווח לפני מתן ציון",
        3,
        3,
        2,
        1,
    ),
    (
        "Track evidence gaps separately from direction",
        "להציג פערי מידע בנפרד מכיוון התחזית",
        3,
        2,
        2,
        1,
    ),
    (
        "Expand prospective tests across independent periods",
        "להרחיב את הבדיקה לתקופות בלתי תלויות",
        3,
        3,
        3,
        1,
    ),
    (
        "Withhold on unresolved basis or unsuitable peers. Test broader abstention separately",
        "להימנע מחיזוי כשבסיס הדיווח או התאמת העמיתות אינם ברורים ולבחון בנפרד כללים רחבים יותר",
        2,
        2,
        2,
        2,
    ),
    (
        "Keep the standalone quarter in a separate study",
        "להמשיך לבדוק רבעון יחיד במחקר נפרד",
        2,
        2,
        2,
        2,
    ),
    (
        "Review peer suitability manually. Do not automate swaps",
        "לבדוק התאמה עסקית ידנית ולהימנע מהחלפה אוטומטית",
        2,
        2,
        3,
        2,
    ),
    (
        "Defer confidence probabilities and automatic income substitution",
        "לדחות הצגת הסתברויות והחלפה אוטומטית של נתוני רווח",
        1,
        1,
        3,
        3,
    ),
]


def build():
    return dict(
        models=[dict(id=i, en=en, he=he) for i, en, he in psv("labels")],
        sets=list(sets()),
        cases=list(cases()),
        notes=notes,
        sources=[dict(en=en, he=he, url=url) for en, he, url in psv("references")],
        recommendations=[
            dict(en=a, he=b, benefit=c, evidence=d, cost=e, risk=f)
            for a, b, c, d, e, f in ranks
        ],
    )


if __name__ == "__main__":
    Path("data.json").write_text(
        json.dumps(build(), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    )
