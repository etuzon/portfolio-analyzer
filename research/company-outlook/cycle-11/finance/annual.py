"""Reproduce FY25 v6 and quarter additions directly from audited 10-K / 10-Q amounts."""

from decimal import Decimal as D
from statistics import median

from audit import amount, gap, normalize
from extracts import HERE, P, rows, save, tables

W = (12, 10, 10, 5, 2, 1, 5)
S = (20, 30, 20, 15, 30, D(".8"), 5)


def score(x):
    return "positive" if x >= 65 else "negative" if x < 35 else "neutral"


def points(v, w, s):
    return round(min(D(w), max(D(0), D(w) / 2 * (1 + v / s))), 1)


def metrics(r, p=False):
    n1, n0 = (
        (r["group25"], r["group24"])
        if p and r["explicit"]
        else (r["income25"], r["income24"])
    )
    s1, s0 = r["sales25"], r["sales24"]
    assert n0 > 0 and s0 > 0 and s1 > 0
    return (
        100 * (s1 / s0 - 1),
        100 * (n1 / n0 - 1),
        100 * n1 / s1,
        100 * (r["cfo"] - abs(r["capex"])) / s1,
        -100 * r["debt"] / s1,
        r["ca"] / r["cl"],
        100 * (n1 / s1 - n0 / s0),
    )


def forecasts(members, p=False):
    group = [metrics(r, p) for r in members]
    pp = [points(z[0] - median(z[1:]), w, s) for z, w, s in zip(zip(*group), W, S)]
    qg = points(gap(members, "growth"), 12, 20)
    qm = points(gap(members, "margin"), 10, 20)
    return {
        "annual_parts": " ".join(str(x) for x in pp),
        **{
            k: round((sum(pp) + term) * 100 / den, 1)
            for k, term, den in [
                ("v6", 0, 45),
                ("growth", qg, 57),
                ("margin", qm, 55),
                ("both", qg + qm, 67),
            ]
        },
    }


def profile(t, q, src):
    k = src["cik"]
    acc = src["accession"]
    first = t[acc, "2025-01-01", "2025-12-31"]
    before = t[acc, "2024-01-01", "2024-12-31"]
    now = t[acc, "", "2025-12-31"]
    s1, s0 = amount(first), amount(before)
    assert D(q["annual_sales"]) == s1
    ni1 = first["NetIncomeLoss"]
    if k == "0002065708":
        assert "NetIncomeLoss" not in before and before["ProfitLoss"] == 134801000
        ni0 = before["ProfitLoss"]
    else:
        ni0 = before["NetIncomeLoss"]
    nt1, nt0 = first.get("ProfitLoss"), before.get("ProfitLoss")
    explicit = int(None not in [nt1, nt0])
    if explicit:
        assert nt0 > 0
    debt = now.get("LongTermDebt")
    if debt is None:
        debt = now["LongTermDebtCurrent"] + now["LongTermDebtNoncurrent"]
    capex = (
        "PaymentsToAcquirePropertyPlantAndEquipment"
        if "PaymentsToAcquirePropertyPlantAndEquipment" in first
        else "PaymentsToAcquireProductiveAssets"
    )
    return {
        "target": src["target"],
        "cik": k,
        "name": src["name"],
        "accession": acc,
        "sales25": s1,
        "sales24": s0,
        "income25": ni1,
        "income24": ni0,
        "group25": nt1,
        "group24": nt0,
        "explicit": explicit,
        "cfo": first["NetCashProvidedByUsedInOperatingActivities"],
        "capex": first[capex],
        "capex_tag": capex,
        "debt": debt,
        "ca": now["AssetsCurrent"],
        "cl": now["LiabilitiesCurrent"],
        "growth": D(q["growth"]),
        "margin": D(q["margin"]),
        "url": src["url"],
    }


def verify():
    t = tables("annual")
    q = {r["cik"]: r for r in rows(HERE / "members.csv")}
    docs = [profile(t, q[r["cik"]], r) for r in rows(HERE / "annual-sources.csv")]
    by_id = {r["cik"]: r for r in docs}
    checks = []
    for panel in ("forward", "forwardMix"):
        for f in rows(P / (panel + ".csv")):
            members = [by_id[k] for k in [f["cik"], *f["peers"].split()]]
            assert " ".join(a["accession"] for a in members) == f["annual_accessions"]
            base = forecasts(members)
            alt = forecasts(members, True)
            assert list(map(D, base["annual_parts"].split())) == list(
                map(D, f["annual_parts"].split())
            ), (f["name"], base["annual_parts"], f["annual_parts"])
            for k in ("v6", "growth", "margin", "both"):
                assert base[k] == D(f[k + "_score"]) and score(base[k]) == f[k], (
                    f["name"],
                    k,
                    f[k + "_score"],
                    base[k],
                )
            checks.append(
                dict(
                    panel=panel,
                    target=f["cik"],
                    name=f["name"],
                    **base,
                    partial_score=alt["v6"],
                    partial_parts=alt["annual_parts"],
                    v6_direction=score(base["v6"]),
                    partial_direction=score(alt["v6"]),
                    explicit_members=sum(m["explicit"] for m in members),
                    strict_score=alt["v6"]
                    if all(m["explicit"] for m in members)
                    else None,
                )
            )
    assert len(docs) == 45 and len(checks) == 15
    save("annual-members.csv", map(normalize, docs))
    save("annual-comparisons.csv", map(normalize, checks))


if __name__ == "__main__":
    verify()
