"""Reconstruct bilateral growth projections from exact-decimal issuer statements."""

from pathlib import Path
from decimal import Decimal as Q
from io import StringIO
import csv, hashlib
import numpy as np

D = Path(__file__).resolve().parent


def save(name, rows):
    f = StringIO()
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    raw = f.getvalue().encode()
    dst = D / name
    if dst.exists():
        assert dst.read_bytes() == raw, name
    else:
        dst.write_bytes(raw)


def data():
    with (D / "reports.csv").open() as f:
        series = {r["key"]: r for r in csv.DictReader(f)}
    assert len(series) == 41
    return series


def direction(x):
    bound = Q("1.0000000001")
    return 1 if x > bound else -1 if x < -bound else 0


def grow(inputs, s, y, p):
    current = inputs[f"{s}{y}{p}"]
    prior = inputs[f"{s}{y - 1}{p}"]
    basis = Q(current["comparative_USD_m"])
    assert basis > 0
    if basis != Q(prior["USD_m"]):
        return ""
    return 100 * (Q(current["USD_m"]) / basis - 1)


def call(inputs, target, y):
    cutoff = f"{y}-12-12"
    partner = "AXL" if target == "GM" else "GM"
    share = inputs[f"AXL{y - 1}FY"]
    assert Q(share["GM_sales_pct"]) > 0 and share["filed"] <= cutoff
    return dict(
        target=target,
        partner=partner,
        origin=y,
        cutoff=cutoff,
        exposure=share["GM_sales_pct"],
        partner_q3=grow(inputs, partner, y, "Q3"),
        own_q3=grow(inputs, target, y, "Q3"),
        own_q1=grow(inputs, target, y, "Q1"),
        zero=Q(0),
    )


methods = ["partner_q3", "own_q3", "own_q1", "zero"]


def evaluate():
    series = data()
    results = []
    omitted = []
    calls = []
    grades = []
    for target in ("AXL", "GM"):
        rows = []
        for y in range(2018, 2025):
            pre = {k: r for k, r in series.items() if r["filed"] <= f"{y}-12-12"}
            r = call(pre, target, y)
            calls.append(r)
            act = series[f"{target}{y + 1}Q1"]
            assert f"{y + 1}-04-01" <= act["filed"] <= f"{y + 1}-06-30"
            actual = grow(series, target, y + 1, "Q1")
            reason = " ".join(k for k, v in {**r, "actual": actual}.items() if v == "")
            g = dict(**r, outcome_date=act["filed"], actual=actual, revised=reason)
            grades.append(g)
            if not reason:
                rows.append(g)
        n = len(rows)
        rng = np.random.default_rng(14012)
        idx = rng.integers(n, size=(5000, n))
        for method in methods:
            matrix = np.zeros((3, 3), int)
            for r in rows:
                matrix[1 + direction(r["actual"]), 1 + direction(r[method])] += 1

            def errors(m):
                return np.array([float(r[m] - r["actual"]) for r in rows])

            a = errors(method)
            diff = abs(a) - abs(errors("own_q3"))
            samples = diff[idx].mean(1)
            low, high = np.quantile(samples, [0.025, 0.975])
            count = matrix.sum(1)
            bal = np.mean(matrix.diagonal() / count) if all(count) else ""
            results.append(
                dict(
                    target=target,
                    method=method,
                    attempts=7,
                    issued=sum(r[method] != "" for r in calls if r["target"] == target),
                    n=n,
                    hits=matrix.trace(),
                    accuracy=matrix.trace() / n,
                    balanced=bal,
                    opposite=matrix[0, 2] + matrix[2, 0],
                    actual_rows_pred_cols_DFU=" / ".join(
                        " ".join(map(str, x)) for x in matrix
                    ),
                    mae=abs(a).mean(),
                    rmse=(np.mean(a**2)) ** 0.5,
                    delta_vs_own_q3=diff.mean(),
                    wins=sum(diff < 0),
                    losses=sum(diff > 0),
                    lo=low,
                    hi=high,
                )
            )
            for i, r in enumerate(rows):
                omitted.append(
                    dict(
                        target=target,
                        method=method,
                        origin_removed=r["origin"],
                        delta_vs_own_q3=np.delete(diff, i).mean(),
                    )
                )
    for name, records in [
        ("calls", calls),
        ("evaluated", grades),
        ("results", results),
        ("omit", omitted),
    ]:
        save(name + ".csv", records)


if __name__ == "__main__":
    for name in ("protocol", "inputs"):
        for line in (D / (name + ".sha256")).read_text().splitlines():
            digest, path = line.split("  ", 1)
            assert hashlib.sha256((D / path).read_bytes()).hexdigest() == digest
    evaluate()
