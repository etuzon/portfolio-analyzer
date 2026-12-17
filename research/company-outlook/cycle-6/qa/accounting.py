"""Replay all financial eligibility and labels from original accession statements."""

from collections import Counter, defaultdict
from datetime import date, timedelta
from math import log

from review6 import (
    C3,
    C4,
    DAY,
    HERE,
    PHASES,
    PERIODS,
    PRIMARY,
    cutoff,
    data,
    eligibility,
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
from annual import DIMS, MACRO, METRICS

ISO = date.fromisoformat


def chronology():
    times = [
        stamp(HERE, x)
        for x in ("controls", "method", "shadow", "forecasts", "early", "final")
    ]
    assert times == sorted(set(times))
    assert cutoff(201912) + timedelta(days=450) < cutoff(202106)
    prior = {
        int(r["year"]): r
        for folder in (C3, C4)
        for r in records(folder / "conditions.csv")
    }
    current = {int(r["period"]): r for r in records(HERE / "conditions.csv")}
    assert sorted(current) == PERIODS
    for slot, r in current.items():
        y, m = divmod(slot, 100)
        assert int(r["labor_month"]) == m - 1
        assert all(DAY(r[k]) <= cutoff(slot) for k in ("release", "decision"))
        MACRO[slot] = dict(
            may_unemployment_sa_pct=r["unemployment"], fed_target_upper_pct=r["policy"]
        )
        if m == 6:
            assert all(float(prior[y][k]) == float(v) for k, v in MACRO[slot].items())


def sample(phase, before, previous):
    trials = table(phase, "attempts")
    main = table(phase, "predictions")
    extra = table(phase, "extra-predictions")
    assert main.keys().isdisjoint(extra)
    flags, values = {}, {}
    by_sic, matching = defaultdict(list), defaultdict(list)
    reserved = set()
    for key, row in before.items():
        slot, k = key
        assert (slot < 202000) == (phase == "early") and slot in PERIODS
        assert ISO(row["filed"]) <= cutoff(slot)
        assert eligibility(k, ISO(row["roster_end"]), previous) == (
            False,
            row["peer_only"],
        )
        if row["peer_only"]:
            reserved.add(key)
        else:
            by_sic[slot, row["sic"]].append(key)
        m = values[key] = data(row)
        if m.get("rev") and m["rev"] > 0:
            matching[slot, row["sic"], m["end"], m["rev"]].append(key)
    duplicates = {
        k: sorted(i[1] for i in keys)
        for keys in matching.values()
        if len(keys) > 1
        for k in keys
    }
    assert before.keys() - reserved == trials.keys()
    pool = defaultdict(list)
    for key, row in before.items():
        if key in duplicates:
            row = {"reason": "matching_sales"}
            values[key] = data(row)
        flags[key], tags = support(row)
        m = values[key]
        if None not in (m["sales"], m["margin"]):
            pool[key[0], row["sic"]].append(key)
        if key not in reserved:
            t = trials[key]
            assert all(
                t[k] == before[key][k]
                for k in ("accession", "sic", "country", "name", "filer")
            )
            assert t["matching_ciks"].split() == duplicates.get(key, [])
            assert (
                t["sales_check"] == flags[key] and t["supported_tags"].split() == tags
            ), (key, t, flags[key])
            assert t["gaps"].split() == [
                n for d, n in zip(DIMS, METRICS) if m[d] is None
            ], (key, t, m)
    complete = {k for k, m in values.items() if all(m[d] is not None for d in DIMS)}

    def names(keys):
        return [k[1] for k in keys]

    for (slot, sic), targets in by_sic.items():
        for i, key in enumerate(sorted(targets)):
            t, m = trials[key], values[key]
            assert t["batch"] == f"{slot}-{sic}-{i // 10 + 1}"

            def distance(k, m=m):
                return abs(log(values[k]["rev"] / m["rev"])), k[1]

            peers = []
            if key in pool[slot, sic]:
                peers = sorted(
                    (
                        k
                        for k in pool[slot, sic]
                        if k != key and abs((values[k]["end"] - m["end"]).days) <= 120
                    ),
                    key=distance,
                )
            for extended, book in [(False, main), (True, extra)]:
                available = [k for k in peers if extended or k not in reserved]
                legacy = [k for k in available if k in complete][:3]
                aligned = [k for k in available if not flags[k] and not flags[key]]
                valid = [k for k in aligned if k in complete]
                eligible = key in complete and len(valid) >= 2
                if not extended:
                    assert t["legacy_peers"].split() == names(legacy)
                    assert int(t["legacy_scored"]) == (
                        key in complete and len(legacy) >= 2
                    )
                    assert t["unfiltered"].split() == names(aligned[:3])
                    assert int(t["unfiltered_scored"]) == (
                        eligible and valid[:3] == aligned[:3]
                    )
                    reason = flags[key] or (
                        "no_comparable_baseline"
                        if key not in pool[slot, sic]
                        else "target_missing_metrics"
                        if key not in complete
                        else "too_few_comparable"
                        if len(aligned) < 2
                        else "too_few_complete"
                        if not eligible
                        else "forecast"
                    )
                    assert t["reason"] == reason
                assert (key in book) == eligible
                if not eligible:
                    continue
                call = book[key]
                assert call["batch"] == t["batch"]
                assert all(
                    call[k] == t[k]
                    for k in ("sic", "cik", "accession", "filer", "name", "country")
                )
                assert DAY(call["as_of"]) == cutoff(slot)
                assert DAY(call["deadline"]) == cutoff(slot) + timedelta(days=450)
                assert (
                    DAY(call["fiscal"])
                    == m["end"]
                    <= DAY(call["filed"])
                    == ISO(before[key]["filed"])
                )
                assert int(call["calendar_year"]) == slot // 100
                assert call["season"] == ("June" if slot % 100 == 6 else "December")
                assert int(call["off_calendar"]) == (
                    4 <= ISO(before[key]["roster_end"]).month <= 8
                )
                assert call["pool"].split() == sorted(names(valid))
                base = valid[:3]
                other = sorted(
                    valid,
                    key=lambda k: (abs(values[k]["margin"] - m["margin"]), distance(k)),
                )[:3]
                assert (
                    names(base) == call["peers"].split()
                    and names(other) == call["other_group"].split()
                )
                assert sorted(names(set(base) & reserved)) == call["used_peers"].split()
                assert bool(call["used_peers"]) == extended
                assert int(call["choice"]) == (len(valid) > 3)
                assert int(call["changed_set"]) == (set(base) != set(other))
                assert int(call["screened_out_peer"]) == (base != legacy)
                assert int(call["new_coverage"]) == (base != aligned[:3])
                group = [m] + [values[k] for k in base]
                alt = [m] + [values[k] for k in other]
                assert score(alt) == (float(call["other_score"]), call["margin_peers"])
                variants(dict(call, closer_dates=call["margin_peers"]), group, alt)
                for keyname, dim in ((PRIMARY, "change"), ("cash_persistence", "cash")):
                    assert call[keyname] == filtered(label(group), spread(group, dim))
                assert int(call["change_conflict"]) == (
                    call[PRIMARY] != call["persistence"]
                )
                same(call["unemployment"], MACRO[slot]["may_unemployment_sa_pct"])
                same(call["policy_upper"], MACRO[slot]["fed_target_upper_pct"])
                break
            assert int(t["extra"]) == (key in extra)
    assert (main.keys() | extra.keys()) <= trials.keys()
    print(
        phase,
        "attempts",
        len(trials),
        "duplicates",
        len(duplicates.keys() & trials.keys()),
        "secondary",
        len(extra),
        flush=True,
    )
    return main | extra, values


def grade(phase, previous, baselines):
    before = evidence(phase, "baseline")
    calls, original = sample(phase, before, previous)
    after = evidence(phase, "actual")
    observed = {k: data(row) for k, row in after.items()}
    grades, pairs = table(phase, "grades"), table(phase, "comparisons")
    grades.update(table(phase, "extra-grades"))
    pairs.update(table(phase, "extra-comparisons"))
    assert grades.keys() == calls.keys()
    assert after.keys() == {
        (y, cik) for (y, k), c in calls.items() for cik in (k, *c["peers"].split())
    }
    assert pairs.keys() == {k for k, v in grades.items() if v["status"] == "graded"}
    _, _, used, graded, prior_actual, _ = previous

    present = {r["cik"] for r in records(HERE / "roster-2026.csv")}
    for key, c in calls.items():
        year, cik = key
        result = grades[key]
        first, published, shifted, accessions, tags = None, [], [], [], []
        members = [key, *((year, k) for k in c["peers"].split())]
        known = [k[1] for k in members if after[k].get("accession") in prior_actual]
        assert result["known_outcomes"].split() == known and set(known) <= set(
            c["used_peers"].split()
        )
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
                assert (
                    result["unavailable"] == k[1]
                    and not result["actual"]
                    and not result["outcome"]
                )
                break
            first = first or m["end"]
            if m["prior"] != orig["rev"]:
                shifted.append(k[1])
            if not set(supporting).intersection(support(before[k])[1]):
                tags.append(k[1])
            published.append(ISO(row["filed"]))
            accessions.append(row["accession"])
        else:
            assert (cik, first) not in graded and accessions[0] not in prior_actual
            graded.add((cik, first))
            group = [observed[k] for k in members]
            assert result["actual"] == label(group)
            assert (
                DAY(result["outcome"]) == first
                and DAY(result["first_filed"]) == published[0]
            )
            assert published == [DAY(day) for day in result["cohort_filed"].split()]
            assert shifted == result["comparison_recast"].split()
            same(result["growth_pp"], spread(group, "sales"))
            same(result["margin_pp"], spread(group, "margin"))
            pair = pairs[key]
            assert all(
                pair[k] == v
                for r in (c, result)
                for k, v in r.items()
                if k != "unavailable"
            )
            assert pair["outcome_accessions"].split() == accessions
            assert int(pair["unseen_group"]) == used.isdisjoint(accessions)
            assert int(pair["unseen_target"]) == (accessions[0] not in used)
            assert int(pair["unused_group"]) == (
                used.isdisjoint(accessions) and baselines.isdisjoint(accessions)
            )
            assert int(pair["changed_call"]) == (c["v6"] != c[PRIMARY])
            assert int(pair["roster_2026"]) == (cik in present)
            assert int(pair["recast"]) == bool(shifted)
            assert (
                int(pair["other_tag"]) == bool(tags)
                and pair["changed_concepts"].split() == tags
            )
            assert pair["location"] == (
                "US" if c["country"] == "US" else "other_or_unknown"
            )
            assert pair["labor"] == (
                "slack" if float(c["unemployment"]) >= 5 else "tighter"
            )
            assert pair["financing"] == (
                "higher" if float(c["policy_upper"]) >= 4 else "lower"
            )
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
    current = {r["accession"] for p in PHASES for r in evidence(p, "baseline").values()}
    for p in PHASES:
        grade(p, previous, current)
