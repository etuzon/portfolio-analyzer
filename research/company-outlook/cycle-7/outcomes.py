"""Open Q2, same-year FY and residual Q4 separately after forecast lock."""

from datetime import date
import sys
from unittest.mock import patch

from population import HERE, SIX, PHASES, annual, rows, store, parsed, sales
from forecast7 import ids, facts
from periods import TAGS, amounts, compare, fourth
from statistics7 import summary, batch
import evaluate
from study import adjudicate


def history():
    used, known, targets, q3, explicit = set(), set(), set(), set(), set()
    for n in range(2, 7):
        d = HERE.parent / f"cycle-{n}"
        for p in PHASES:
            for scope in (p, p + "-extra") if n == 6 else (p,):
                targets.update(
                    (r["cik"], r["outcome"]) for r in rows(d / f"{scope}-grades.csv") if r["actual"]
                )
        for path in sorted(
            [
                *d.glob("*-baseline.jsonl.gz"),
                *d.glob("*-actual.jsonl.gz"),
                *(d / "interim").glob("*.jsonl.gz"),
            ]
        ):
            interim = path.parent.name == "interim"
            for r in store.read(path):
                acc = r.get("accession")
                if acc:
                    if interim:
                        q3.add(acc)
                    elif "actual" in path.name:
                        known.add(acc)
                    else:
                        used.add(acc)
                for tag, s, e, v in r.get("facts", []):
                    if (
                        s
                        and e
                        and s[4:] == "-04-01"
                        and e == s[:4] + "-06-30"
                        and tag in (*TAGS, "NetIncomeLoss")
                    ):
                        explicit.add((int(e[:4]), r["cik"]))
    return used, known, targets, q3, explicit


def annual_member(fy, interim, base):
    a = amounts(fy, "annual")
    if isinstance(a, str):
        return (
            (dict(fy, baseline_end=base["end"], reason=a), parsed({"cik": base["cik"], "reason": a})),
            a,
            a,
        )
    r = dict(fy, end=f"{fy['year']}-12-31", baseline_end=base["end"])
    rep = parsed(r)
    reason = sales(r, rep)[0]
    obs = rep["latest"]
    if not reason and (obs["revenue"], obs["previous_revenue"], obs["net_income"]) != (
        a["current"],
        a["prior"],
        a["profit"],
    ):
        reason = "different_statement_basis"
    if reason:
        return (dict(r, reason=reason), rep), reason, reason
    q4 = fourth(fy, interim, parsed(base)["latest"]["revenue"])
    if isinstance(q4, dict):
        for tag, s, e, v in fy["facts"]:
            if not s or s[4:] != "-10-01" or e != s[:4] + "-12-31":
                continue
            if tag in TAGS and v != q4["current" if s[:4] == str(fy["year"]) else "prior"]:
                q4 = "direct_sales_difference"
                break
            if tag == "NetIncomeLoss" and s[:4] == str(fy["year"]) and v != q4["profit"]:
                q4 = "direct_income_difference"
                break
    return (r, rep), a, q4


def outcome(parts, keys, field):
    group = [parts[k] for k in keys]
    failed = [(i, v) for i, v in enumerate(group) if isinstance(v, str)]
    if failed:
        j, error = failed[0]
        return {
            field: "",
            field + "_status": ("peer_" if j else "target_") + error,
            field + "_missing": keys[j][1],
        }
    label, g, m = compare(group)
    return {field: label, field + "_status": "graded", field + "_growth": g, field + "_margin": m}


def grade(phase, source):
    store.ready(phase)
    all_calls = list(store.entries("predictions.csv"))
    calls = [r for r in all_calls if (int(r["year"]) < 2020) == (phase == "early")]
    needed = {(int(r["year"]), k) for r in calls for k in ids(r)}
    base = {(r["year"], r["cik"]): r for r in annual() if (r["year"], r["cik"]) in needed}
    inputs = {(r["year"], r["cik"]): r for r in store.read(HERE / "inputs.jsonl.gz")}
    files = ["predictions.sha256", "forecasts.utc"]
    data = {}
    for part in ("next", "annual"):
        files.append(f"{phase}-{part}.jsonl.gz")
        data[part] = facts(part, needed, files[-1], source)
    q2, fy = data["next"], data["annual"]
    used, known, targets, q3, explicit = history()
    seen = {r["accession"] for r in inputs.values() if r.get("accession")}
    assert (seen | q3 | known | used).isdisjoint(r.get("accession") for r in q2.values())
    embedded = set()
    for r in [*all_calls, *store.entries("shadow-original.csv"), *store.entries("shadow-screened.csv")]:
        for k in ids(r):
            z = int(r["year"])
            embedded.update((year, k) for year in (z - 2, z - 1, z))
    roster = {r["cik"] for r in rows(SIX / "roster-2026.csv")}
    annual_data, measures, quarters = {}, {}, {}
    opening = {key: parsed(r) for key, r in base.items()}
    for key in sorted(needed):
        annual_data[key], measures[key], quarters[key] = annual_member(fy[key], inputs[key], base[key])
    following = {k: amounts(r, "second") for k, r in q2.items()}
    grades = []
    for call in calls:
        y = int(call["year"])
        keys = [(y, k) for k in ids(call)]
        outcome_keys = [(y + 1, k) for _, k in keys]
        entry = dict(call)
        entry.update(outcome(following, keys, "next"))
        entry.update(outcome(measures, keys, "annual"))
        entry.update(outcome(quarters, keys, "fourth"))
        with patch.object(evaluate, "origin", lambda t: date(t, 12, 12)):
            test = adjudicate(call, opening, annual_data)
        assert test["actual"] == entry["annual"], (call["cik"], entry["annual"], test)
        accessions = [fy[k].get("accession", "-") for k in keys]
        exposure = (
            "known_target"
            if (call["cik"], f"31/12/{y}") in targets
            else "seen_filing"
            if accessions[0] in known
            else "seen_peers"
            if set(accessions) & known
            else "new_group"
        )
        entry.update(
            annual_filings=" ".join(accessions),
            next_filings=" ".join(q2[k].get("accession", "-") for k in keys),
            exposure=exposure,
            prior_basis=int(bool(used.intersection(accessions))),
            comparison_recast_flag=int(bool(test.get("comparison_recast"))),
            recast=test.get("comparison_recast", ""),
            clear=int(explicit.isdisjoint(outcome_keys)),
            unembedded=int(embedded.isdisjoint(outcome_keys)),
            q3_known=int(bool(q3.intersection(call["interim_accessions"].split()))),
            roster_2026=int(call["cik"] in roster),
            labor="slack" if float(call["unemployment"]) >= 5 else "tighter",
            financing="high" if float(call["policy_upper"]) >= 4 else "lower",
        )
        grades.append(entry)
    assert len({(r["year"], r["cik"]) for r in grades}) == len(grades)
    tables = dict(grades=grades, batches=list(batch(grades, phase)), **summary(grades, phase))
    for label, table in tables.items():
        files.append(f"{phase}-{label}.csv")
        store.write(files[-1], table)
    store.seal(f"{phase}-results.sha256", files)
    print(phase, store.stamp(phase, f"{phase}-results.sha256"))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "replay"
    assert mode in (*PHASES, "replay", "archives")
    for phase in PHASES:
        if mode in (phase, "replay", "archives"):
            grade(phase, mode != "replay")
