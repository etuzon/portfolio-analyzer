"""Reconcile a previously known group and vary one input definition. No grade calculation."""

import gzip
import sys
from decimal import Decimal as D
from hashlib import sha256

from review import HERE, MATH, ROOT, baseline, day, forecast, read, save, statements

ORIGINAL = ROOT.parent / "cycle-4"
MILLION = D(1_000_000)


def verify_archive(name):
    for item in read(HERE / name):
        path = HERE.parents[3] / ".runtime/f011-cycle5-finance" / (item["url"].split("/")[-1] + ".gz")
        assert sha256(gzip.decompress(path.read_bytes())).hexdigest() == item["sha256_raw_htm"]


def run():
    facts = {item["cik"]: item for item in read(HERE / "capital-spending.csv")}
    source = {
        r["cik"]: r
        for r in statements(ORIGINAL / "final-baseline.jsonl.gz")
        if r["year"] == 2022 and r["cik"] in facts
    }
    calls = {
        r["cik"]: r
        for r in read(ORIGINAL / "final-predictions.csv")
        if r["year"] == "2022" and r["cik"] in facts
    }
    assert facts.keys() == source.keys() == calls.keys()
    links = read(HERE / "capital-sources.csv")
    group = {}
    for cik, r in source.items():
        f = facts[cik]
        assert (
            f["accession"] == r["accession"]
            and f["filed"] == day(r["filed"])
            and f["fiscal"] == day(r["end"])
        )
        prefix = f"/data/{int(cik)}/" + r["accession"].replace("-", "") + "/"
        assert sum(prefix in entry["url"] for entry in links) == 1
        m = baseline(r)
        _, prev, _ = MATH["from_usd"](r, True)
        assert D(f["prior_sales_usd_m"]) == prev[-1] / MILLION
        sales = m["sales"] / MILLION
        cash = m["cash"] / MILLION
        capex = m["capex"] / MILLION
        extra = D(f["additional_usd_m"])
        assert sales == D(f["sales_usd_m"]) and cash == D(f["operating_cash_usd_m"])
        assert capex == D(f["tangible_usd_m"])
        debt = D(f["model_debt_usd_m"])
        assert m["m"]["leverage"] == -100 * debt / sales
        carrying = D(f["current_carrying_usd_m"]) + D(f["noncurrent_carrying_usd_m"])
        if cik == "0001333835":
            assert carrying == debt - D("1.076") - D("1.032")
        else:
            assert debt == carrying
        broad = 100 * (cash - capex - extra) / sales
        m["broad"] = dict(m["m"], cash=broad)
        if cik == "0001121142":
            assert cash == 294 - 13 and capex + extra == 234 and broad == m["by_asset"]["cash"]
            assert 294 - (capex + extra) == 60
        else:
            assert m["by_asset"]["cash"] == m["m"]["cash"]
        group[cik] = m

    results = []
    for cik in ("0001333835", "0001738177"):
        call = calls[cik]
        keys = [cik, *call["peers"].split()]
        assert set(keys) == facts.keys()
        for label, mode in [("v6", "m"), ("broader_Maxar_only", "by_asset"), ("broader_all", "broad")]:
            expected, gaps = forecast([group[k] for k in keys], mode)
            if label == "v6":
                assert expected["score"] == D(call["score"]) and expected["v6"] == call["v6"]
            margin = group[cik][mode]["cash"]
            results.append(
                {
                    "issuer": facts[cik]["issuer"],
                    "scenario": label,
                    "fcf_margin_pct": round(margin, 6),
                    "peer_median_pct": round(margin - gaps["cash"], 6),
                    "fcf_gap_pp": round(gaps["cash"], 6),
                    "score": expected["score"],
                    "v6": expected["v6"],
                    "persistence": expected["persistence"],
                    "cash_persistence": expected["cash_persistence"],
                }
            )
    save("capital-results.csv", results)
    if sys.argv[1:] == ["--sources"]:
        verify_archive("capital-sources.csv")
    print(len(results), "capital spending comparisons on prior inputs, zero new grades")


if __name__ == "__main__":
    run()
