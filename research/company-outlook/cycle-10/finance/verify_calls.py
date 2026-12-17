"""Rebuild all forecast classes and financial values without using the cycle 10 model."""

from collections import Counter

from checks import BASE, STUDY, close, raw, records
from quarterly import D, amount, annual, direction, evaluate, v6

PANELS = {"forward": "", "forwardMix": "international", "forwardExt": "extension"}
COMPLETE = {"forward", "forwardMix", "known", "q3early", "q3final"}
DATA = [BASE / "cycle-6" / (phase + "-baseline.jsonl.gz") for phase in ("early", "final")] + [
    BASE / "cycle-7/baseline-2020.jsonl.gz"
]


def members(r):
    return [r["cik"], *r["peers"].split()]


def original(inputs):
    for source in inputs:
        for d in raw(source):
            y = d["year"]
            if y > 10000:
                y, m = divmod(y, 100)
                if m != 6:
                    continue
            yield (y, d["cik"]), d


def compare(annual_docs, q2, q3, row):
    y = int(row["year"])
    keys = members(row)
    assert len(set(keys)) == len(keys) in (3, 4)
    for docs, field in (
        (q2, "second_accessions"),
        (q3, "interim_accessions"),
        (annual_docs, "annual_accessions"),
    ):
        for k, doc, acc in zip(keys, docs, row[field].split(), strict=True):
            assert doc["cik"] == k and doc.get("accession", "-") == acc
            if field == "annual_accessions":
                assert doc["filed"] <= f"{y}-06-30" and doc["end"] == f"{y - 1}-12-31"
                assert doc["sic"] == row["sic"]
            elif acc != "-":
                if field == "second_accessions":
                    assert f"{y}-06-30" < doc["filed"] <= f"{y}-09-30"
                else:
                    assert f"{y}-09-30" < doc["filed"] <= f"{y}-12-{13 if y == 2026 else 12}"
    methods, numbers = evaluate(q2, q3, y)
    expected = {**methods, "neutral": "neutral"}
    if row["sample"] in COMPLETE:
        expected.update(v6([annual(d) for d in annual_docs], numbers["g3"], numbers["m3"]))
    else:
        signal, _g, _m = direction([amount(d, "annual", y - 1) for d in annual_docs])
        assert signal and not any(row[t] for t in ("v6", "both", "growth", "margin"))
        expected["persistence"] = signal
    for key, val in expected.items():
        if isinstance(val, D):
            close(row[key], val)
        else:
            assert row[key] == val, (row["sample"], y, row["cik"], key, row[key], val)
    for key, val in numbers.items():
        got = row["input_" + key]
        if val is None:
            assert not got, (y, keys, key, got)
        else:
            close(got, val, "1e-6")
    assert row["deadline"] == (f"30/06/{y + 1}" if row["quarter"] == "1" else f"31/12/{y + 1}")
    return expected


def verify(calls, paths, source):
    wanted = {(int(r["year"]), k) for r in calls for k in members(r)}
    a = {k: r for k, r in original(paths) if k in wanted}
    q = {
        (r["fiscal_year"], r["cik"], r["quarter"]): r
        for r in raw(source)
        if (r["fiscal_year"], r["cik"]) in wanted
    }
    assert set(a) == wanted and len(q) == 2 * len(wanted)
    counts = Counter()
    for row in calls:
        ids = [(int(row["year"]), k) for k in members(row)]
        compare([a[i] for i in ids], [q[i + (2,)] for i in ids], [q[i + (3,)] for i in ids], row)
        counts[row["sample"]] += 1
    print(source.name, dict(counts))


def historical():
    output = records(STUDY / "predictions.csv")
    known = records(STUDY / "known-predictions.csv")
    prior_q3 = {
        (int(r["year"]), r["cik"])
        for phase in ("early", "final")
        for r in records(BASE / f"cycle-6/interim/{phase}-grades.csv")
        if r["actual"]
    }
    prior_q1 = {
        (int(r["year"]) + 1, r["cik"])
        for phase in ("early", "final")
        for r in records(BASE / f"cycle-8/{phase}-grades.csv")
        if r["actual"]
    }
    assert len(prior_q1) == 1381 and len(prior_q3) == 290
    for r in output:
        key = int(r["year"]) + 1, r["cik"]
        assert key not in (prior_q3 if r["quarter"] == "3" else prior_q1)
    assert len({(r["year"], r["quarter"], r["cik"]) for r in output + known}) == len(output + known)
    verify(output + known, DATA, STUDY / "inputs.jsonl.gz")


def forward():
    seen = {r["cik"] for r in records(STUDY / "checkpoint.csv")}
    assert len(seen) == 149
    for sample, folder in PANELS.items():
        src = STUDY / "recruit" / folder
        rows = records(STUDY / (sample + ".csv"))
        assert len(rows) == len(records(src / "roster.csv"))
        for r in rows:
            assert r["sample"] == sample and r["status"] == "pending"
            assert r["year"] == "2026" and r["as_of"] == "13/12/2026"
            assert len(members(r)) == 3 and not set(members(r)) & seen
            seen.update(members(r))
        verify(rows, [src / "baseline.jsonl.gz"], STUDY / (sample + "-inputs.jsonl.gz"))
    print(len(seen), "distinct CIKs across all outstanding panels")


if __name__ == "__main__":
    historical()
    forward()
