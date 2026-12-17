"""Verify June release observations, including the 2020 annual roster added in this study."""

from datetime import datetime
from hashlib import sha256
import sys
from population import HERE, ROOT, SIX, rows, store
from conditions_check import check_text

store.HERE = HERE


def verify(source):
    lookup = {(r["period"], r["agency"]): r for r in rows(SIX / "conditions-archives.csv")}
    values = {r["period"]: r for r in rows(SIX / "conditions.csv")}
    observations = list(store.entries("conditions.csv"))
    assert [int(r["year"]) for r in observations] == list(range(2012, 2026))
    if source:
        stamp, url, digest = (
            (ROOT / ".runtime/f011-cycle7/bls-june2020.receipt").read_text().split()
        )
        receipts = []
        for r in observations:
            slot = r["year"] + "06"
            for agency in ("bls", "fomc"):
                if slot != "202006":
                    doc = lookup[slot, agency]
                else:
                    doc = dict(
                        period=slot,
                        agency=agency,
                        url=url if agency == "bls" else r["fomc_url"],
                        archive="f011-cycle7/bls-june2020.htm"
                        if agency == "bls"
                        else "f011-cycle3/fed2020.htm",
                        sha256=digest if agency == "bls" else r["fomc_sha256"],
                        additional_retrieval_utc=stamp if agency == "bls" else "",
                    )
                raw = (ROOT / ".runtime" / doc["archive"]).read_bytes()
                assert sha256(raw).hexdigest() == doc["sha256"]
                check_text(
                    agency,
                    raw,
                    dict(
                        unemployment=r["may_unemployment_sa_pct"], policy=r["fed_target_upper_pct"]
                    ),
                )
                receipts.append(doc)
        store.write("condition-receipts.csv", receipts)
    receipts = list(store.entries("condition-receipts.csv"))
    assert len(receipts) == 28
    for r in observations:
        slot = r["year"] + "06"
        for agency in ("bls", "fomc"):
            (receipt,) = [
                doc for doc in receipts if (doc["period"], doc["agency"]) == (slot, agency)
            ]
            assert receipt["url"] == r[agency + "_url"]
            if slot != "202006":
                assert receipt == lookup[slot, agency]
                assert float(values[slot]["unemployment"]) == float(r["may_unemployment_sa_pct"])
                assert float(values[slot]["policy"]) == float(r["fed_target_upper_pct"])
            when = datetime.strptime(
                r["released_et_0830" if agency == "bls" else "decision"], "%d/%m/%Y"
            )
            assert when.strftime("%Y%m") == slot
    print(
        "14 June selection dates, 28 releases checked",
        "with originals" if source else "against receipts",
    )


if __name__ == "__main__":
    verify("--sources" in sys.argv)
