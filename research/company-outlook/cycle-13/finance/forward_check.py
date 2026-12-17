"""Post-lock overlap and three both-period interest sensitivities using only Q3 inputs."""

from collections import Counter, defaultdict
from decimal import Decimal as D

from archive import ARCHIVE, FORWARD, HERE, INTEREST, O, check, extract, load, records, root, save, txt
from controls import combine, amount

# Transcribed from the current and prior nine-month columns of the same original Q3 filings.
# Pre-income expense after capitalized costs. This is an accounting basis, not cash payable.
BRIDGES = {
    "0001001614": (480934, 294703, 19858, 23438, 641, 477, 1000),
    "0001590895": (8803, 8570, 1722, 1751, -2, -4, 1000000),
    "0001637880": (1247650, 1223633, 138045, 144278, -5227, -16951, 1000),
}


def classify(x):
    return "up" if x > D("0.2500000001") else "down" if x < D("-0.2500000001") else "flat"


def sensitivity(k, r, row):
    s, last, a, b, add, before, unit = BRIDGES[k]
    for key, x in zip(["ytd", "prev_ytd", "interest", "prev_interest"], [s, last, a, b]):
        check(amount(r[key]) == x * unit, (k, key))
    original = 100 * (D(b) / last - D(a) / s)
    other = 100 * (D(b + before) / last - D(a + add) / s)
    check(classify(original) == row["call"] and abs(original - D(row["change"])) < D("1e-20"), k)
    check((a + add) * unit == amount(row["alternative"]), k)
    return dict(
        cik=k, name=row["name"], currency="USD", revenue_2026=s * unit, revenue_2025=last * unit,
        charge_2026=a * unit, charge_2025=b * unit, adjustment_2026=add * unit, adjustment_2025=before * unit,
        other_2026=(a + add) * unit, other_2025=(b + before) * unit,
        original_change_pp=original, adjusted_change_pp=other,
        frozen=row["call"], alternative=classify(other), url=r["url"],
    )


def run():
    docs = {r["cik"]: r for r in records(FORWARD / "documents.csv")}
    costs = {r["cik"]: r for r in records(HERE / "decisions.csv") if r["control"] == "interest"}
    sources = {r["cik"]: r for r in records(HERE / "sources.csv")}
    values = {r["cik"]: r for r in records(HERE.parent / "amounts.csv")
              if r["sample"] == "pending" and r["year"] == "2026" and r["period"] == "Q3"}
    forwards = [r for r in records(HERE.parent / "forward.csv") if r["indicator"] == "interest"]
    q1 = {r["cik"]: r for r in forwards if r["horizon"] == "q1"}
    fy = {r["cik"]: r for r in forwards if r["horizon"] == "fy"}
    check(len(values) == len(q1) == len(fy) == 181 and set(q1) == set(fy) == set(values), "coverage")
    out, adjusted = [], []
    for k, r in sorted(values.items()):
        f, y, doc = q1[k], fy[k], docs[k]
        check(f["call"] == y["call"] and f["change"] == y["change"], k)
        check(r["url"] == doc["url"] == f["source"] == y["source"] and r["acc"].replace("-", "") in r["url"], k)
        if k in sources:
            check(doc["sha256"] == sources[k]["sha256"] and r["acc"] == sources[k]["accession"], k)
            for field in ("interest", "cash"):
                check(amount(r[field]) == amount(sources[k][field]), (k, field))
        else:
            # Six previously archived legacy inputs beyond the planned 572-company sample.
            items = defaultdict(list)
            for item in extract(root(load(ARCHIVE / doc["path"], doc["sha256"])), k):
                items[item["tag"]].append(item)
            for field, tag in (("interest", INTEREST), ("cash", O)):
                check(combine(items[tag])[0] == amount(r[field]), (k, field))
        c = costs.get(k, {})
        row = dict(cik=k, name=f["name"], cohort=f["cohort"], call=f["call"], reason=f["reason"],
                   change=f["change"], corroborated=f["corroborated"], amount=r["interest"],
                   reviewed=c.get("decision", ""), basis=c.get("reason", ""), alternative=c.get("alternative", ""),
                   member_of_572=int(k in sources), url=r["url"])
        out.append(row)
        if k in BRIDGES:
            b = sensitivity(k, r, row)
            body = txt(root(load(ARCHIVE / doc["path"], doc["sha256"])).find("{*}body"))
            for v in BRIDGES[k][:-1]:
                check(f"{abs(v):,}" in body, (k, v))
            adjusted.append(b)
    save("forward_review.csv", out)
    save("interest_sensitivity.csv", adjusted)
    print("Current interest checks on issued calls", Counter(r["reviewed"] for r in out if r["call"]))
    print("Prior-column corroboration and mismatch", Counter(r["reviewed"] for r in out if r["call"] and r["corroborated"] == "1"))


if __name__ == "__main__":
    run()
