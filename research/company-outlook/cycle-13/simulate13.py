"""Check expected labels and magnitudes without interpreting any as financial grades."""

import hashlib
import json
from collections import Counter
from decimal import Decimal

from change13 import calculate
from files13 import save, verify
from oracle13 import LABELS, scenarios


def main():
    verify("controls")
    total = Counter()
    passed = Counter()
    configs = set()
    trace = hashlib.sha256()
    for regime, fault, j, pair, answers, expected in scenarios():
        key = regime, fault
        total[key] += 1
        data = json.dumps(pair, sort_keys=True).encode()
        configs.add(hashlib.sha256(data).digest())
        trace.update(data)
        if fault == "period":
            try:
                calculate(pair)
            except ValueError as err:
                assert str(err) == "Wrong quarter or year"
                passed[key] += 1
            continue
        labels = calculate(pair)
        observed = [labels[name][0] for name in (*LABELS, "deterioration")]
        assert answers == observed, (regime, fault, j, answers, observed)
        for name, desired in zip(LABELS, expected, strict=True):
            direction, num, reason, check = labels[name]
            if direction:
                assert Decimal(num) * 100 == desired and not reason
                assert check == int(fault != "history")
            else:
                assert not num and reason and not check
        passed[key] += 1
    assert total == passed
    save(
        "simulation.csv",
        [dict(regime=r, fault=f, n=n, passed=passed[r, f]) for (r, f), n in total.items()],
    )
    save(
        "control_counts.csv",
        [dict(attempted=sum(total.values()), distinct=len(configs), digest=trace.hexdigest())],
    )
    print(sum(total.values()), "tests", len(configs), "distinct input pairs")


if __name__ == "__main__":
    main()
