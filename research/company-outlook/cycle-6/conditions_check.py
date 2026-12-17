"""Verify the labor reports and policy ranges independently of the financial results."""

import csv
from fractions import Fraction
from hashlib import sha256
from html import unescape
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent


def rows(filename):
    with (HERE / filename).open() as stream:
        return list(csv.DictReader(stream))


def check_text(agency, raw, row):
    text = " ".join(unescape(re.sub("<[^>]*>", " ", raw.decode(errors="replace"))).split())
    if agency == "bls":
        rate = re.escape(str(float(row["unemployment"])))
        assert re.search(r"unemployment rate.{0,110}?\b" + rate + " percent", text, re.I), row
    else:
        text = re.sub("[‑–−]", "-", text)
        phrase = "target range for the federal funds rate"
        ranges = re.findall(r".{0,35}" + phrase + r".{0,75}", text, re.I)
        ceiling = str(Fraction(row["policy"]))
        whole, part = divmod(Fraction(row["policy"]), 1)
        if whole and part:
            ceiling = f"{whole}-{part}"
        assert any(f" to {ceiling} percent" in excerpt for excerpt in ranges), row


def check(archives):
    inputs = {r["period"]: r for r in rows("conditions.csv")}
    expected = {(slot, k) for slot in inputs for k in ("bls", "fomc")}
    for source in rows("conditions-archives.csv"):
        slot, agency = source["period"], source["agency"]
        expected.remove((slot, agency))
        row = inputs[slot]
        assert source["url"] == row[agency + "_url"]
        added = slot.endswith("06") and (agency == "bls" or slot == "202106")
        assert bool(source["additional_retrieval_utc"]) == added
        if not added:
            assert source["sha256"] == row[agency + "_sha256"]
        if archives:
            raw = (HERE.parents[2] / ".runtime" / source["archive"]).read_bytes()
            assert sha256(raw).hexdigest() == source["sha256"]
            check_text(agency, raw, row)
    assert not expected and len(inputs) == 25
    print("Verified 25 labor and policy release pairs", "including original text" if archives else "by receipt")


if __name__ == "__main__":
    check("--sources" in sys.argv)
