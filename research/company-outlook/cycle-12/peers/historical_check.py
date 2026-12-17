"""Validate FY 2023 disclosure anchors and produce the historical eligibility table."""
import csv
from collections import Counter
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
HEADERS = ("cik", "cluster", "grade", "reason_en", "reason_he")


def render(source=None):
    with (HERE / "historical-notes.psv").open() as f:
        decisions = list(csv.DictReader(f, delimiter="|"))
    with (HERE / "historical-sources.csv").open() as f:
        records = {r["cik"]: r for r in csv.DictReader(f)}
    assert len(records) == len(decisions) == 29
    assert set(records) == {r["cik"] for r in decisions}
    counts = Counter()
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=HEADERS, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in decisions:
        c = row["cik"]
        r = records[c]
        assert r["afiled"] <= "2024-12-12" and r["a"].replace("-", "") in r["url"]
        assert row["grade"] in {"A", "B", "U", "X"}
        assert bool(row["cluster"]) == (row["grade"] in {"A", "B"})
        if source:
            data = (source / (c + ".txt")).read_bytes()
            assert sha256(data).hexdigest() == r["passage"]
            text = " ".join(data.decode().split()).casefold()
            for term in row["term"].split(";"):
                assert term.casefold() in text, (c, term)
        counts[r["sic"], row["cluster"]] += 1
        writer.writerow(row)
    return output.getvalue(), counts


if __name__ == "__main__":
    generated, count = render(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    target = HERE / "historical.csv"
    if target.exists():
        assert target.read_text() == generated
    else:
        target.write_text(generated)
    print(count)
