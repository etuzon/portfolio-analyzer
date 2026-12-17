"""Offline, deterministic replay in integer US cents. Run with repository Python -B."""

import csv
from collections import defaultdict, Counter
from datetime import datetime
from pathlib import Path
from hashlib import sha256
from io import StringIO

import numpy as np

D = Path(__file__).resolve().parent
METHODS = ("G", "A", "R", "C", "P", "T")


def read(name):
    with (D / name).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def save(name, rows):
    stream = StringIO()
    out = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
    data = stream.getvalue().encode()
    if (D / name).exists():
        if (D / name).read_bytes() != data:
            raise RuntimeError("Different existing output " + name)
    else:
        (D / name).write_bytes(data)


def verify(name):
    for line in (D / name).read_text().splitlines():
        digest, path = line.split("  ", 1)
        if sha256((D / path).read_bytes()).hexdigest() != digest:
            raise ValueError(path)


def index():
    years = {}
    family = defaultdict(Counter)
    counts = Counter()
    for r in read("items.csv"):
        key = (r["id"], int(r["year"]))
        family[key][r["family"]] += int(r["cents"])
        counts[key] += 1
    for r in read("annual.csv"):
        key = (r["id"], int(r["year"]))
        assert key not in years
        if r["reported"]:
            assert datetime.strptime(r["filed"], "%Y-%m-%d") > datetime.strptime(
                r["end"], "%Y-%m-%d"
            )
            assert r["reported"] == r["audit_eps"], key
            assert key[1] + 1 == int(r["filed"][:4]) and int(r["filed"][5:7]) <= 3
        if r["adjusted"]:
            diff = int(r["adjusted"]) - int(r["reported"]) - sum(family[key].values())
            assert 2 * abs(diff) <= counts[key] + 2, (key, diff)
            assert str(diff) == r["rounding"] and counts[key] > 0
        else:
            assert counts[key] == 0
        years[key] = r
    assert len(years) == 42
    return years, family


def predict(g, a, old, items, prior):
    answer = dict.fromkeys(METHODS, "")
    if g is None:
        return answer, {}
    answer["G"] = g
    if old is not None:
        answer["T"] = 2 * g - old
    if a is None:
        return answer, {}
    answer["A"] = a
    if prior is None:
        return answer, {}
    repeated = {k: v for k, v in items.items() if v * prior.get(k, 0) > 0}
    answer.update(
        R=a - sum(repeated.values()),
        C=a - sum(max(v, 0) for v in repeated.values()),
        P=a - repeated.get("restructuring", 0),
    )
    return answer, repeated


def as_number(value):
    return int(value) if value != "" else None


def issue(years, family):
    result = []
    for (sym, y), row in sorted(years.items()):
        if not 2013 <= y <= 2024:
            continue
        key, prior = (sym, y), (sym, y - 1)
        prev = years[prior]
        if row["filed"] and prev["filed"]:
            assert prev["filed"] < row["filed"]
        ok_prev = row["basis"] == prev["basis"] and prev["basis"] != "gap"
        g = as_number(row["reported"]) if row["basis"] != "gap" else None
        a = as_number(row["adjusted"])
        old = as_number(prev["reported"]) if ok_prev else None
        p = family[prior] if ok_prev and prev["adjusted"] else None
        calls, rep = predict(g, a, old, family[key], p)
        reason = ""
        if calls["R"] == "":
            reason = row["issue"] or "Prior " + (prev["issue"] or "scope")
        result.append(
            dict(
                sample=("main" if y >= 2020 else "stress"),
                id=sym,
                origin=y,
                cutoff=row["filed"],
                basis=row["basis"],
                **calls,
                repeated=" ".join(f"{k}={v:+d}" for k, v in sorted(rep.items())),
                R_gap=reason,
            )
        )
    return result


def grade(years, calls):
    rows = []
    for r in calls:
        outcome = years[r["id"], r["origin"] + 1]
        valid = outcome["basis"] == r["basis"] and outcome["basis"] != "gap"
        if valid:
            assert r["cutoff"] < outcome["filed"]
        actual = int(outcome["reported"]) if valid else ""
        rows.append(
            dict(
                **r,
                actual=actual,
                settled=outcome["filed"] if valid else "",
                outcome_gap="" if valid else outcome["issue"] or "scope change",
            )
        )
    return rows


def draws(rows, differences):
    rng = np.random.default_rng(14011)
    weights = []
    result = {}
    for axis in ("id", "origin"):
        n, idx = np.unique([r[axis] for r in rows], return_inverse=True)
        counts = rng.multinomial(len(n), np.ones(len(n)) / len(n), size=5000)
        weights.append(counts[:, idx].astype("float64"))
    for axis, w in zip(
        ("issuer", "year", "cross"), [*weights, weights[0] * weights[1]]
    ):
        numerator = (w * differences[None, :]).sum(1)
        den = w.sum(1)
        loc = den > 0
        vals = numerator[loc] / den[loc]
        low, high = np.quantile(vals, [0.025, 0.975])
        result[axis + "_lo"] = round(float(low), 4)
        result[axis + "_hi"] = round(float(high), 4)
        result[axis + "_n"] = int(loc.sum())
    return result


def summarize(calls):
    summary, paired, omit, breakdown = [], [], [], []
    for sample in ("main", "stress"):
        allcases = [r for r in calls if r["sample"] == sample]
        common = [r for r in allcases if all(r[m] != "" for m in METHODS)]
        cases = [r for r in common if r["actual"] != ""]
        series = {m: np.array([r[m] for r in cases]) for m in [*METHODS, "actual"]}
        y = series["actual"]
        actual = np.sign(y - series["G"])
        for m in METHODS:
            errors = series[m] - y
            predicted = np.sign(series[m] - series["G"])
            matrix = np.zeros((3, 3), dtype=int)
            for x, z in zip(actual, predicted):
                matrix[x + 1, z + 1] += 1
            bal = (
                float(np.mean(matrix.diagonal() / matrix.sum(1)))
                if all(matrix.sum(1))
                else ""
            )
            summary.append(
                dict(
                    sample=sample,
                    method=m,
                    attempts=len(allcases),
                    issued=sum(r[m] != "" for r in allcases),
                    paired_issued=len(common),
                    n=len(y),
                    abs_sum=int(abs(errors).sum()),
                    mae=round(float(abs(errors).mean()), 4),
                    median_abs=float(np.median(abs(errors))),
                    rmse=round(float(np.mean(errors**2) ** 0.5), 4),
                    bias=round(float(errors.mean()), 4),
                    hits=int((actual == predicted).sum()),
                    opposite=int((actual * predicted < 0).sum()),
                    balanced=bal,
                    actual_rows_pred_cols_DFU=" / ".join(
                        " ".join(map(str, x)) for x in matrix
                    ),
                )
            )
            for ref in ("A", "G"):
                if ref == m:
                    continue
                delta = abs(errors) - abs(series[ref] - y)
                paired.append(
                    dict(
                        sample=sample,
                        method=m,
                        ref=ref,
                        n=len(y),
                        win=int((delta < 0).sum()),
                        lose=int((delta > 0).sum()),
                        tie=int((delta == 0).sum()),
                        diff_mae=round(float(delta.mean()), 4),
                        **draws(cases, delta),
                    )
                )
                for axis in ("id", "origin"):
                    for k in sorted({r[axis] for r in cases}):
                        sel = np.array([r[axis] == k for r in cases])
                        omit.append(
                            dict(
                                sample=sample,
                                method=m,
                                ref=ref,
                                axis=axis,
                                omitted=k,
                                n=int((~sel).sum()),
                                diff_mae=round(float(delta[~sel].mean()), 4),
                            )
                        )
            for sym in sorted({r["id"] for r in cases}):
                indexes = [i for i, r in enumerate(cases) if r["id"] == sym]
                breakdown.append(
                    dict(
                        sample=sample,
                        id=sym,
                        method=m,
                        n=len(indexes),
                        mae=round(float(abs(errors[indexes]).mean()), 4),
                        hits=int((actual[indexes] == predicted[indexes]).sum()),
                        opposite=int((actual[indexes] * predicted[indexes] < 0).sum()),
                    )
                )
    return summary, paired, omit, breakdown


def main():
    verify("protocol.sha256")
    verify("inputs.sha256")
    example, _ = predict(
        100, 104, 99, {"restructuring": 9, "deal": -5}, {"restructuring": 3, "deal": -2}
    )
    assert example == dict(G=100, A=104, R=100, C=95, P=95, T=101)
    assert predict(100, 104, 99, {"deal": -5}, {"deal": 2})[0]["R"] == 104
    assert predict(100, 104, None, {"deal": -5}, None)[0]["R"] == ""
    years, family = index()
    calls = issue(years, family)
    save("calls.csv", calls)
    evaluated = grade(years, calls)
    save("evaluated.csv", evaluated)
    for name, rows in zip(
        ("results", "paired", "omit", "by_company"), summarize(evaluated)
    ):
        save(name + ".csv", rows)
    print(
        "Verified",
        len(calls),
        "historical opportunities. See results.csv for common support.",
    )


if __name__ == "__main__":
    main()
