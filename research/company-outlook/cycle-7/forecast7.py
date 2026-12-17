"""Construct and seal the historical groups and prospective signals before settlement."""

from collections import Counter
from datetime import UTC, datetime, date
from itertools import groupby
from math import log
import sys
from unittest.mock import patch

from population import HERE, forward, inventory, materialize2020, stage, store
from periods import ids, amounts, compare, MAIN
from sources7 import facts, manifests, FORMS
import calls
import predictions
import shadow
from evidence import FORWARD
from panel import parsed

store.HERE, store.archives = HERE, inventory
MONTHS = ("nine", "third")
FILES = [
    "attempts.csv",
    "predictions.csv",
    "baseline.csv",
    "events.csv",
    "inputs.jsonl.gz",
    "shadow-original.csv",
    "shadow-screened.csv",
]


def prepare():
    store.recorded("controls", "controls.sha256")
    assert not (HERE / "forecasts.utc").exists()
    codes = {r["cik"]: "2026-01-01" for _, r in forward()}
    for r, a in stage():
        if not a["annual_reason"]:
            k = r["cik"]
            codes[k] = min(codes.get(k, "9999"), f"{r['year']}-01-01")
    manifests(codes)
    store.registry([{"cik": k} for k in codes])
    print(len(codes), "issuers with submissions and reports")


def lock():
    store.recorded("controls", "controls.sha256")
    files = [
        "protocol.md",
        "controls.utc",
        "controls.sha256",
        "simulation-results.csv",
        "baseline-2020.jsonl.gz",
        "collect7.py",
        "population.py",
        "periods.py",
        "controls.py",
        "forecast7.py",
        "sources7.py",
        "outcomes.py",
        "statistics7.py",
        "conditions.csv",
        "sources.csv",
        "submissions.csv",
        "finance/diagnostic.md",
        "finance/diagnostic.sha256",
        "finance/diagnostic.utc",
        "events/protocol.md",
        "../cycle-6/early-baseline.jsonl.gz",
        "../cycle-6/final-baseline.jsonl.gz",
        "../cycle-6/protocol.sha256",
        "../cycle-6/universe6.py",
        "../cycle-6/rule.py",
    ]
    for n in range(2, 7):
        files.append(f"../cycle-{n}/checksums.sha256")
    files.extend(
        "../../../app/" + f + ".py" for f in ("main", "providers", "outlook_scoring", "local_portfolio")
    )
    store.seal("protocol.sha256", files)
    print("Method", store.stamp("method", "protocol.sha256"))


def signal(r):
    flags = sorted({v for e in r["events"] for v in e["flags"].split()})
    ytd, q3 = (amounts(r, t) for t in MONTHS)
    problems = []
    if set(flags) & (FORMS | {"5.01"}):
        problems.append("control_review")
    for label, value in zip(MONTHS, (ytd, q3)):
        if isinstance(value, str):
            problems.append(label + "_" + value)
    if not isinstance(ytd, str) and not isinstance(q3, str):
        if not set(ytd["tags"].split()) & set(q3["tags"].split()):
            problems.append("sales_basis")
    return dict(
        flags=" ".join(flags),
        interim=" ".join(problems),
        quarter=r.get("accession", ""),
        q3_filed=r.get("filed", ""),
        report_date=r.get("report_date", ""),
    )


def signals(y, keys, archive):
    group = [archive[y, k] for k in keys]
    holds = [(r["cik"], s["interim"]) for r in group if (s := signal(r))["interim"]]
    result = dict(
        interim_accessions=" ".join(r.get("accession", "-") for r in group),
        unavailable=" ".join(k for k, _ in holds),
        excluded_by=" | ".join(k + " " + v for k, v in holds),
        asset_event=int(any("2.01" in signal(r)["flags"] for r in group)),
    )
    for part in MONTHS:
        label, g, m = (None, None, None) if holds else compare([amounts(r, part) for r in group])
        result.update({part: label, part + "_growth": g, part + "_margin": m})
    return result


def pending(archive):
    seen = set()
    for panel, (module, prefix, n) in shadow.PANELS.items():
        forecasts = list(module.frozen())
        assert len(forecasts) == n
        fields = "year cik name sic accession peers fiscal as_of deadline score v6 persistence neutral"
        data = []
        for r in forecasts:
            assert (r["as_of"], r["deadline"], r["fiscal"]) == ("12/12/2026", "06/03/2028", "31/12/2025")
            assert r["cik"] not in seen
            seen.add(r["cik"])
            data.append({**{k: r[k] for k in fields.split()}, **signals(2026, ids(r), archive)})
        print(panel, n, "paired forecasts", sum(bool(r["nine"]) for r in data), flush=True)
        store.write(f"shadow-{panel}.csv", data)


def source_ids(trials):
    return {(r["year"], r["cik"]) for r, a in trials if not a["annual_reason"]} | {
        (2026, r["cik"]) for _, r in forward()
    }


def hypotheses(y, sic, subset, archive):
    material = {r["cik"]: r for r, a in subset if not a["annual_reason"]}
    if not material:
        return {}
    accepted = [r for r, a in subset if not a["annual_reason"] and not a["interim"]]
    amounts_by_key = {k: parsed(r)["latest"]["revenue"] for k, r in material.items()}

    def nearest(k):
        return sorted(
            set(material) - {k}, key=lambda p: (abs(log(amounts_by_key[p] / amounts_by_key[k])), p)
        )[:3]

    for r, a in subset:
        k = r["cik"]
        if k in material:
            a["annual_peers"] = " ".join(nearest(k))
            a["reason"] = (
                a["interim"].split()[0]
                if a["interim"]
                else "insufficient_peers"
                if len(accepted) < 3
                else "forecast"
            )
    out = {}
    if len(accepted) < 3:
        return out
    info = {a["cik"]: a for _, a in subset}
    for t, call in predictions.cohort(y, sic, accepted):
        k = t["cik"]
        assert call and info[k]["reason"] == "forecast"
        call.update(
            batch=info[k]["batch"],
            annual_peers=info[k]["annual_peers"],
            regrouped=int(call["peers"] != info[k]["annual_peers"]),
        )
        call.update(signals(y, ids(call), archive))
        assert not call["unavailable"] and all(call[m] for m in MAIN)
        out[k] = call
    return out


def predict(source):
    start = store.recorded("method", "protocol.sha256")
    if not (HERE / "forecasts.utc").exists() and datetime.now(UTC).date() != FORWARD:
        raise ValueError("Cannot backdate the pending follow-up")
    if source:
        materialize2020()
    trials = list(stage())
    wanted = source_ids(trials)
    codes = {
        k: min(f"{y}-01-01" for y, key in wanted if key == k) for k in sorted({k for y, k in wanted})
    }
    if source:
        manifests(codes)
        store.registry([{"cik": k} for k in codes])
    archive = facts("interim", wanted, "inputs.jsonl.gz", source)
    pending(archive)
    store.write(
        "events.csv", [dict(year=y, cik=k, **e) for (y, k), r in archive.items() for e in r["events"]]
    )
    store.write("baseline.csv", [dict(year=y, cik=k, **signal(r)) for (y, k), r in archive.items()])
    conditions = {int(e["year"]): e for e in store.entries("conditions.csv")}
    assert sorted(conditions) == list(range(2012, 2026))
    for r, a in trials:
        a["reason"] = a["annual_reason"]
        if not a["annual_reason"]:
            a.update(signal(archive[r["year"], r["cik"]]))
    output = []
    with (
        patch.object(calls, "CONDITIONS", conditions),
        patch.object(predictions, "origin", lambda y: date(y, 12, 12)),
    ):
        for (y, sic), group in groupby(trials, key=lambda t: (t[0]["year"], t[0]["sic"])):
            output.extend(hypotheses(y, sic, list(group), archive).values())
    attempts = [a for r, a in trials]
    assert len(attempts) == len({(a["year"], a["cik"]) for a in attempts})
    assert len(output) == sum(a["reason"] == "forecast" for a in attempts)
    assert all(1 <= n <= 10 for n in Counter(a["batch"] for a in attempts).values())
    print(len(attempts), "attempts", Counter(a["reason"] for a in attempts), flush=True)
    store.write("attempts.csv", attempts)
    store.write("predictions.csv", output)
    store.seal("predictions.sha256", ["protocol.sha256", "method.utc", *FILES])
    stamp = store.stamp("forecasts", "predictions.sha256")
    assert start < stamp and stamp.date() == FORWARD
    print("Forecasts", stamp)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "replay"
    if mode == "prepare":
        prepare()
    elif mode == "lock":
        lock()
    else:
        assert mode in ("predict", "replay", "archives")
        predict(mode != "replay")
