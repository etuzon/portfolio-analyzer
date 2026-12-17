"""Verify the accounting sensitivities and resample disjoint issuer groups."""

from collections import defaultdict
from datetime import date

from review import (
    DAY,
    HERE,
    MAIN,
    PHASES,
    PRIMARY,
    data,
    evidence,
    filtered,
    indexed,
    label,
    records,
    same,
    score,
    spread,
    table,
)
from statistics_check import intervals

FIN = HERE / "finance"
PURCHASE = "PaymentsToAcquirePropertyPlantAndEquipment"
OTHER = "PaymentsToAcquireProductiveAssets"
OPS = "NetCashProvidedByUsedInOperatingActivities"
SALES = ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet")


def stats(phase, name):
    return [r for r in records(FIN / (name + ".csv")) if r["phase"] == phase]


def alternatives(row):
    main = data(row)
    dated = {}
    for t, s, e, v in row["facts"]:
        if e == row["end"] and (
            not s or 335 <= 1 + (date.fromisoformat(e) - date.fromisoformat(s)).days <= 395
        ):
            dated.setdefault(t, (s, v))
    start, sales = next(dated[k] for k in SALES if k in dated)
    assert sales == main["rev"]
    flows = {k: v for k, (s, v) in dated.items() if s == start}
    instants = {k: v for k, (s, v) in dated.items() if not s}
    cash = flows[OPS]
    capex = abs(next(flows[k] for k in (PURCHASE, OTHER) if k in flows))
    assert cash - capex == main["fcf"]
    main.update(cfo=100 * cash / sales, investment=100 * capex / sales)
    other = abs(flows.get(OTHER, capex))
    total, short, long = (
        instants.get(k) for k in ["LongTermDebt", "LongTermDebtCurrent", "LongTermDebtNoncurrent"]
    )
    full = None not in (total, short, long) and min(short, long) >= 0
    return dict(
        base=main,
        debt=dict(main, leverage=100 * (short + long) / sales) if full else main,
        capex=dict(main, cash=(cash - other) / sales * 100),
        debt_full=full,
        debt_diff=full and total != short + long,
        capex_full=PURCHASE in flows and OTHER in flows,
        capex_diff=other != capex,
    )


def forecast(group):
    points, v6 = score(group)
    cash = filtered(label(group), spread(group, "cash"))
    return dict(score=points, v6=v6, cash_persistence=cash)


def verify_groups(phase, graded):
    neighbors = defaultdict(set)
    for r in graded:
        for k in r["peers"].split():
            neighbors[k].add(r["cik"])
            neighbors[r["cik"]].add(k)
    groups = {}
    for firm in sorted(neighbors):
        todo = [firm]
        while todo:
            node = todo.pop()
            if node not in groups:
                groups[node] = firm
                todo.extend(neighbors[node] - groups.keys())
    per_group = defaultdict(list)
    for r in graded:
        assert r["component"] == groups[r["cik"]]
        per_group[r["component"]].append(r)
    biggest = min(per_group, key=lambda k: (-len(per_group[k]), k))
    for summary in stats(phase, "shared-groups"):
        ref = summary["comparator"]
        assert summary["largest_group"] == biggest
        assert int(summary["largest"]) == len(per_group[biggest])
        assert int(summary["graded"]) == len(graded) and int(summary["all_ciks"]) == len(groups)
        assert int(summary["groups"]) == len(per_group)
        rebased = [dict(r, cik=groups[r["cik"]], v6=r[ref]) for r in graded]
        ci = intervals(rebased, PRIMARY)

        def gain(rows, ref=ref):
            return (
                100 * sum((r[PRIMARY] == r["actual"]) - (r[ref] == r["actual"]) for r in rows) / len(rows)
            )

        leave = [gain([r for r in graded if r["component"] != k]) for k in per_group]
        for k, v in dict(
            gain_pp=gain(graded),
            low_pp=ci["cik_gain_low"] * 100,
            high_pp=ci["cik_gain_high"] * 100,
            omit_low_pp=min(leave),
            omit_high_pp=max(leave),
        ).items():
            same(summary[k], v, "0.00000051")
    print(
        phase,
        len(groups),
        "distinct CIKs,",
        len(per_group),
        "connected groups, largest",
        len(per_group[biggest]),
    )


def filing_cases(phase, before, members):
    # Retain fiscal-end + annual sales coincidences even if net income or cash differed.
    by_sales = defaultdict(list)
    for k, m in members.items():
        by_sales[m["base"]["end"], m["base"]["rev"]].append(k)
    related = indexed(stats(phase, "affiliates"))
    expected = {k for bucket in by_sales.values() if len(bucket) > 1 for k in bucket}
    assert expected == related.keys()
    for k, row in related.items():
        v = members[k]["base"]
        (other,) = set(by_sales[v["end"], v["rev"]]) - {k}
        assert other[1] == row["other"]
        assert row["url"].split("/")[-2] == before[k]["accession"].replace("-", "")
        assert DAY(row["filed"]).isoformat() == before[k]["filed"] and DAY(row["fiscal"]) == v["end"]
        op = v["cfo"] * v["rev"] / 100
        peer = members[other]["base"]
        assert int(row["equal_cash"]) == (abs(op - peer["cfo"] * peer["rev"] / 100) < 1e-4)
        same(row["sales_usd_m"], v["rev"] / 1e6)
        same(row["net_usd_m"], v["margin"] * v["rev"] / 1e8)
        same(row["ocf_usd_m"], op / 1e6)
    all_identifiers = {row["cik"] for row in records(FIN / "affiliates.csv")}
    observations = table(phase, "comparisons")
    for item in stats(phase, "affiliates-impact"):
        scope = item["excluded"]
        kept = []
        for (year, cik), r in observations.items():
            ids = {cik, *r["peers"].split()}
            hits = [related[year, k] for k in ids if (year, k) in related]
            skip = {
                "none": False,
                "sales_cash": any(int(v["equal_cash"]) for v in hits),
                "both_present": any(v["other"] in ids for v in hits),
                "same_year": bool(hits),
                "all_years": bool(ids & all_identifiers),
            }
            if not skip[scope]:
                kept.append(r)
        assert int(item["kept"]) == len(kept) and int(item["removed"]) == len(observations) - len(kept)
        for m in MAIN:
            assert int(item[m]) == sum(r["actual"] == r[m] for r in kept)
    print(phase, len(related) // 2, "matched amount pairs and five exclusion scenarios checked")
    if phase == "early":
        missing_counterpart = set()
        signed = {r["url"].split("/")[-2]: r for r in records(FIN / "signed-debt.csv")}
        for k, v in members.items():
            r = before[k]
            current = {t: amount for t, s, e, amount in r["facts"] if e == r["end"] and not s}
            if current.get("LongTermDebtCurrent", 0) >= 0:
                continue
            assert not v["debt_full"] and current["LongTermDebt"] > 0
            if "LongTermDebtNoncurrent" not in current:
                missing_counterpart.add(r["accession"])
                continue
            note = signed.pop(r["accession"].replace("-", ""))
            same(note["short_term_or_current"], -current["LongTermDebtCurrent"] / 1e6)
            same(note["noncurrent"], current["LongTermDebtNoncurrent"] / 1e6)
            same(note["total_usd_m"], current["LongTermDebt"] / 1e6)
            assert (
                current["LongTermDebt"]
                == current["LongTermDebtNoncurrent"] - current["LongTermDebtCurrent"]
            )
        assert not signed
        assert missing_counterpart == {"0001193125-13-233505", "0001193125-13-109839"}
        return
    assert data(before[2025, "0000087347"])["leverage"] is None
    assert data(before[2025, "0001320695"])["cash"] is None
    after = evidence(phase, "actual")
    life = observations[2025, "0001869198"]
    ids = [life["cik"], *life["peers"].split()]
    for kind, source in (("baseline", before), ("outcome", after)):
        group = []
        entries = [r for r in records(FIN / "filings-inputs.csv") if r["kind"] == kind]
        assert [r["cik"] for r in entries] == ids
        for row in entries:
            k = 2025, row["cik"]
            original = source[k]
            v = members[k]["base"] if kind == "baseline" else data(original)
            assert original["accession"] == row["accession"]
            same(row["sales"], v["rev"] / 1e6)
            same(row["prior_sales"], v["prior"] / 1e6)
            same(row["income"], v["margin"] * v["rev"] / 1e8)
            if kind == "baseline":
                same(row["debt"], v["leverage"] * v["rev"] / 1e8)
                same(row["ocf"], v["cfo"] * v["rev"] / 1e8)
                same(row["capex"], v["investment"] * v["rev"] / 1e8)
            group.append(v)
        assert label(group) == "positive"
        if kind == "baseline":
            assert spread(group, "cfo") > 0 and forecast(group)[PRIMARY] == "neutral"
            amount = group[0]["fcf"] + 207421000 + 15577000
            assert amount == 273580000
            company = [dict(group[0], cash=100 * amount / group[0]["rev"]), *group[1:]]
            assert forecast(company)[PRIMARY] == "positive"


def check(phase):
    before = evidence(phase, "baseline")
    calls = table(phase, "predictions")
    grades = table(phase, "grades")
    audit = indexed(stats(phase, "calls"))
    assert calls.keys() == audit.keys() == grades.keys()
    selected = {(year, k) for (year, cik), c in calls.items() for k in [cik, *c["peers"].split()]}
    members = {key: alternatives(before[key]) for key in selected}
    for (year, cik), call in calls.items():
        keys = [(year, k) for k in [cik, *call["peers"].split()]]
        group = [members[k]["base"] for k in keys]
        r = audit[year, cik]
        assert r["actual"] == grades[year, cik]["actual"]
        assert all(r[k] == call[k] for k in (*MAIN, "score", "v6_veto", "accession", "peers"))
        for tag, source in [
            ("growth", "sales"),
            ("margin", "margin"),
            ("operating_cash", "cfo"),
            ("capex", "investment"),
            ("fcf", "cash"),
        ]:
            same(r[tag + "_gap_pp"], spread(group, source), "0.00000051")
        prior = label(group)
        assert int(r["v6_opposes"]) == ({prior, r["v6"]} == {"positive", "negative"})
        conflict = filtered(prior, spread(group, "cfo")) != prior
        after = prior != r[PRIMARY]
        state = {
            (True, True): "before_capex_too",
            (False, True): "after_capex_only",
            (True, False): "before_capex_only",
            (False, False): "neither",
        }
        assert r["conflict"] == state[conflict, after]
        for alt in ["debt", "capex"]:
            for suffix in ["full", "diff"]:
                col = alt + "_" + suffix
                assert int(r[col]) == members[year, cik][col]
                assert int(r["group_" + col]) == any(members[k][col] for k in keys)
            for k, v in forecast([members[key][alt] for key in keys]).items():
                assert str(v) == r[alt + "_" + k], (year, cik, k, v, r[alt + "_" + k])
    filing_cases(phase, before, members)
    all_rows = list(audit.values())
    verify_groups(phase, [r for r in all_rows if r["actual"]])
    for item in stats(phase, "sensitivity"):
        alt = item["input"]
        for tag, prefix in [("target", ""), ("group", "group_")]:
            for flag in ["full", "diff"]:
                assert int(item[tag + "_" + flag]) == sum(
                    int(r[prefix + alt + "_" + flag]) for r in all_rows
                )
        for k in ("score", "v6", PRIMARY):
            assert int(item["changed_" + k]) == sum(r[k] != r[alt + "_" + k] for r in all_rows)
    for item in stats(phase, "diagnosis"):
        name = item["subset"]

        def include(r, name=name):
            differs = r[PRIMARY] != r["persistence"]
            if name in ("positive", "negative"):
                return differs and r["persistence"] == name
            if name == "opposite_v6":
                return bool(int(r["v6_opposes"]))
            return name == "all" or (differs and name == "conflict") or name == r["conflict"]

        sample = [r for r in all_rows if include(r)]
        use = [r for r in sample if r["actual"]]
        assert len(sample) == int(item["calls"]) and len(use) == int(item["graded"])
        assert int(item["issuers"]) == len({r["cik"] for r in use})
        for name in (*MAIN, "v6_veto"):
            assert int(item[name]) == sum(r[name] == r["actual"] for r in use)
            assert int(item[name + "_reversals"]) == sum(
                {r[name], r["actual"]} == {"positive", "negative"} for r in use
            )
        changed = [r for r in use if r[PRIMARY] != r["persistence"]]
        wins = sum(r[PRIMARY] == r["actual"] for r in changed)
        losses = sum(r["persistence"] == r["actual"] for r in changed)
        assert [int(item[k]) for k in ("gained", "lost", "neither")] == [
            wins,
            losses,
            len(changed) - wins - losses,
        ]


if __name__ == "__main__":
    for phase in PHASES:
        check(phase)
