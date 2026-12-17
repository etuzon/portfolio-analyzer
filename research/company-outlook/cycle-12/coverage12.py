"""One reference filing per company. Group warnings use all required members, by horizon."""

from collections import Counter
from datetime import datetime

from checkpoint12 import D, read, write

DIM = "source accounting period revenue earnings cash stability event peers".split()
FIELDS = (
    "cik name sic url basis end currency".split()
    + DIM
    + "status sales prior_sales parent consolidated ocf capex fcf note_en note_he group role".split()
)


def keyed(f):
    return {r["cik"]: r for r in read(D / f)}


def evidence():
    annual = keyed("legacy.csv")
    core = keyed("finance/companies.csv")
    registry = keyed("forward/members.csv")
    recent = keyed("forward/documents.csv")
    ids = keyed("checkpoint.csv") | registry
    events = {
        v
        for r in read(D.parent / "cycle-9/status.csv")
        for field in ("bought_out", "successor", "reverse_acquisition")
        for v in r[field].split()
    }
    out = []
    for k in sorted(ids):
        a = ids[k]
        row = dict(
            cik=k,
            name=a["name"],
            sic=a["sic"],
            currency="USD",
            status="limited",
            **dict.fromkeys(DIM, "unavailable"),
        )
        if k in core:
            row.update(core[k], basis="quarter", end="30/09/2026")
        elif k in annual:
            r = annual[k]
            row.update(r, basis="annual")
            row["end"] = datetime.strptime(r["end"], "%Y-%m-%d").strftime("%d/%m/%Y")
            missing = not all(
                r[v] for v in ("start", "prior_end", "sales", "prior_sales", "parent")
            )
            conflict = r["debt_conflict"] == "1" or any(
                r["debt_explicit"] and r[t] and float(r["debt_explicit"]) < float(r[t])
                for t in ("debt_current", "debt_noncurrent")
            )
            row.update(
                source="checked",
                accounting="review" if conflict else "unavailable",
                period="checked" if r["start"] and r["prior_end"] else "unavailable",
                cash="checked" if r["fcf"] else "unavailable",
                event="exceptional" if k in events else "unavailable",
                revenue="review" if r["sales"] and r["prior_sales"] else "unavailable",
                earnings="review" if r["parent"] else "unavailable",
                stability="review" if r["debt_explicit"] or r["debt_current"] else "unavailable",
                status="exceptional"
                if k in events
                else "insufficient"
                if missing
                else "accounting"
                if conflict
                else "limited",
                note_en="Annual statement only. Check control, debt scope and operating sales before grading.",
                note_he="נבדק הדוח השנתי בלבד. לפני הערכה יש לאמת שליטה, הגדרת חוב והכנסות מפעילות.",
            )
        else:
            r = registry[k]
            doc = recent[k]
            fy = r["form"] != "10-K"
            p = "annual_" if fy else "q3_"
            assert doc["unconfirmed"] == "0" and doc["status"] == "ok" and doc["url"] == r["source"]
            row.update(
                url=r["source"],
                currency=r["currency"],
                basis="annual" if fy else "quarter",
                end="31/12/2025" if fy else "30/09/2026",
                sales=r[p + "sales"],
                prior_sales=r[p + "prior_sales"],
                parent=r[p + "net_income"],
                consolidated=r[p + "profit_loss"],
                source="checked",
                period="checked",
                accounting="review" if int(doc["scope"]) else "unavailable",
                revenue="review",
                earnings="review",
                event="review" if int(doc["deal"]) else "unavailable",
                note_en="Sales and owner earnings tied to the filing. Economic scope, cash flow and control need separate review.",
                note_he="המכירות והרווח המיוחס לבעלים הותאמו לדוח. נדרשת בדיקה נפרדת של היקף הפעילות, התזרים והשליטה.",
            )
        out.append({k: row.get(k, "") for k in FIELDS})
    assert len(out) == 784
    write(D / "coverage.csv", out)
    print("company screens", Counter(r["status"] for r in out))


if __name__ == "__main__":
    evidence()
