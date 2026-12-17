"""Replay only the exposed Israeli note study from manually read issuer reports."""
from csv import DictReader, DictWriter
from datetime import date
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGES = ("inventory", "raw", "wip", "finished")


def keyed(name):
    with (HERE / name).open() as fp:
        rows = list(DictReader(fp))
    result = {r["id"]: r for r in rows}
    assert len(result) == len(rows) == 36
    return result


def save(name, rows):
    with (HERE / name).open("w", newline="") as fp:
        writer = DictWriter(fp, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def change(r, col):
    return 100 * (Fraction(r[col], r["sales"]) - Fraction(r[col+"_p"], r["sales_p"]))


def decline(r):
    return int(change(r, "oi") < Fraction(-1, 2))


def summary(rows, method):
    cases = [r for r in rows if r[method] is not None]
    n = len(cases)
    tp, fp, fn, tn = [sum((r[method], r["event"]) == pair for r in cases)
                      for pair in ((1, 1), (1, 0), (0, 1), (0, 0))]
    assert tp + fp + fn + tn == n
    recall = tp / (tp + fn) if tp + fn else None
    specificity = tn / (tn + fp) if tn + fp else None
    return dict(method=method, n=n, tp=tp, fp=fp, fn=fn, tn=tn,
                severe_misses=sum(r["severe"] and not r[method] for r in cases),
                accuracy=(tp + tn) / n if n else None,
                balanced=(recall+specificity)/2 if None not in (recall, specificity) else None,
                precision=tp/(tp+fp) if tp+fp else None, recall=recall, specificity=specificity,
                q3_fn=sum(r["event"] and not r["q3"] for r in cases),
                q3_fp=sum(not r["event"] and r["q3"] for r in cases))


def main():
    sources, raw = keyed("sources.csv"), keyed("statements.csv")
    assert sources.keys() == raw.keys()
    public = {k: date.fromisoformat(r["public"][:10]) for k, r in sources.items()}
    data = {k: {col: int(v) for col, v in r.items() if col != "id" and v != ""}
            for k, r in raw.items()}
    for k, row in data.items():
        yr = 2000 + int(k[-2:])
        assert sources[k]["period_end"] == f"{yr}-" + ("09-30" if "q" in k else "12-31")
        assert public[k] > date.fromisoformat(sources[k]["period_end"])
        assert row["sales"] > 0 and row["sales_p"] > 0
        if "inventory" in row:
            for suffix in ("", "_p"):
                parts = [row[i+suffix] for i in STAGES[1:]]
                if "other"+suffix in row:
                    parts.append(row["other"+suffix])
                assert row["inventory"+suffix] == sum(parts), k
    rows = []
    for c in "tks":
        for origin in range(2020, 2025):
            y = origin - 2000
            cutoff = date(origin, 12, 12)
            a, q, out = f"{c}{y-1}", f"{c}q{y}", f"{c}{y+1}"
            assert public[a] <= cutoff and public[q] <= cutoff
            assert cutoff < public[out] <= date(origin + 2, 6, 30)
            assert sources[a]["cik"] == sources[q]["cik"] == sources[out]["cik"]
            annual, quarter, outcome = data[a], data[q], data[out]
            event = decline(outcome)
            row = dict(issuer=sources[a]["issuer"], origin=cutoff.strftime("%d/%m/%Y"),
                       notes_id=a, q3_id=q, result_id=out, delta_pp=float(change(outcome, "oi")),
                       event=event, severe=int(event and outcome["oi_p"] > 0 > outcome["oi"]),
                       none=0, all=1, q3=decline(quarter), annual=decline(annual))
            row.update({s: int(change(annual, s) > 0) for s in STAGES})
            row.update({s+"_amount": int(annual[s] > annual[s+"_p"]) for s in STAGES})
            row["receivables"] = int(change(annual, "receivables") > 0)
            row["gross"] = int(change(annual, "gross") < 0)
            rows.append(row)
    assert len(rows) == 15
    save("notes.csv", rows)
    save("metrics.csv", [summary(rows, k) for k in list(rows[0])[8:]])


if __name__ == "__main__":
    main()
