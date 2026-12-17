"""Size of competing vetoes using earlier predictions only. No realized labels."""

from csv import DictReader, DictWriter
from decimal import Decimal
from io import StringIO
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOLERANCE = Decimal("1e-10")


def opportunity(cycle, phase):
    predictions = HERE.parents[1] / f"cycle-{cycle}" / f"{phase}-predictions.csv"
    with predictions.open() as stream:
        rows = list(DictReader(stream))
    assert "actual" not in rows[0]
    disjoint = opposed = 0
    for row in rows:
        sign = {"negative": -1, "neutral": 0, "positive": 1}[row["persistence"]]
        spread = Decimal(row["cash_spread"])
        disjoint += {row["persistence"], row["v6"]} == {"positive", "negative"}
        opposed += sign * spread < -TOLERANCE
    return dict(cycle=cycle, phase=phase, calls=len(rows), opposite_v6=disjoint, opposite_fcf=opposed)


if __name__ == "__main__":
    result = [opportunity(i, phase) for i in (2, 3, 4) for phase in ("early", "final")]
    buffer = StringIO()
    writer = DictWriter(buffer, result[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(result)
    output = HERE / "opportunity.csv"
    expected = buffer.getvalue().encode()
    if output.exists():
        assert expected == output.read_bytes()
    else:
        output.write_bytes(expected)
    print({k: sum(r[k] for r in result) for k in ("calls", "opposite_v6", "opposite_fcf")})
