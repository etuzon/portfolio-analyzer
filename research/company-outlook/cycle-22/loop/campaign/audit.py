"""Reproduce the exposed historical controls. No model text is executed."""
import csv
from collections import Counter
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from campaign import LEDGER, LEDGER_SHA


def rows():
    if sha256(LEDGER.read_bytes()).hexdigest() != LEDGER_SHA:
        raise ValueError("Changed exposed ledger")
    with LEDGER.open(newline="") as stream:
        data = [r for r in csv.DictReader(stream) if r["sample"] == "US"]
    if len(data) != 781 or len({(r["id"], r["year"]) for r in data}) != len(data):
        raise ValueError("Unexpected attempts or duplicate identity")
    return data


def outcome(r):
    if not all(r[k] for k in ("prev_op", "op", "prev_sales", "sales")):
        return None
    o, p, s, t = map(int, (r["prev_op"], r["op"], r["prev_sales"], r["sales"]))
    if min(s, t) <= 0:
        return None
    event = 200 * (p*s - o*t) < -s*t
    return event, event and o > 0 > p


def counts(data, key):
    tab = Counter((int(r[key]), outcome(r)[0]) for r in data)
    return [tab[w, e] for w, e in [(1, True), (1, False), (0, True), (0, False)]]


if __name__ == "__main__":
    sample = [r for r in rows() if r["pressure"] and r["base"] and r["actual"]]
    for r in sample:
        if outcome(r) != (int(r["actual"]), int(r["severe"])):
            raise ValueError((r["id"], r["year"]))
    print("US comparable warning decisions", len(sample))
    for key in ("base", "pressure"):
        print(key, "TP FP FN TN", *counts(sample, key),
              "serious detected", sum(int(r[key]) * int(r["severe"]) for r in sample))
    misses = [r for r in sample if outcome(r)[1] and r["pressure"] == "0"]
    for r in misses:
        delta = 100*(Decimal(r["op"])/int(r["sales"])-Decimal(r["prev_op"])/int(r["prev_sales"]))
        distance = date.fromisoformat(r["published"]) - date.fromisoformat(r["decision"])
        print(r["id"], r["year"], r["name"], "margin change pp", round(delta, 6),
              "decision to filing (days)", distance.days)
    print("Selected serious misses, TP FP FN TN")
    for key in ("base", "pressure", "annual", "v6", "v7", "early", "stream",
                "memory", "earned", "product_rule", "q3", "nine"):
        valid = [r for r in misses if r[key]]
        print(key, len(valid), "pairs", counts(valid, key) if valid else "unavailable")
