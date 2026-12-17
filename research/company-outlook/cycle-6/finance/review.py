"""Independent report arithmetic, economic mechanism, size and shared-issuer sensitivity."""

from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from hashlib import sha256
from runpy import run_path

from gaps import DAY, HERE, read, save
from opportunity import SIGN, TOL

BASE = HERE.parent
# Independent decimal routines from earlier financial reviews. No application or study imports.
PREV = run_path(str(BASE.parent / "cycle-5/finance/review.py"))
MATH = PREV["MATH"]
key, statements = PREV["key"], PREV["statements"]
PRIMARY = "change_persistence"
MODELS = ("v6", PRIMARY, "persistence", "neutral")


def manifest(folder, file):
    index = folder / file
    for line in index.read_text().splitlines():
        digest, path = line.split("  ", 1)
        assert sha256((folder / path).read_bytes()).hexdigest() == digest, path
    return sha256(index.read_bytes()).hexdigest()


def stamps(names):
    previous = datetime.fromisoformat((HERE / "diagnostic.utc").read_text().strip())
    manifest(HERE, "diagnostic.sha256")
    for name in names:
        dt, check, file = (BASE / (name + ".utc")).read_text().strip().split("  ")
        assert check == manifest(BASE, file)
        timestamp = datetime.fromisoformat(dt)
        if name != "controls":
            assert previous < timestamp
        previous = timestamp
    return previous


def models(vectors):
    gaps = MATH["spreads"](vectors)
    points, outcome = MATH["score"](gaps)
    repeat = MATH["joint_direction"](gaps)
    candidate = "neutral" if SIGN[repeat] * gaps["change"] < -TOL else repeat
    return {
        "score": points,
        "v6": outcome,
        "persistence": repeat,
        "change_persistence": candidate,
        "neutral": "neutral",
    }, gaps


def outcome(keys, before, after, origin):
    metrics = []
    for pair in keys:
        r, source = before[pair], after[pair]
        assert key(r) == key(source) == pair
        assert (
            DAY(r["filed"])
            <= origin
            < DAY(source["filed"])
            <= origin + timedelta(days=450)
        )
        assert 335 <= (DAY(source["end"]) - DAY(r["end"])).days <= 395
        assert abs((DAY(source["end"]) - DAY(after[keys[0]]["end"])).days) <= 120
        supported = {source["end"], r["end"]}
        record = dict(source, facts=[f for f in source["facts"] if f[2] in supported])
        assert PREV["revenue_check"](record)[1] == r["end"]
        metrics.append(MATH["metrics"](record, False)[0])
    return MATH["spreads"](metrics)


def inspect(call, report, before, after, assumptions, panel):
    slot, cik = key(call)
    y, month = divmod(slot, 100)
    origin = date(y, month, 30 if month == 6 else 31)
    assert (
        call["as_of"] == origin.strftime("%d/%m/%Y") and int(call["calendar_year"]) == y
    )
    keys = [(slot, k) for k in (cik, *call["peers"].split())]
    assert 3 <= len(keys) == len(set(keys)) <= 4
    assert bool(call["used_peers"]) == panel.endswith("-extra")
    assert not before[keys[0]]["peer_only"]
    assert {k for t, k in keys if before[t, k]["peer_only"]} == set(
        call["used_peers"].split()
    )
    ref = before[keys[0]]
    assert ref["accession"] == call["accession"]
    values = [assumptions[k] for k in keys]
    amounts = [v["sales"] for v in values]
    start, sales = DAY(ref["end"]), amounts[0]
    for pair in keys:
        r = before[pair]
        assert r["sic"] == call["sic"] == ref["sic"] and DAY(r["filed"]) <= origin
        assert abs((DAY(r["end"]) - start).days) <= 120
    assert len({(before[pair]["end"], s) for pair, s in zip(keys, amounts)}) == len(
        keys
    )
    distances = [max(q, sales) / min(q, sales) for q in amounts[1:]]
    expected, delta = models([v["m"] for v in values])
    assert D(call["score"]) == expected["score"], (
        ref["accession"],
        call["score"],
        expected,
    )
    assert all(call[k] == expected[k] for k in MODELS)
    assert abs(D(call["change_spread"]) - delta["change"]) <= TOL
    observed = report["actual"]
    actual = {}
    if observed:
        actual = outcome(keys, before, after, origin)
        assert observed == MATH["joint_direction"](actual)
    else:
        assert report["status"] != "graded"
    result = {
        k: call[k]
        for k in ("year", "cik", "name", "sic", "accession", "peers", "used_peers")
    }
    sign = SIGN[call["persistence"]]
    changed = call["persistence"] != call[PRIMARY]
    result.update(
        panel=panel,
        **expected,
        actual=observed,
        change_conflict=int(changed),
        max_peer_ratio=round(max(distances), 6),
        extreme=int(max(distances) > 10),
        baseline_growth_gap=round(delta["sales"], 6),
        baseline_margin_gap=round(delta["margin"], 6),
        own_change=round(values[0]["m"]["change"], 6),
        change_gap=round(delta["change"], 6),
        own_conflict=int(sign * values[0]["m"]["change"] < -TOL) if changed else "",
        next_growth_gap=round(actual["sales"], 6) if observed else "",
        next_margin_gap=round(actual["margin"], 6) if observed else "",
        lost_margin=int(sign * actual["margin"] <= D(".5") + TOL)
        if changed and observed
        else "",
        lost_growth=int(sign * actual["sales"] <= D(1) + TOL)
        if changed and observed
        else "",
        component="",
    )
    return result


def diagnostic(panel, rows, group):
    known = [r for r in rows if r["actual"]]
    summary = {
        "panel": panel,
        "group": group,
        "calls": len(rows),
        "graded": len(known),
        "missing": len(rows) - len(known),
    }
    for name in MODELS:
        summary[name] = sum(r[name] == r["actual"] for r in known)
        summary[name + "_reversals"] = sum(
            SIGN[r[name]] * SIGN[r["actual"]] == -1 for r in known
        )
    changed = [r for r in known if r["change_conflict"]]
    summary.update(
        changes=len(changed),
        gained=sum(r["actual"] == r[PRIMARY] for r in changed),
        lost=sum(r["actual"] == r["persistence"] for r in changed),
        both_wrong=sum(
            r["actual"] not in (r["persistence"], r[PRIMARY]) for r in changed
        ),
        growth_only=sum(r["lost_growth"] and not r["lost_margin"] for r in changed),
        margin_only=sum(r["lost_margin"] and not r["lost_growth"] for r in changed),
        lost_both=sum(r["lost_growth"] and r["lost_margin"] for r in changed),
    )
    assert summary["gained"] + summary["lost"] + summary["both_wrong"] == len(changed)
    assert summary["growth_only"] + summary["margin_only"] + summary[
        "lost_both"
    ] + summary["lost"] == len(changed)
    if group == "all":
        estimates = {r["model"]: r for r in read(BASE / f"{panel}-metrics.csv")}
        for m in MODELS:
            assert int(estimates[m]["hits"]) == summary[m]
            assert int(estimates[m]["reversals"]) == summary[m + "_reversals"]
            assert int(estimates[m]["n"]) == len(known)
        print(summary)
    return summary


def baseline(record):
    # An amount on more than one start date is usable only with the sales span.
    aligned = {tuple(x[1:3]) for x in record["facts"] if x[0] in PREV["SALES"]}
    facts = [
        f
        for f in record["facts"]
        if f[0] != "NetIncomeLoss" or tuple(f[1:3]) in aligned
    ]
    for f in record["facts"]:
        if (
            f[0] == "NetIncomeLoss"
            and f[2] == record["end"]
            and f not in facts
            and f[1]
            and 335 <= (DAY(f[2]) - DAY(f[1])).days + 1 <= 395
        ):
            assert any(x[0] == f[0] and x[2:] == f[2:] for x in facts)
    return PREV["baseline"](dict(record, facts=facts))


def evaluate(phase):
    panels = (phase, phase + "-extra")
    calls = {panel: read(BASE / (panel + "-predictions.csv")) for panel in panels}
    requested = {
        (int(c["year"]), k)
        for panel in panels
        for c in calls[panel]
        for k in (c["cik"], *c["peers"].split())
    }
    before = {
        key(r): r
        for r in statements(BASE / f"{phase}-baseline.jsonl.gz")
        if key(r) in requested
    }
    after = {key(r): r for r in statements(BASE / f"{phase}-actual.jsonl.gz")}
    assert requested == set(before) == set(after)
    computations = {k: baseline(r) for k, r in before.items()}
    by_sales = defaultdict(set)
    for k, r in before.items():
        by_sales[r["end"], computations[k]["sales"]].add(k[1])
    for (fiscal, sales), members in sorted(by_sales.items()):
        if len(members) > 1:
            print("Sales match", phase, fiscal, sales, sorted(members))
    for panel in panels:
        results = {key(r): r for r in read(BASE / f"{panel}-grades.csv")}
        assert set(results) == {key(r) for r in calls[panel]}
        rows = [
            inspect(c, results[key(c)], before, after, computations, panel)
            for c in calls[panel]
        ]
        yield panel, rows


def run():
    stamps(("controls", "method", "shadow", "forecasts", "early", "final"))
    details, analyses, exposure = [], [], []
    observed = set()
    for phase in ("early", "final"):
        for panel, rows in evaluate(phase):
            clean = [r for r in rows if r["actual"]]
            connected = [dict(r, cash_persistence=r[PRIMARY]) for r in clean]
            exposure.extend(PREV["connected"](panel, connected))
            for r, linked in zip(clean, connected, strict=True):
                r["component"] = linked["component"]
            details.extend(rows)
            conflicts = [r for r in rows if r["change_conflict"]]
            groups = {"all": rows, "conflict": conflicts}
            for d in ("negative", "positive"):
                groups[d] = [r for r in conflicts if r["persistence"] == d]
            for k, name in ((0, "relative_only"), (1, "absolute_too")):
                groups[name] = [r for r in conflicts if r["own_conflict"] == k]
            for k, name in ((0, "within_ten"), (1, "beyond_ten")):
                groups[name] = [r for r in rows if r["extreme"] == k]
            analyses.extend(
                diagnostic(panel, sample, group) for group, sample in groups.items()
            )
            for r in read(BASE / f"{panel}-grades.csv"):
                if r["actual"]:
                    ident = r["cik"], r["outcome"]
                    assert ident not in observed
                    observed.add(ident)
    save("shared-groups.csv", exposure)
    save("calls.csv", details)
    save("diagnosis.csv", analyses)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions.")
    run()
