"""After grading, check explicit exposure and indirect same-tag arithmetic paths."""

from collections import defaultdict
from decimal import Decimal as D

from checks import BASE, STUDY, raw, records, save
from quarterly import SALES
from verify_calls import members

TAGS = set(SALES) | {"NetIncomeLoss"}
BEGIN = ["01-01", "04-01", "07-01", "10-01"]
FINISH = ["03-31", "06-30", "09-30", "12-31"]


def previous():
    for path in sorted(BASE.glob("cycle-[2-9]/**/*.jsonl.gz")):
        for row in raw(path):
            for tag, s, e, value in row.get("facts", []):
                yield row["cik"], tag, s, e, value, "ledger"
    for n in range(2, 8):
        folder = BASE / f"cycle-{n}/events"
        for file in [
            "inputs/revenues.csv",
            "inputs/facts.csv",
            "closing-facts.csv",
            "forward/inputs/facts.csv",
            "forward/inputs/inline.csv",
        ]:
            if not (folder / file).exists():
                continue
            for row in records(folder / file):
                if "cik" in row:
                    yield row["cik"].zfill(10), row["tag"], row["start"], row["end"], row["val"], "guidance"
                else:
                    symbols = {r["symbol"]: r["cik"] for r in records(folder / "forward/inputs/releases.csv")}
                    yield symbols[row["symbol"]], row["tag"], row["start"], row["end"], row["usd"], "guidance"
    for file in ["cycle-8/finance/inline.csv", "cycle-8/finance/example-sources.csv"]:
        for row in records(BASE / file):
            yield row["cik"], row["tag"], row["start"], row["end"], row["usd"], "independent"
    for file in ["cycle-9/finance/statements.csv", "cycle-9/finance/q2-statements.csv"]:
        for row in records(BASE / file):
            e = row["quarter_end"]
            i = FINISH.index(e[5:])
            for key in ("sales", "net", "prior"):
                y = int(e[:4]) - int(key == "prior")
                yield (
                    row["cik"],
                    row[key + "_tag"],
                    f"{y}-{BEGIN[i]}",
                    f"{y}-{FINISH[i]}",
                    row[key + "_usd"],
                    "independent",
                )


def latest():
    for file in [
        "inputs.jsonl.gz",
        "forward-inputs.jsonl.gz",
        "forwardMix-inputs.jsonl.gz",
        "forwardExt-inputs.jsonl.gz",
        "recruit/baseline.jsonl.gz",
        "recruit/international/baseline.jsonl.gz",
        "recruit/extension/baseline.jsonl.gz",
    ]:
        for row in raw(STUDY / file):
            for tag, s, e, v in row.get("facts", []):
                yield row["cik"], tag, s, e, v, "this_cycle"


def exposure(needed):
    periods = defaultdict(lambda: defaultdict(set))
    flags = defaultdict(set)
    for seq in (previous, latest):
        for k, t, s, e, v, kind in seq():
            if not (s and e and t in TAGS):
                continue
            for y in {int(s[:4]), int(e[:4])}:
                if (k, y) not in needed:
                    continue
                for i in (0, 2):
                    a, b = f"{y}-{BEGIN[i]}", f"{y}-{FINISH[i]}"
                    if s <= a and e >= b:
                        flags[k, y, i].add((kind, "explicit" if (s, e) == (a, b) else "aggregate"))
            if s[:4] != e[:4] or s[5:] not in BEGIN or e[5:] not in FINISH or (k, int(s[:4])) not in needed:
                continue
            a, b = BEGIN.index(s[5:]), FINISH.index(e[5:]) + 1
            if a < b:
                periods[k, int(s[:4]), t][a, b].add((D(str(v)), kind))
    return periods, flags


def derive(edges, start, include):
    # A flow covering [a,b) is the difference of two period-end cumulative amounts.
    # Check every simple path with exactly agreeing observations at each step.
    graph = defaultdict(list)
    for (a, b), entries in edges.items():
        if (a, b) == (start, start + 1):
            continue
        supported = {v for v, kind in entries if kind in include}
        if len(supported) == 1:
            value = supported.pop()
            graph[a].append((b, value))
            graph[b].append((a, -value))
    stack = [([start], D(0))]
    paths = set()
    while stack:
        seen, total = stack.pop()
        for k, v in graph[seen[-1]]:
            if k in seen:
                continue
            if k == start + 1:
                paths.add(total + v)
            else:
                stack.append((seen + [k], total + v))
    if len(paths) == 1:
        return paths.pop()


def inspect(doc, quarter, source):
    k, y, i = doc["cik"], doc["fiscal_year"], quarter - 1
    periods, flags = source
    same = flags[k, y, i]
    out = {}
    for label, parts in {
        "ledgers": {"ledger"},
        "prior": {"ledger", "guidance", "independent"},
        "current": {"this_cycle"},
        "any": {"ledger", "guidance", "independent", "this_cycle"},
    }.items():
        exact = any((kind, "explicit") in same for kind in parts)
        aggregate = any((kind, "aggregate") in same for kind in parts)
        links = 0
        for tag in TAGS:
            amount = derive(periods[k, y, tag], i, parts)
            if amount is not None:
                own = {
                    D(str(v))
                    for t, s, e, v in doc["facts"]
                    if t == tag and (s, e) == (f"{y}-{BEGIN[i]}", f"{y}-{FINISH[i]}")
                }
                links += int(own == {amount})
        out.update(
            {
                label + "_explicit": int(exact),
                label + "_aggregate": int(aggregate),
                label + "_derived": int(links > 0),
            }
        )
    return out


def audit():
    assert (STUDY / "final.utc").is_file()
    sample = []
    data = {}
    for phase in ("early", "final"):
        rowset = records(STUDY / (phase + "-grades.csv"))
        sample.extend(r for r in rowset if r["actual"])
        for d in raw(STUDY / (phase + "-outcomes.jsonl.gz")):
            data[d["cik"], d["fiscal_year"], d["quarter"]] = d
    keys = {(k, int(r["year"]) + 1, int(r["quarter"])) for r in sample for k in members(r)}
    graph = exposure({(k, y) for k, y, q in keys})
    tests = {key: inspect(data[key], key[2], graph) for key in keys}
    evidence = []
    for r in sample:
        checks = [tests[k, int(r["year"]) + 1, int(r["quarter"])] for k in members(r)]
        flags = {k: max(t[k] for t in checks) for k in checks[0]}
        assert flags["ledgers_explicit"] == int(r["prior_explicit"])
        assert flags["current_explicit"] == int(r["input_explicit"])
        evidence.append(
            dict(
                panel=r["sample"],
                year=r["year"],
                cik=r["cik"],
                peers=r["peers"],
                **flags,
                strict=r["strict"],
                third=int(r["third"] == r["actual"]),
                accel=int(r["accel"] == r["actual"]),
                available=int(bool(r["accel"])),
            )
        )
    save("exposure.csv", evidence)
    panels = []
    for label in ("early", "final", "q3early", "q3final"):
        cases = [r for r in evidence if r["panel"] == label]
        for name, eligible in {
            "all": cases,
            "without_ledger_facts": [r for r in cases if not r["ledgers_explicit"]],
            "without_prior_facts": [r for r in cases if not r["prior_explicit"]],
            "without_prior_or_recovered": [
                r for r in cases if not (r["prior_explicit"] or r["prior_derived"])
            ],
            "without_previous_or_current_recoverable": [
                r for r in cases if not (r["any_explicit"] or r["any_derived"])
            ],
            "without_aggregates_either": [
                r for r in cases if not (r["any_explicit"] or r["any_derived"] or r["any_aggregate"])
            ],
            "strict": [r for r in cases if r["strict"] == "1"],
        }.items():
            matched = [r for r in eligible if r["available"]]
            panels.append(
                {
                    "panel": label,
                    "group": name,
                    "graded": len(eligible),
                    "matched": len(matched),
                    "third": sum(r["third"] for r in matched),
                    "accel": sum(r["accel"] for r in matched),
                }
            )
    save("visibility.csv", panels)
    print("Graded groups", len(evidence), "member-quarter checks", len(keys))


if __name__ == "__main__":
    audit()
