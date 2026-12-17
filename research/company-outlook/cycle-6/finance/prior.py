"""Reconcile selected earlier balances and outlays. No replacement forecasts or outcomes."""

import gzip
import json
import re
from decimal import Decimal as D
from sys import argv

from documents import HERE, SEC, SOURCE, content, link
from gaps import DAY, label, read, relevant, save

MM = D(10**6)
# Filing inputs in USD millions, including conversion from USD thousands for Knight-Swift.
# First three columns are the SEC identifier, primary file suffix and prior sales.
RAW = {
    "IBM": ("0000051143", "ibm-20241231_d2.htm", 61860),
    "HP": ("0000047217", "hpq-20241031.htm", 53718),
    "HPE": ("0001645590", "hpe-20241031.htm", 29135),
    "Cummins": ("0000026172", "cmi-20241231.htm", 34065),
    "PayPal": ("0001633917", "pypl-20241231.htm", 29771),
    "Baker Hughes": ("0001701605", "bkr-20241231.htm", 25506),
    "Tenet": ("0000070318", "thc-20241231.htm", 20548),
    "Novelis": ("0001304280", "nvl-20250331.htm", 16210),
    "BorgWarner": ("0000908255", "bwa-20241231.htm", 14198),
    "Knight-Swift": ("0001492691", "knx-20241231.htm", D("7141.766")),
}


def run():
    cases = {r["cik"]: r for r in relevant("final") if r["year"] == 2025}
    tags = {r["accession"]: r for r in read(HERE / "tags.csv")}
    machinery = {r["accession"]: r["machinery"] for r in read(HERE / "machinery.csv")}
    with gzip.open(SOURCE / "final-baseline.jsonl.gz", "rt") as f:
        orig = {
            r["cik"]: r
            for r in map(json.loads, f)
            if r["year"] == 2025 and r["cik"] in cases
        }
    rows, facts = [], {}
    for name, (cik, file, prior) in RAW.items():
        r = cases[cik]
        a = r["accession"]
        filings = orig[cik]
        tags_for_case = tags.get(a, {})
        tags_for_case["machinery"] = machinery.get(a)
        url = SEC + str(int(cik)) + "/" + a.replace("-", "") + "/" + file
        if "--archives" in argv:
            filed, end, primary = link(cik, a)
            assert filed == r["filed"] and end == r["end"]
            if name == "IBM":
                assert file.encode() in content(primary)
            else:
                assert url == primary
            html = content(url)
            if name == "Knight-Swift":
                for concept, value in (
                    ("MachineryAndEquipment", "819,150"),
                    ("OtherProductiveAssets", "438"),
                ):
                    assert re.search(
                        'name="us-gaap:PaymentsToAcquire'
                        + concept
                        + '"[^>]*scale="3"[^>]*>'
                        + value,
                        html.decode(),
                    )
        assert a == filings["accession"]
        sales = [
            v
            for k, start, end, v in filings["facts"]
            if k
            in (
                "Revenues",
                "SalesRevenueNet",
                "RevenueFromContractWithCustomerExcludingAssessedTax",
            )
            and start
            and 335 <= (DAY(end) - DAY(start)).days + 1 <= 395
            and 335 <= (DAY(r["end"]) - DAY(end)).days <= 395
        ]
        assert set(sales) == {prior * MM}
        facts[name] = {
            k: D(v) / MM for k, v in tags_for_case.items() if k != "accession" and v
        }
        facts[name]["sales"] = D(r["sales"]) / MM
        peers = [
            p
            for p in cases.values()
            if not p["gap"]
            and p["cik"] != cik
            and p["sic"] == r["sic"]
            and abs((DAY(p["end"]) - DAY(r["end"])).days) <= 120
        ]
        rows.append(
            {
                "name": name,
                "cik": cik,
                "accession": a,
                "fiscal": r["end"],
                "filed": r["filed"],
                "gap": r["gap"],
                "sales_usd_m": facts[name]["sales"],
                "prior_sales_usd_m": prior,
                "sic": r["sic"],
                "eligible_peers": " ".join(p["cik"] for p in peers),
                "source": label({**r, **tags_for_case}),
                "url": url,
            }
        )
    # An eligible firm can itself become a peer when the last missing input is supported.
    scenarios = []

    def record(name, case, value, metric="debt"):
        revenue = facts[name]["sales"]
        scenarios.append(
            {
                "name": name,
                "case": case,
                "metric": metric,
                "sales_usd_m": revenue,
                "value_usd_m": value,
                "percent_of_sales": round(100 * value / revenue, 6)
                if value is not None
                else None,
            }
        )

    ibm = facts["IBM"]
    assert ibm["lease_total"] == ibm["lease_current"] + ibm["lease_later"] == 54943
    assert ibm["later"] == 49884 and ibm["lease_current"] == 5059
    assert ibm["short"] - ibm["lease_current"] == 30
    record("IBM", "including_finance_leases", ibm["lease_total"])
    record("IBM", "plant_only", ibm["ocf"] - ibm["plant"], "fcf")
    record("IBM", "plant_and_software", ibm["ocf"] - ibm["plant"] - 637, "fcf")
    for name, current, noncurrent, face in (
        ("HP", 1358, 8263, 9748),
        ("HPE", 3969, 13504, 17660),
    ):
        r = orig[RAW[name][0]]
        t = {k: v / MM for k, a, b, v in r["facts"] if b == r["end"] and not a}
        assert t["LongTermDebtCurrent"] == current and t["LongTermDebt"] == face
        record(name, "current_plus_noncurrent", current + noncurrent)
        record(name, "face", face)
    assert 9748 - 47 - 11 - 21 - 48 == 1358 + 8263
    assert 17660 - 58 - 53 - 76 == 3969 + 13504
    c = facts["Cummins"]
    assert c["broad"] == c["lease_later"] + c["current"] == 5444
    record("Cummins", "including_finance_leases", c["broad"])
    p = facts["PayPal"]
    assert 10574 - 78 - 1191 == 9305 and 9305 + 574 == p["later"] == 9879
    record("PayPal", "includes_paidy", p["later"] + 1191)
    b = facts["Baker Hughes"]
    assert b["lease_later"] + b["current_debt"] == b["all"] == 6023
    record("Baker Hughes", "unresolved_current_component", None)
    t = facts["Tenet"]
    assert t["lease_total"] - 94 == t["lease_later"] + t["lease_current"] == 13173
    record("Tenet", "face", t["lease_total"])
    record("Tenet", "carrying", t["lease_current"] + t["lease_later"])
    n = facts["Novelis"]
    assert n["ocf"] == 951 and n["other"] == 1689
    assert n["total"] + 15 == n["lease_current"] + n["lease_later"] == 5805
    record("Novelis", "capital_expenditures", n["ocf"] - n["other"], "fcf")
    b = facts["BorgWarner"]
    assert b["continuing"] == 1382 and b["discontinued"] == -30 and b["assets"] == 671
    record("BorgWarner", "continuing_only", b["continuing"] - b["assets"], "fcf")
    record(
        "BorgWarner",
        "include_discontinued_ocf",
        b["continuing"] + b["discontinued"] - b["assets"],
        "fcf",
    )
    k = facts["Knight-Swift"]
    assert (k["ocf"], k["other"], k["machinery"]) == (
        D("799.063"),
        D("0.438"),
        D("819.150"),
    )
    record("Knight-Swift", "held_for_sale_only_rejected", k["ocf"] - k["other"], "fcf")
    record("Knight-Swift", "purchases", k["ocf"] - k["machinery"], "fcf")
    record(
        "Knight-Swift",
        "issuer_after_disposals",
        k["ocf"] + D("253.923") - k["machinery"],
        "fcf",
    )
    save("filings.csv", rows)
    save("definitions.csv", scenarios)
    print(len(rows), "selected prior issuers.", len(scenarios), "definition checks.")


if __name__ == "__main__":
    run()
