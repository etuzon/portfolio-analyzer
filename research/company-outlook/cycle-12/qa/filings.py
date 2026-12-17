"""Recover signed evidence from original filings. No use of the implementation's XML reader."""

import re
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from xml.etree import ElementTree as ET
from support import *

S = (
    "Revenues",
    "SalesRevenueNet",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
)
NI, PL, NCI = (
    "NetIncomeLoss",
    "ProfitLoss",
    "NetIncomeLossAttributableToNoncontrollingInterest",
)
Q = "2026-07-01", "2026-09-30"
QOLD = "2025-07-01", "2025-09-30"


def decode(body, k, unit="USD", prefix="us-gaap", cover=None):
    tree = ET.fromstring(
        re.sub(
            rb"<(?:no)?script\b[^>]*>.*?</(?:no)?script>", b"", body, flags=re.S | re.I
        )
    )
    resources = (
        tree
        if cover is None
        else ET.fromstring(
            re.sub(
                rb"<(?:no)?script\b[^>]*>.*?</(?:no)?script>",
                b"",
                cover,
                flags=re.S | re.I,
            )
        )
    )
    units = {
        u.attrib["id"]
        for u in resources.iterfind(".//{*}unit")
        if len(u) == 1 and u.findtext("{*}measure") == "iso4217:" + unit
    }
    contexts = {}
    for ctx in resources.iterfind(".//{*}context"):
        if (
            ctx.find(".//{*}segment") is not None
            or ctx.find(".//{*}scenario") is not None
        ):
            continue
        if int(ctx.findtext(".//{*}identifier")) != int(k):
            continue
        date = ctx.find("{*}period")
        contexts[ctx.get("id")] = (
            date.findtext("{*}startDate", ""),
            date.findtext("{*}endDate") or date.findtext("{*}instant"),
        )
    values = defaultdict(list)
    for obs in tree.iterfind(".//{*}nonFraction"):
        if obs.get("unitRef") not in units or obs.get("contextRef") not in contexts:
            continue
        value = "".join(obs.itertext()).strip().replace(",", "")
        if value in ("—", "–", "-", "−", "‐", "―", "‒"):
            value = "0"
        if not re.fullmatch(r"\d+(?:\.\d+)?", value):
            continue
        measurement = contexts[obs.get("contextRef")] + (
            obs.get("name").removeprefix(prefix + ":"),
        )
        precision = (
            int(obs.get("decimals")) if obs.get("decimals") not in (None, "INF") else 99
        )
        amount = Decimal(obs.get("sign", "") + value) * Decimal(10) ** int(
            obs.get("scale", "0")
        )
        values[measurement].append((precision, amount))
    resolved = {}
    for key, items in values.items():
        top = max(items)[1]
        if all(
            abs(n - top) <= Decimal(10) ** (-precision) / 2 for precision, n in items
        ):
            resolved[key] = top
    return resolved


def document(r):
    k, acc = r["cik"], r["accession"]
    suffix = "q3" if r["end"].endswith("09-30") else "q2"
    locations = [
        f"f011-cycle10-finance/{acc}.gz",
        f"f011-cycle11-finance/{acc}.gz",
        f"f011-cycle11-forward/statements/{k}.gz",
        f"f011-cycle10-recruit/html/{k}-{suffix}.gz",
    ]
    path = next(CACHE / d for d in locations if (CACHE / d).exists())
    return raw(path, r["sha256"])


def read_each(r):
    k, acc = r["cik"], r["accession"]
    body = document(r)
    p = CACHE / "f011-cycle12-check" / f"{k}.gz"
    h = json.loads(gzip.decompress(p.read_bytes()))["filings"]["recent"]
    filings = [
        (
            h["filingDate"][j],
            h["acceptanceDateTime"][j],
            h["accessionNumber"][j],
            h["primaryDocument"][j],
        )
        for j, form in enumerate(h["form"])
        if form == "10-Q" and h["reportDate"][j] == r["end"]
    ]
    f, t, a, doc = min(filings)
    assert (f, t, a) == (r["filed"], r["accepted"], acc)
    assert r["end"] < f and iso(t) <= iso(r["retrieved_utc"]) < CUT
    assert (
        r["url"]
        == f"https://www.sec.gov/Archives/edgar/data/{int(k)}/{acc.replace('-', '')}/{doc}"
    )
    return acc, decode(body, k)


def rev(v, start, end):
    options = {v[start, end, key] for key in S if (start, end, key) in v}
    assert len(options) == 1 and min(options) > 0
    return options.pop()


def verify_bridges(e):
    cases = {(r["cik"], r["part"]): r for r in read("finance/cases.csv")}
    ids = set()
    diffs = set()
    pairs = read("../cycle-11/finance/bridges.csv")
    for row in pairs:
        start, end = row["start"], row["end"]
        fields = []
        for tag, name in [("original", "old"), ("current", "comparative")]:
            if not row[tag]:
                fields.extend(["", ""])
                assert not row[name + "_sales"] and not row[name + "_income"]
                continue
            facts = e[row[tag]]
            sales = rev(facts, start, end)
            earn = facts.get((start, end, NI))
            if tag == "original" and row["review"] == "face_parent":
                earn = facts[start, end, PL] - facts[start, end, NCI]
            if tag == "original" and row["review"] == "face_net":
                earn = facts[start, end, PL]
            assert sales == num(row[name + "_sales"]) and earn == num(
                row[name + "_income"]
            )
            fields.extend([sales, earn])
        if row["scope"] == "quarter" and fields[:2] != fields[2:]:
            ids.add(row["target"])
            pair = row["cik"], "Q" + str(int(end[5:7]) // 3)
            diffs.add(pair)
            case = cases[pair]
            assert (
                case["group"] == row["target"]
                and case["current_url"] == row["current_url"]
                and case["old_url"] == row["old_url"]
            )
            for a, b in enumerate(("sales", "income")):
                assert num(case["old_" + b]) == (fields[a] if fields[a] != "" else None)
                assert num(case["comparative_" + b]) == fields[a + 2]
                if fields[0] != "":
                    assert (
                        fields[a] + sum(map(int, case[b + "_bridge"].split()))
                        == fields[a + 2]
                    )
                else:
                    check = (
                        fields[a + 2]
                        if fields[a + 2] != None
                        else facts[start, end, PL]
                    )
                    assert case["extra_url"] and num(case["support_" + b]) == check
    assert (
        len(ids) == 18
        and len(diffs) == 32
        and set(cases) - diffs == {("0001282224", "Q3_2026")}
    )
    a, b = e["0001079973-26-001454"], e["0001079973-26-001071"]
    tax = a[Q + ("IncomeTaxExpenseBenefit",)]
    pretax = a[
        Q
        + (
            "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
        )
    ]
    assert pretax - tax == a[Q + (NI,)] == 230277
    assert (
        a["2026-01-01", "2026-09-30", NI] - b["2026-01-01", "2026-06-30", NI]
        == a[Q + (PL,)]
        == 230278
    )
    assert (
        a[Q + ("NetIncomeLossAvailableToCommonStockholdersBasic",)] + 1996 == 230277
        and Q + (NCI,) not in a
    )
    print(
        f"Bridges {len(pairs)}. Quarterly differences {len(diffs)} across {len(ids)} groups plus Dolphin attribution residual USD 1."
    )


def financial(e):
    profiles = read("finance/companies.csv")
    for x in profiles:
        f = e[x["accession"]]
        s, p, n = rev(f, *Q), rev(f, *QOLD), f[Q + (NI,)]
        assert [
            num(x[k]) for k in ("sales", "prior_sales", "parent", "consolidated")
        ] == [s, p, n, f.get(Q + (PL,))]
        close(x["growth"], (s / p - 1) * 100)
        close(x["margin"], n * 100 / s)
        if x["consolidated"]:
            close(x["group_margin"], num(x["consolidated"]) * 100 / s)
        if x["fcf"]:
            assert num(x["fcf"]) == num(x["ocf"]) - abs(num(x["capex"]))
        if x["current_ratio"]:
            assert num(x["current_liabilities"]) > 0
            close(
                x["current_ratio"],
                num(x["current_assets"]) / num(x["current_liabilities"]),
            )
        if x["cover9"]:
            assert num(x["interest9"]) > 0
            close(x["cover9"], num(x["operating9"]) / num(x["interest9"]))
        if x["debt"] and x["debt_current"] and x["debt_noncurrent"]:
            assert num(x["debt"]) == num(x["debt_current"]) + num(x["debt_noncurrent"])
    for t in read("finance/debt.csv"):
        if t["components"]:
            assert (
                num(t["current"]) + num(t["noncurrent"])
                == num(t["components"])
                != num(t["explicit"])
            )
        for field in ["explicit", "components"]:
            if t["adjust_" + field]:
                assert num(t[field]) + sum(
                    map(int, t["adjust_" + field].split())
                ) == num(t["alternate"])
        if not t["adjust_explicit"]:
            assert t["reason"] in ("open", "asset")
    print(
        f"{len(profiles)} interim profiles and all long-term debt exceptions checked."
    )


if __name__ == "__main__":
    src = read("finance/statements.csv")
    with ProcessPoolExecutor(4) as pool:
        ev = dict(pool.map(read_each, src, chunksize=3))
    inputs = read("finance/evidence.csv")
    for r in inputs:
        v = ev[r["accession"]]
        assert v[r["start"], r["end"], r["tag"]] == num(r["usd"]), r
    print(
        f"Original interim documents {len(ev)}, dated signed undimensioned USD facts {len(inputs)}."
    )
    verify_bridges(ev)
    financial(ev)
