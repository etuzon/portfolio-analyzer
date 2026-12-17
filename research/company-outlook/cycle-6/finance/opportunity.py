"""Count opportunities from prior forecast files, without realized labels."""

from csv import DictReader, DictWriter
from decimal import Decimal as D
from io import StringIO
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOL = D("1e-10")
SIGN = {"positive": 1, "neutral": 0, "negative": -1}


def save(name, rows):
    buf = StringIO()
    writer = DictWriter(buf, rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    file = HERE / name
    data = buf.getvalue().encode()
    if file.exists():
        assert file.read_bytes() == data, name
    else:
        file.write_bytes(data)


def count(cycle, phase):
    name = HERE.parents[1] / f"cycle-{cycle}" / f"{phase}-predictions.csv"
    with name.open() as f:
        calls = list(DictReader(f))
    assert "actual" not in calls[0]
    up = down = changed = agreement_filter = opposite_v6 = 0
    for row in calls:
        repeat, v6 = row["persistence"], row["v6"]
        change = D(row["change_spread"])
        assert change.is_finite()
        conflict = SIGN[repeat] * change < -TOL
        up += conflict and repeat == "positive"
        down += conflict and repeat == "negative"
        changed += ("neutral" if conflict else repeat) != v6
        agreement_filter += repeat != "neutral" and repeat != v6
        opposite_v6 += SIGN[repeat] * SIGN[v6] < 0
    return dict(cycle=cycle, phase=phase, calls=len(calls), positive_to_neutral=up, negative_to_neutral=down,
                changed_vs_repetition=up+down, changed_vs_v6=changed, requiring_v6_agreement=agreement_filter,
                directly_opposed_by_v6=opposite_v6)


if __name__ == "__main__":
    rows = [count(i, stage) for i in range(2, 6) for stage in ("early", "final")]
    save("opportunity.csv", rows)
    print({k: sum(r[k] for r in rows) for k in rows[0] if k not in ("cycle", "phase")})
