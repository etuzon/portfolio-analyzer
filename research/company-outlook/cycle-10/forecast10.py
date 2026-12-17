"""Freeze every comparison from as-of evidence, before any new result extraction."""

from datetime import date, datetime, UTC
from collections import Counter, defaultdict
from math import log
from sources10 import (
    HERE,
    SEVEN,
    store,
    ids,
    rows,
    parsed,
    history,
    recruits,
    calculate,
    compare,
    SAMPLE,
    pack,
)
from model10 import signals, period, member, BASE, CAND


def annual_input(y, r):
    return period(dict(r, fiscal_year=y - 1), "annual")


def issue(sample, rec, annual_rows, inputs):
    y = int(rec["year"])
    keys = ids(rec)
    assert len(keys) == len(set(keys)) in (3, 4)
    day = date(y, 12, 13 if y == 2026 else 12)
    pair = []
    for k in keys:
        second, third = [inputs[y, q, k] for q in (2, 3)]
        assert third["filed"] <= day.isoformat()
        pair.append(member(second, third))
    z, calls, risks = signals(pair)
    baseline = {}
    if sample == "known":
        for k in BASE:
            if k in calls:
                assert rec[k] == calls[k]
            calls[k] = rec[k]
        baseline = {
            k: rec[k]
            for k in (
                "v6_score",
                "both_score",
                "growth_score",
                "margin_score",
                "annual_parts",
                "annual_accessions",
            )
        }
    else:
        fy = [annual_rows[y, k] for k in keys]
        assert all(r["filed"] <= day.isoformat() and r["sic"] == rec["sic"] for r in fy)
        baseline["annual_accessions"] = " ".join(r["accession"] for r in fy)
        if sample in ("forward", "forwardMix"):
            a = calculate(
                {r["cik"]: parsed(r) for r in fy}, keys, day, z["g3"], z["m3"]
            )
            assert a and a["v6"]
            baseline.update(
                {
                    k: a[k]
                    for k in (
                        "v6_score",
                        "both_score",
                        "growth_score",
                        "margin_score",
                        "annual_parts",
                    )
                }
            )
            calls.update({k: a[k] for k in BASE if k in a})
        else:
            calls["persistence"] = compare([annual_input(y, r) for r in fy])[0]
    calls = {k: calls.get(k) for k in BASE + CAND}
    annual = baseline["annual_accessions"]
    q2 = " ".join(inputs[y, 2, k].get("accession", "-") for k in keys)
    q3 = " ".join(inputs[y, 3, k]["accession"] for k in keys)
    for key, s in [
        ("second_accessions", q2),
        ("interim_accessions", q3),
        ("annual_accessions", annual),
    ]:
        if key in rec:
            assert s == rec[key]
    out = dict(
        sample=sample,
        year=y,
        cik=keys[0],
        name=rec["name"],
        sic=rec["sic"],
        peers=" ".join(keys[1:]),
        as_of=day.strftime("%d/%m/%Y"),
        **baseline,
        second_accessions=q2,
        interim_accessions=q3,
        **calls,
        **{"input_" + k: v for k, v in z.items()},
        risks=risks,
        member_flags="|".join(a["flags"] for a in pair),
    )
    return window(out, 1)


def window(row, q):
    y = row["year"] + 1
    start, end, deadline = (
        ("01/01", "31/03", "30/06") if q == 1 else ("01/07", "30/09", "31/12")
    )
    return dict(
        row,
        quarter=q,
        start=f"{start}/{y}",
        end=f"{end}/{y}",
        deadline=f"{deadline}/{y}",
        status="pending"
        if y == 2027
        else "known"
        if row["sample"] == "known"
        else "historical",
    )


def coverage(annual_rows, inputs):
    attempts = {}
    eligible = defaultdict(list)
    for (y, k), a in sorted(annual_rows.items()):
        fy = annual_input(y, a)
        data = member(inputs[y, 2, k], inputs[y, 3, k])
        reason = (
            "annual_" + fy
            if isinstance(fy, str)
            else (
                "q3_or_nine"
                if data is None
                else "q2_" + data["second"]
                if isinstance(data["second"], str)
                else ""
            )
        )
        attempts[y, k] = dict(
            year=y,
            cik=k,
            name=a["name"],
            sic=a["sic"],
            accession=a["accession"],
            reason=reason,
        )
        if not reason:
            eligible[y, a["sic"]].append((fy["current"], k))
    selected = []
    for (y, sic), group in sorted(eligible.items()):
        count = Counter(v for v, k in group)
        for v, k in group:
            attempts[y, k]["reason"] = (
                "matching_sales" if count[v] > 1 else "sparse_or_leftover"
            )
        ready = sorted((v, k) for v, k in group if count[v] == 1)
        while len(ready) >= 3:
            _, (l, t, r), i = min(
                (
                    log(ready[i + 2][0] / ready[i][0]),
                    tuple(k for v, k in ready[i : i + 3]),
                    i,
                )
                for i in range(len(ready) - 2)
            )
            del ready[i : i + 3]
            for k in (l, t, r):
                attempts[y, k].update(reason="target" if k == t else "peer", target=t)
            base = annual_rows[y, t]
            rec = dict(base, peers=l + " " + r)
            sample = "early" if y < 2020 else "final"
            selected.append(issue(sample, rec, annual_rows, inputs))
    store.write("attempts.csv", attempts.values())
    print(Counter(x["reason"] for x in attempts.values()), flush=True)
    assert len({(r["year"], k) for r in selected for k in ids(r)}) == 3 * len(selected)
    return selected


def historical(source):
    old, annual_rows, inputs = history(source)
    previous = {
        (int(r["year"]), r["cik"])
        for phase in ("early", "final")
        for r in rows(SEVEN.parent / f"cycle-6/interim/{phase}-grades.csv")
        if r["actual"]
    }
    assert len(previous) == 290
    out = coverage(annual_rows, inputs)
    known = [issue("known", r, None, inputs) for r in old]
    for r in known:
        y = r["year"]
        if y <= 2024 and (y + 1, r["cik"]) not in previous:
            out.append(window(dict(r, sample="q3early" if y < 2020 else "q3final"), 3))
    assert len({(c["year"], c["quarter"], c["cik"]) for c in out + known}) == len(
        out
    ) + len(known)
    store.write("predictions.csv", out)
    store.write("known-predictions.csv", known)
    print("Forecasts", Counter(x["sample"] for x in out + known))


def forward(source):
    seen = {k for r in rows(SEVEN.parent / "cycle-9/status.csv") for k in ids(r)}
    assert len(seen) == 149
    for sample in SAMPLE:
        calls, annual_rows, inputs = recruits(sample, source)
        result = []
        for rec in calls:
            keys = ids(rec)
            assert not set(keys) & seen
            seen.update(keys)
            row = issue(sample, rec, annual_rows, inputs)
            assert row["accel"] and row["year"] == 2026 and row["status"] == "pending"
            result.append(row)
        print(sample, len(result), flush=True)
        store.write(sample + ".csv", result)
    print("Total distinct issuers", len(seen))


if __name__ == "__main__":
    historical(False)
