"""Independent sample, financial and grade replay based on the original-accession USD extracts."""

from collections import Counter, defaultdict
from datetime import date, timedelta
from math import log

from review import (
    C3,
    C4,
    DAY,
    DIMS,
    HERE,
    MACRO,
    METRICS,
    PHASES,
    PRIMARY,
    SIGN,
    YEARS,
    data,
    evidence,
    filtered,
    history,
    label,
    records,
    same,
    score,
    spread,
    stamp,
    support,
    table,
    variants,
)
from annual import EARNINGS, REVENUE

ISO = date.fromisoformat
ACCEL = {"1-LAF", "2-ACC"}


def coincident(rows):
    # Construct the accounting key directly from the dated evidence, including zeros.
    matched = defaultdict(list)
    for key, row in rows.items():
        if row.get("reason"):
            continue
        tagged = defaultdict(list)
        for tag, start, end, value in row["facts"]:
            if end == row["end"] and start and 335 <= (ISO(end) - ISO(start)).days + 1 <= 395:
                tagged[tag].append((start, value))
        m = data(row)
        if m["margin"] is None:
            continue
        anchor = next((tagged[k][0] for k in REVENUE + EARNINGS if tagged[k]), None)
        if not anchor:
            continue
        cash = tagged["NetCashProvidedByUsedInOperatingActivities"]
        income = next((tagged[k][0] for k in EARNINGS if tagged[k]), None)
        if not cash or not income or not cash[0][0] == income[0] == anchor[0]:
            continue
        assert m["rev"] > 0
        matched[key[0], row["end"], m["rev"], income[1], cash[0][1]].append(key)
    return {
        k: sorted(c for y, c in members)
        for members in matched.values()
        if len(members) > 1
        for k in members
    }


def chronology():
    stamps = [stamp(HERE, k) for k in ("method", "shadow", "forecasts", "early", "final")]
    assert stamps == sorted(set(stamps))
    early, final = [list(table(p, "predictions").values()) for p in PHASES]
    assert max(DAY(r["deadline"]) for r in early) < min(DAY(r["as_of"]) for r in final)
    macro = {int(r["year"]): r for r in records(HERE / "conditions.csv")}
    assert set(macro) == set(YEARS["early"]) | set(YEARS["final"])
    prior = {int(r["year"]): r for c in [C3, C4] for r in records(c / "conditions.csv")}
    for year, item in macro.items():
        assert item == prior[year]
        assert DAY(item["released_et_0830"]) <= date(year, 6, 30)
        assert DAY(item["decision"]) <= date(year, 6, 30)
    MACRO.update(macro)


def sample(phase, before, previous):
    excluded, tested, *_ = previous
    trials = table(phase, "attempts")
    calls = table(phase, "predictions")
    assert tested.isdisjoint(before) and excluded.isdisjoint(k for y, k in before)
    assert set(y for y, k in before) == set(YEARS[phase])
    assert before.keys() == trials.keys()
    quarantined = coincident(before)
    flags = {}
    measures = {}
    group = defaultdict(list)
    matches = defaultdict(list)
    for key, row in before.items():
        y, cik = key
        assert ISO(row["filed"]) <= date(y, 6, 30)
        trial = trials[key]
        assert all(row[k] == trial[k] for k in ("sic", "accession", "country", "name"))
        assert trial["matching_ciks"].split() == quarantined.get(key, [])
        assert trial["filer"] == row["filer"]
        if key in quarantined:
            row = {"reason": "possible_shared_operations", "sic": row["sic"]}
        flags[key], tags = support(row)
        assert (flags[key], tags) == (trial["sales_check"], trial["supported_tags"].split()), (
            key,
            flags[key],
            trial,
        )
        m = measures[key] = data(row)
        assert trial["gaps"].split() == [metric for dim, metric in zip(DIMS, METRICS) if m[dim] is None]
        group[y, row["sic"]].append(key)
        if None not in (m["sales"], m["margin"]):
            matches[y, row["sic"]].append(key)
    predicted = set()
    for (year, sic), members in group.items():
        assert len(members) >= 3
        for i, key in enumerate(sorted(members)):
            t, m = trials[key], measures[key]
            assert t["batch"] == f"{year}-{sic}-{i // 10 + 1}"
            pool = matches[year, sic]
            if key not in pool:
                assert not t["legacy_peers"] and not t["unfiltered"] and int(t["legacy_scored"]) == 0
                assert t["reason"] == (flags[key] or "no_comparable_baseline")
                continue

            def distance(k, m=m):
                return abs(log(measures[k]["rev"] / m["rev"])), k[1]

            def names(keys):
                return [k[1] for k in keys]

            def full(k):
                return all(measures[k][metric] is not None for metric in DIMS)

            aligned = sorted(
                [k for k in pool if k != key and abs((measures[k]["end"] - m["end"]).days) <= 120],
                key=distance,
            )
            legacy = [k for k in aligned if full(k)][:3]
            assert t["legacy_peers"].split() == names(legacy)
            assert int(t["legacy_scored"]) == (full(key) and len(legacy) >= 2)
            if flags[key]:
                assert not t["unfiltered"] and t["reason"] == flags[key]
                continue
            usable = [k for k in aligned if not flags[k]]
            assert t["unfiltered"].split() == names(usable[:3])
            eligible = [k for k in usable if full(k)]
            if not full(key) or len(eligible) < 2:
                expected = (
                    "target_missing_metrics"
                    if not full(key)
                    else ("too_few_comparable" if len(usable) < 2 else "too_few_complete")
                )
                assert t["reason"] == expected and not int(t["unfiltered_scored"])
                continue
            predicted.add(key)
            c = calls[key]
            assert c["batch"] == t["batch"] and t["reason"] == "forecast"
            assert all(c[k] == t[k] for k in ("sic", "accession", "name", "country"))
            assert DAY(c["fiscal"]) == m["end"] <= DAY(c["filed"]) == ISO(before[key]["filed"])
            assert DAY(c["as_of"]) == date(year, 6, 30) and DAY(c["deadline"]) == date(
                year, 6, 30
            ) + timedelta(days=450)
            assert c["pool"].split() == sorted(names(eligible))
            base = eligible[:3]
            alt = sorted(eligible, key=lambda k: (abs(measures[k]["margin"] - m["margin"]), distance(k)))[
                :3
            ]
            assert c["peers"].split() == names(base) and c["other_group"].split() == names(alt)
            assert int(c["choice"]) == (len(eligible) > 3)
            assert int(c["changed_set"]) == (set(base) != set(alt))
            assert int(c["screened_out_peer"]) == (base != legacy)
            assert int(c["new_coverage"]) == 1 - int(t["unfiltered_scored"]) == (base != usable[:3])
            original = [m] + [measures[k] for k in base]
            alternative = [m] + [measures[k] for k in alt]
            assert score(alternative) == (float(c["other_score"]), c["margin_peers"])
            # Reuse the earlier independent checks for unchanged single-factor rules.
            variants(dict(c, closer_dates=c["margin_peers"]), original, alternative)
            cash = spread(original, "cash")
            assert c[PRIMARY] == filtered(label(original), cash)
            veto = SIGN[c["v6"]] * SIGN[c["persistence"]] == -1
            assert c["v6_veto"] == ("neutral" if veto else c["persistence"])
            assert int(c["cash_conflict"]) == (c[PRIMARY] != c["persistence"])
            accelerated = [k for k in eligible if before[k]["filer"] in ACCEL]
            assert c["filer"] == before[key]["filer"]
            assert int(c["expanded"]) == (c["filer"] not in ACCEL or len(accelerated) < 2)
            assert int(c["new_peer"]) == any(k not in accelerated for k in base)
            same(c["unemployment"], MACRO[year]["may_unemployment_sa_pct"])
            same(c["policy_upper"], MACRO[year]["fed_target_upper_pct"])
    assert predicted == calls.keys()
    print(
        phase,
        len(trials),
        "attempts",
        sum(int(r["legacy_scored"]) for r in trials.values()),
        "unscreened",
        sum(int(r["unfiltered_scored"]) for r in trials.values()),
        "nearest before completeness",
        len(calls),
        "screened",
        flush=True,
    )
    return calls, measures


def grade(phase, previous, baselines):
    before = evidence(phase, "baseline")
    calls, original = sample(phase, before, previous)
    after = evidence(phase, "actual")
    observed = {k: data(row) for k, row in after.items()}
    grades, pairs = table(phase, "grades"), table(phase, "comparisons")
    assert grades.keys() == calls.keys()
    assert after.keys() == {(y, cik) for (y, k), c in calls.items() for cik in (k, *c["peers"].split())}
    assert pairs.keys() == {k for k, v in grades.items() if v["status"] == "graded"}
    _, _, used, graded, prior_actual = previous
    assert prior_actual.isdisjoint(r["accession"] for r in after.values() if r.get("accession"))
    present = {r["cik"] for r in records(HERE / "roster-2026.csv")}
    for key, c in calls.items():
        year, cik = key
        result = grades[key]
        first, published, shifted, accessions, tags = None, [], [], [], []
        members = [key, *((year, k) for k in c["peers"].split())]
        for k in members:
            row, m, orig = after[k], observed[k], original[k]
            assert before[k]["end"] == row["baseline_end"]
            assert 0 <= (DAY(c["as_of"]) - orig["end"]).days <= 550
            if row.get("filed"):
                assert DAY(c["as_of"]) < ISO(row["filed"]) <= DAY(c["deadline"])
            fail, supporting = support(row)
            if not fail:
                if not 335 <= (m["end"] - orig["end"]).days <= 395:
                    fail = "wrong_period"
                elif None in (m["sales"], m["margin"]):
                    fail = "missing_metrics"
                elif m["older"] != row["baseline_end"]:
                    fail = "mismatched_comparison"
                elif first and abs((first - m["end"]).days) > 120:
                    fail = "misaligned_period"
            if fail:
                assert result["status"] == ("target_" if k == key else "peer_") + fail
                assert result["unavailable"] == k[1] and not result["actual"] and not result["outcome"]
                break
            first = first or m["end"]
            if m["prior"] != orig["rev"]:
                shifted.append(k[1])
            if not set(supporting).intersection(support(before[k])[1]):
                tags.append(k[1])
            published.append(ISO(row["filed"]))
            accessions.append(row["accession"])
        else:
            assert (cik, first) not in graded and prior_actual.isdisjoint(accessions)
            graded.add((cik, first))
            group = [observed[k] for k in members]
            assert result["actual"] == label(group)
            assert DAY(result["outcome"]) == first and DAY(result["first_filed"]) == published[0]
            assert published == [DAY(day) for day in result["cohort_filed"].split()]
            assert shifted == result["comparison_recast"].split()
            same(result["growth_pp"], spread(group, "sales"))
            same(result["margin_pp"], spread(group, "margin"))
            pair = pairs[key]
            assert all(pair[k] == v for r in (c, result) for k, v in r.items() if k != "unavailable")
            assert pair["outcome_accessions"].split() == accessions
            assert int(pair["unseen_group"]) == used.isdisjoint(accessions)
            assert int(pair["unseen_target"]) == (accessions[0] not in used)
            assert int(pair["unused_group"]) == (
                used.isdisjoint(accessions) and baselines.isdisjoint(accessions)
            )
            assert int(pair["changed_call"]) == (c["v6"] != c[PRIMARY])
            assert int(pair["roster_2026"]) == (cik in present)
            assert int(pair["recast"]) == bool(shifted)
            assert int(pair["other_tag"]) == bool(tags) and pair["changed_concepts"].split() == tags
            assert pair["location"] == ("US" if c["country"] == "US" else "other_or_unknown")
            assert pair["labor"] == ("slack" if float(c["unemployment"]) >= 5 else "tighter")
            assert pair["financing"] == ("higher" if float(c["policy_upper"]) >= 4 else "lower")
    print(
        phase,
        len(pairs),
        "unique new grades",
        Counter(r["status"] for r in grades.values()),
        "unexposed groups",
        sum(int(r["unseen_group"]) for r in pairs.values()),
        "never baselines",
        sum(int(r["unused_group"]) for r in pairs.values()),
        flush=True,
    )


if __name__ == "__main__":
    chronology()
    previous = history()
    current = {r["accession"] for p in PHASES for r in table(p, "attempts").values()}
    for p in PHASES:
        grade(p, previous, current)
