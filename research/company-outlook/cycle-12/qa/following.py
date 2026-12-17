"""Test the same-year origin and following-year outcomes on the same exposed archive."""

from collections import defaultdict
from support import *
from dependence import disjoint
from registration import verify


def amounts(x):
    if not x.get("accession"):
        return "no_original"
    y = x["year"]
    if (
        x["report_date"] != str(y) + "-12-31"
        or x["fiscal_year"] != y
        or not str(y + 1) + "-01-01" <= x["filed"] <= str(y + 1) + "-06-30"
    ):
        return "window"
    allowed = {
        "SalesRevenueNet",
        "Revenues",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
    }
    sales = allowed | {"RevenueFromContractWithCustomerIncludingAssessedTax"}
    table = defaultdict(lambda: defaultdict(set))
    for t, s, e, v in x["facts"]:
        for j in [y, y - 1]:
            if (
                s == str(j) + "-01-01"
                and e == str(j) + "-12-31"
                and t in sales | {"NetIncomeLoss"}
            ):
                table[j][t].add(Decimal(str(v)))
    current, prior = table[y], table[y - 1]

    def value(d):
        vals = {z for t in sales for z in d.get(t, [])}
        if len(vals) == 1 and min(vals) > 0:
            return min(vals)

    a, b = value(current), value(prior)
    if not a:
        return "sales"
    if len(current["NetIncomeLoss"]) != 1:
        return "earnings"
    if not b:
        return "sales"
    if not allowed & current.keys() & prior.keys():
        return "basis"
    return (a, b, min(current["NetIncomeLoss"]), x["accession"])


def verify_outcomes():
    verify(C / "future_year.sha256", C)
    with gzip.open(C.parent / "cycle-7/final-annual.jsonl.gz") as f:
        source = {(r["year"], r["cik"]): amounts(r) for r in map(json.loads, f)}
    assert len(source) == 850
    key = lambda x: (x["year"], x["cik"])
    new = {key(x): x for x in read("following.csv")}
    lags = {key(r): r for r in read("lag_calls.csv") if r["horizon"] == "q1"}
    prior = 0
    extra = 0
    groups = []
    for r in read("experiments.csv"):
        if r["horizon"] != "annual" or r["year"] < "2020":
            continue
        ids = [r["cik"], *r["peers"].split()]
        for lag in [0, 1]:
            if lag and r["year"] == "2025":
                continue
            y = int(r["year"]) + lag
            facts = [source.get((y, k), "missing_roster") for k in ids]
            missing = " ".join(
                k + "_" + v for k, v in zip(ids, facts) if isinstance(v, str)
            )
            predicted = "" if missing else group_label([x[:3] for x in facts])
            if not lag:
                if r["actual"]:
                    assert predicted == r["actual"]
                    prior += 1
                elif predicted:
                    extra += 1
                continue
            v = new.pop(key(r))
            l = lags[key(r)]
            for t, z in v.items():
                if t in ("horizon", "disposition", "reference", "actual"):
                    continue
                if t in r:
                    assert z == r[t], (t, key(r))
                elif t in l:
                    assert z == l[t], (t, key(r))
            assert v["reference"] == r["nine"] and v["actual"] == predicted
            assert v["disposition"] == (missing or "graded")
            if missing:
                assert (
                    not v["accessions"]
                    and not v["observed_growth"]
                    and not v["observed_margin"]
                )
            else:
                groups.append(frozenset(ids))
                assert v["accessions"].split() == [x[-1] for x in facts]
                close(v["observed_growth"], gap([100 * s / b for s, b, n, a in facts]))
                close(v["observed_margin"], gap([100 * n / s for s, b, n, a in facts]))
    assert not new and prior == 723
    print(
        "Following year. Concurrent grades",
        prior,
        "extra on concurrent mechanical basis",
        extra,
        "grades",
        len(groups),
        "components and disjoint ceiling",
        disjoint(groups),
    )


if __name__ == "__main__":
    verify_outcomes()
