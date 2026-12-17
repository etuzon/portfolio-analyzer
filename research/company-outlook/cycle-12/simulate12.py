"""Run the actual interim reader on synthetic mini-filings against an independent statement."""

import sys
from collections import Counter

from checkpoint12 import D, read, write
from experiments12 import sign

sys.path.insert(0, str(D / "finance"))
import verify


def filing(r):
    f = r["fault"]
    s, n = r["sales"], r["parent"]
    previous = r["prior"]

    def tag(t, v, ctx="now", unit="usd", scale=0):
        return f'<ix:nonFraction contextRef="{ctx}" unitRef="{unit}" name="us-gaap:{t}" scale="{scale}" decimals="0" sign="{"-" if v < 0 else ""}">{abs(v)}</ix:nonFraction>'

    def context(name, y):
        k = 9 if name == "now" and f == "issuer" else 7
        segment = "<x:segment/>" if name == "now" and f == "segment" else ""
        day = "30" if f == "period" and name == "now" else "01"
        return f'<x:context id="{name}"><x:entity><x:identifier>{k}</x:identifier>{segment}</x:entity><x:period><x:startDate>{y}-07-{day}</x:startDate><x:endDate>{y}-09-30</x:endDate></x:period></x:context>'

    sales = tag(
        "CostOfRevenue" if f == "reclass" else "Revenues",
        -s if f == "sign" else s,
        unit="eur" if f == "unit" else "usd",
        scale=3 if f == "scale" else 0,
    )
    if f == "duplicate":
        sales += tag("Revenues", s + 1)
    return (
        f'<html xmlns:x="{verify.XBRL[1:-1]}" xmlns:ix="{verify.IX[1:-1]}">'
        + context("now", 2026)
        + context("prior", 2025)
        + '<x:unit id="usd"><x:measure>iso4217:USD</x:measure></x:unit><x:unit id="eur"><x:measure>iso4217:EUR</x:measure></x:unit>'
        + sales
        + tag("Revenues", previous, "prior")
        + ("" if f == "missing" else tag("NetIncomeLoss", n))
        + tag("ProfitLoss", r["group"])
        + tag(verify.NCI, r["nci"])
        + "</html>"
    ).encode()


def decide(raw, reported, peers, event, signals, currency):
    facts, unsupported, conflicts, *_ = verify.parse(raw, "7", "2026-09-30")
    current = facts.get(("2026-07-01", "2026-09-30"), {})
    prior = facts.get(("2025-07-01", "2025-09-30"), {}).get("Revenues")
    n, g, s, m = [current.get(k) for k in (verify.PARENT, verify.GROUP, "Revenues", verify.NCI)]
    cap = reported["capex"]
    due = reported["due"]
    record = dict(
        cash_gap=int(due > reported["cash"]) if due is not None else "",
        fcf=reported["ocf"] - cap if cap >= 0 else "",
        thin=int(0 < reported["prior"] < 1000000 or reported["sales"] < 1000000),
    )

    def result(status, call="", alt=""):
        return dict(status=status, call=call, alternative=alt, **record)

    if event:
        return result("event")
    if len({v["owner"] for v in peers if v["comparable"]}) < 2:
        return result("peers")
    if (
        currency != "USD"
        or conflicts
        or unsupported
        or cap < 0
        or (s, prior) != (reported["sales"], reported["prior"])
    ):
        return result("accounting")
    if None in (g, n, m, due) or prior <= 0 or s <= 0:
        return result("insufficient")
    if g - n != m + reported["preferred"] or n != reported["parent"]:
        return result("accounting")
    from statistics import median

    growth = 100 * float(s / prior - 1) - median(v["growth"] for v in peers)

    def calc(earn):
        return sign(growth, 100 * float(earn / s) - median(v["margin"] for v in peers))

    return result("reduced" if min(signals) < 0 < max(signals) else "limited", calc(n), calc(g))


def run():
    results = []
    for row in read(D / "controls.csv") + read(D / "extra_controls.csv"):
        r = {k: (int(v) if v.lstrip("-").isdigit() else v or None) for k, v in row.items()}
        f = r["fault"]
        peers = [
            dict(growth=0, margin=5, owner=1, comparable=True),
            dict(
                growth=0, margin=5, owner=1 if f == "affiliates" else 2, comparable=f != "unrelated"
            ),
        ]
        params = {
            k: r[k]
            for k in ("capex", "due", "cash", "ocf", "prior", "sales", "parent", "preferred")
        }
        actual = decide(
            filing(r),
            params,
            peers,
            f == "event",
            [1, -1 if f == "contradiction" else 1],
            "EUR" if f == "fx" else "USD",
        )
        expected = [
            row[x]
            for x in [
                "expected_status",
                "expected",
                "alternative",
                "expected_cash_gap",
                "expected_fcf",
                "thin",
            ]
        ]
        assert list(map(str, actual.values())) == expected, (row, actual)
        results.append(dict(case=r["case"], **actual))
    assert len(results) == 26460
    write(D / "simulation_results.csv", results)
    print(len(results), Counter(x["status"] for x in results))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    run()
