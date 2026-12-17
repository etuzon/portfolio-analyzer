"""Independently check the open quarterly ledger. Do not read or evaluate later releases."""
import json
from datetime import datetime, timedelta
from decimal import Decimal as D
from hashlib import sha256
from statistics import median

from guidance import DAY, EVENTS, MILLION, amounts, direction, read

FORWARD = EVENTS / "forward"
# Six manual quarterly midpoint readings from the exhibits and latest actual/prior, USD millions.
GUIDES = {
    "ADBE": ("6100 6275 6455 6695 6825 7325", "7300", "7350", "6866", "6194", "2026-11-27", "FY2027Q1"),
    "DOCU": ("806 827 824 867 888 911", "910", "912", "896.906", "818.350", "2026-10-31", "2027-01-31"),
    "ZM": ("1212.5 1232.5 1222.5 1267.5 1277.5 1295.5", "1293", "1298", "1290.638", "1229.835",
           "2026-10-31", "FY2027Q4"),
}


def main():
    record = json.loads((FORWARD / "record.json").read_text())
    stamp = record["recorded_utc"]
    today = datetime.fromisoformat(stamp).date()
    assert today == DAY("2026-12-12")
    assert record["pending"] == 3 and record["validation_credit"] == 0
    assert record["announcement_cutoff"] == "2027-03-31" and record["filing_cutoff"] == "2027-04-30"
    assert record["manifest_sha256"] == sha256((FORWARD / "forecasts.sha256").read_bytes()).hexdigest()
    for filename in ["forecasts.sha256", "protocol.sha256"]:
        for line in (FORWARD / filename).read_text().splitlines():
            digest, name = line.split("  ")
            assert sha256((FORWARD / name).read_bytes()).hexdigest() == digest

    calls = read(FORWARD / "forecasts.csv")
    lagged = read(FORWARD / "lagged-errors.csv")
    assert len(calls) == len(GUIDES) == 3 and len(lagged) == 12
    for company, (seq, lo, hi, last, prev, prior_end, target) in GUIDES.items():
        r, = [x for x in calls if x["symbol"] == company]
        assert r["status"] == "pending" and r["recorded_utc"] == stamp and r["target"] == target
        assert DAY(r["target_start"]) == DAY(prior_end) + timedelta(days=1)
        assert DAY(r["target_start"]) <= DAY(r["issued"]) < today < DAY(prior_end) + timedelta(days=75)
        adobe = company == "ADBE"
        assert bool(int(r["extra_week"])) == bool(int(r["last_periodic_pending"])) == adobe
        assert r["target_end"] == ("" if adobe else "2027-01-31")
        filings = [x for x in read(FORWARD / "inputs/since-release.csv")
                   if x["symbol"] == company and x["form"].startswith("8-K")]
        assert [x["accession"] for x in filings] == [r["accession"]]
        releases = sorted((x for x in read(FORWARD / "inputs/releases.csv") if x["symbol"] == company),
                          key=lambda x: x["released"])
        raw = list(map(D, seq.split()))
        assert len(releases) == 6 and r["issued"] == releases[-1]["released"]
        assert r["accession"] == releases[-1]["accession"]
        quarters = amounts(company, FORWARD)
        for i, entry in enumerate(releases):
            assert raw[i] * MILLION == (D(entry["low_usd"]) + D(entry["high_usd"])) / 2
            if i == 5 and adobe:
                assert prior_end not in quarters
                continue
            end = max(e for e in quarters if e < entry["released"])
            assert quarters[end][1] == D(entry["sales_usd"]) and DAY(quarters[end][0]) <= today
            if i < 5:
                assert quarters[end][0] < r["issued"]
        assert [D(releases[-1][f + "_usd"]) / MILLION for f in ["low", "high", "sales", "prior"]] == list(
            map(D, (lo, hi, last, prev)))
        ratios = []
        for i in range(4):
            g, outcome = releases[i:i+2]
            assert g["released"] < outcome["released"] < r["issued"]
            h, = [h for h in lagged if h["accession"] == g["accession"]]
            assert h["result_accession"] == outcome["accession"]
            ratio = raw[i] * MILLION / D(outcome["sales_usd"])
            assert abs(ratio - D(h["ratio"])) < D("1e-13")
            ratios.append(ratio)
        assert r["past_results"].split() == [x["released"] for x in releases[1:-1]]
        factor = median(ratios)
        assert abs(factor - D(r["median_ratio"])) < D("1e-13")
        anchor = releases[2]
        year = D(anchor["sales_usd"]) / MILLION
        assert quarters[r["year_end"]] == (r["year_filed"], year * MILLION)
        assert r["year_filed"] < r["issued"] and r["year_end"] < anchor["released"]
        expect = dict(raw=raw[-1], adjusted=raw[-1] / factor, last=D(last), year=year, growth=year * D(last) / D(prev))
        assert expect["adjusted"] > D(hi) and r["always_up_direction"] == "up"
        for name, estimate in expect.items():
            assert abs(estimate - D(r[name + "_m"])) < D("1e-8")
            assert direction(estimate, year) == r[name + "_direction"]
        print(company, target, "USD million", {name: round(v, 6) for name, v in expect.items()}, r["status"])


if __name__ == "__main__":
    main()
