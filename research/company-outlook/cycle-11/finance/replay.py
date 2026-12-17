"""Independent US financial and peer replay. No application or study model imported."""

import gzip
import json
import sys
from collections import defaultdict
from datetime import date
from decimal import Decimal as D
from hashlib import sha256
from statistics import median

from annual import S, W, points, score
from audit import sign
from extracts import HERE, SALES, P, rows, save
from obtain import R

STUDY = HERE.parent
TOPIC = ["peer", "business", "customer", "geography", "recurring"]


def audit_raw(data):
    windows = []
    by_file = defaultdict(list)
    for item in data.values():
        by_file[item["source"], item["cik"], item["digest"]].append(item)
    tags = set(SALES) | {
        "NetIncomeLoss",
        "NetIncomeLossAvailableToCommonStockholdersBasic",
        "ProfitLoss",
        "Assets",
        "AssetsCurrent",
        "LiabilitiesCurrent",
        "LongTermDebt",
        "LongTermDebtCurrent",
        "LongTermDebtNoncurrent",
        "NetCashProvidedByUsedInOperatingActivities",
        "PaymentsToAcquirePropertyPlantAndEquipment",
        "PaymentsToAcquireProductiveAssets",
        "PropertyPlantAndEquipmentNet",
        "NetIncomeLossAttributableToNoncontrollingInterest",
        "IncomeLossFromContinuingOperationsIncludingPortionAttributableToNoncontrollingInterest",
        "InterestExpenseNonoperating",
        "OperatingIncomeLoss",
        "Liabilities",
        "RetainedEarningsAccumulatedDeficit",
    }

    def one(seq):
        seq = set(seq)
        return seq.pop() if len(seq) == 1 else None

    for (source, k, digest), books in by_file.items():
        raw = gzip.decompress((R / source / f"{k}.gz").read_bytes())
        assert sha256(raw).hexdigest() == digest
        body = json.loads(raw)
        assert int(body["cik"]) == int(k)
        obs = defaultdict(list)
        for tag in tags:
            node = body["facts"]["us-gaap"].get(tag, {}).get("units", {})
            for rec in node.get("USD") or node.get("usd") or []:
                obs[(rec["accn"], rec.get("start"), rec["end"], tag)].append(rec)
        for r in books:
            y = int(r["year"])

            def pull(tag, start, end, quarter=False, r=r, obs=obs):
                ac = r["q" if quarter else "a"]
                selected = obs[ac, start, end, tag]
                assert all(
                    z["form"] == ("10-Q" if quarter else "10-K")
                    and z["filed"] == r["qfiled" if quarter else "afiled"]
                    for z in selected
                )
                return one(D(str(z["val"])) for z in selected)

            def balance(tag, y=y):
                return pull(tag, None, f"{y - 1}-12-31")

            def flow(tag, prior=False, r=r, y=y):
                return pull(
                    tag,
                    r["priorStart" if prior else "start"],
                    f"{y - 1 - int(prior)}-12-31",
                )

            def q3(tag, prior=False, y=y):
                return pull(
                    tag, f"{y - int(prior)}-07-01", f"{y - int(prior)}-09-30", True
                )

            def year_to_date(tag, y=y):
                return pull(tag, f"{y}-01-01", f"{y}-09-30", True)

            starts = []
            for year in (y - 1, y - 2, y - 3):
                when = f"{year}-12-31"
                candidates = [
                    start
                    for acc, start, end, tag in obs
                    if acc == r["a"]
                    and start
                    and end == when
                    and tag in SALES[:-1]
                    and 335
                    <= (date.fromisoformat(end) - date.fromisoformat(start)).days + 1
                    <= 395
                    and obs[acc, start, end, tag]
                ]
                starts.append(min(candidates, default=None))
            assert starts[:2] == [r["start"], r["priorStart"]]
            if any(begin and not begin.endswith("-01-01") for begin in starts):
                windows.append(
                    {
                        "year": y,
                        "cik": k,
                        "name": r["name"],
                        "accession": r["a"],
                        "start": starts[0],
                        "prior_start": starts[1],
                        "previous_start": starts[2],
                    }
                )
            lag = (
                [pull(tag, starts[2], f"{y - 3}-12-31") for tag in SALES[:-1]]
                if starts[2]
                else []
            )

            def first(*results):
                return next((v for v in results if v is not None), None)

            c, n = balance("LongTermDebtCurrent"), balance("LongTermDebtNoncurrent")
            joint = c + n if None not in (c, n) else None
            checked = {
                "pair": joint,
                "debt": first(balance("LongTermDebt"), joint),
                "cfo": flow("NetCashProvidedByUsedInOperatingActivities"),
                "capex": first(
                    flow("PaymentsToAcquirePropertyPlantAndEquipment"),
                    flow("PaymentsToAcquireProductiveAssets"),
                ),
                "assets": balance("AssetsCurrent"),
                "liabs": balance("LiabilitiesCurrent"),
                "qg": q3("ProfitLoss"),
                "qn": q3("NetIncomeLoss"),
                "previous": one(v for v in lag if v is not None),
                "cont": q3(
                    "IncomeLossFromContinuingOperationsIncludingPortionAttributableToNoncontrollingInterest"
                ),
                "nci": q3("NetIncomeLossAttributableToNoncontrollingInterest"),
                "cash9": year_to_date("NetCashProvidedByUsedInOperatingActivities"),
                "earn9": year_to_date("NetIncomeLoss"),
                "interest": year_to_date("InterestExpenseNonoperating"),
                "op9": year_to_date("OperatingIncomeLoss"),
                "ppe": pull("PropertyPlantAndEquipmentNet", None, f"{y - 2}-12-31"),
                "priorAssets": pull("Assets", None, f"{y - 2}-12-31"),
                "liabilities": pull("Liabilities", None, f"{y - 2}-12-31"),
                "retained": pull(
                    "RetainedEarningsAccumulatedDeficit", None, f"{y - 2}-12-31"
                ),
            }
            for prior in (False, True):
                checked["old" if prior else "ni"] = first(
                    *[
                        flow(tag, prior)
                        for tag in (
                            "NetIncomeLoss",
                            "ProfitLoss",
                            "NetIncomeLossAvailableToCommonStockholdersBasic",
                        )
                    ]
                )
                checked["oldgroup" if prior else "group"] = flow("ProfitLoss", prior)
                for fn, key in [
                    (q3, "qp" if prior else "qs"),
                    (flow, "prior" if prior else "sales"),
                ]:
                    values = [fn(tag, prior) for tag in SALES]
                    checked[key] = one(v for v in values[:-1] if v is not None)
                    assert values[-1] in (None, checked[key]), (
                        k,
                        y,
                        key,
                        "tax",
                        values,
                    )
            assert set(checked) == set(list(r)[10:-2])
            for field, v in checked.items():
                assert r[field] == v, (r["cik"], y, field, v, r[field])

    save("noncalendar.csv", windows)


def metrics(x, basis):
    e, b = x["ni"], x["old"]
    if basis in ["normalized", "strict"]:
        if None not in (x["group"], x["oldgroup"]):
            e, b = x["group"], x["oldgroup"]
        elif basis == "strict":
            return
    if b is None or b <= 0:
        return
    s, p = x["sales"], x["prior"]
    d = x["pair"] if basis == "debtBasis" and x["pair"] is not None else x["debt"]
    if d < 0:
        return
    return [
        100 * (s - p) / p,
        100 * (e - b) / b,
        100 * e / s,
        100 * (x["cfo"] - abs(x["capex"])) / s,
        -100 * d / s,
        x["assets"] / x["liabs"],
        100 * (e / s - b / p),
    ]


def calc(group, annual=False, basis="signed"):
    if len(group) < 3:
        return "", None
    if annual:
        factors = [metrics(r, basis) for r in group]
        if not all(factors):
            return "", None
        pts = sum(
            points(col[0] - median(col[1:]), w, s)
            for w, s, col in zip(W, S, zip(*factors), strict=True)
        )
        result = round(pts * 100 / 45, 1)
        return score(result), result
    if basis == "strict" and any(x["qg"] is None for x in group):
        return "", None

    def numerator(x):
        field = {
            "signed": "qn",
            "normalized": "qg",
            "strict": "qg",
            "continuing": "cont",
        }[basis]
        return x[field] if x[field] is not None else x["qn"]

    g, m = zip(
        *[
            (100 * (r["qs"] - r["qp"]) / r["qp"], 100 * numerator(r) / r["qs"])
            for r in group
        ]
    )
    return sign(g[0] - median(g[1:]), m[0] - median(m[1:])), None


def ledger(raw=False):
    load = lambda n: rows(STUDY / (n + ".csv"))
    info = {(r["year"], r["cik"]): r for r in load("inputs")}
    pool = defaultdict(list)
    for (y, k), r in info.items():
        pool[y, r["sic"]].append(k)
        for key in list(r)[10:-2]:
            r[key] = D(r[key]) if r[key] else None
        yr = int(y)
        assert f"{yr}-01-01" <= r["afiled"] <= f"{yr}-06-30"
        assert f"{yr}-10-01" <= r["qfiled"] <= f"{yr}-12-{13 if yr == 2026 else 12}"
        for lag, field in [(1, "start"), (2, "priorStart")]:
            assert (
                335
                <= (date(yr - lag, 12, 31) - date.fromisoformat(r[field])).days + 1
                <= 395
            )
    if raw:
        audit_raw(info)
    expected = {}
    for mode, cycle, actual in [("q1", 8, "actual"), ("annual", 7, "annual")]:
        for phase in ("early", "final"):
            for r in rows(P.parent / f"cycle-{cycle}" / f"{phase}-grades.csv"):
                expected[mode, r["year"], r["cik"]] = r[actual], r["peers"]
    scores = {(r["year"], r["cik"]): r for r in load("scores")}
    sim = {(r["year"], *sorted([r["a"], r["b"]])): r for r in load("similarity")}
    selected = {(r["year"], r["cik"]): r for r in load("selection")}
    forecasts = {
        (r["year"], r["cik"]): r
        for n in ["known-predictions", "forward", "forwardMix", "forwardExt"]
        for r in rows(P / (n + ".csv"))
    }
    result = []
    for r in load("replay") + [r for r in load("calls") if r["mode"] == "open"]:
        y, k, a = r["year"], r["cik"], r["mode"] == "annual"
        baseline = forecasts[y, k]
        ids = [k, *r["peers"].split()]
        group = [info[y, z] for z in ids]
        assert all(p["sic"] == r["sic"] for p in group)
        assert [p["q"] for p in group] == baseline["interim_accessions"].split()
        assert [p["a"] for p in group] == baseline["annual_accessions"].split()
        assert r["peers"] == baseline["peers"]
        if r["mode"] != "open":
            assert expected.pop((r["mode"], y, k)) == (r["actual"], r["peers"])
        if baseline["v6"]:
            for key, field in [("signed", "original"), ("normalized", "normalized")]:
                _c, n = calc(group, True, key)
                target = scores[y, k][field]
                assert (D(target) if target else None) == n, (k, y, field, target, n)
            assert calc(group, True)[0] == baseline["v6"] == r["v6"]
        assert calc(group)[0] == baseline["third"] == r["third"]
        for method in ["normalized", "strict", "debtBasis" if a else "continuing"]:
            assert calc(group, a, method)[0] == r[method], (k, y, method)
        for method in TOPIC:
            distances = []
            for p in pool[y, r["sic"]]:
                val = sim.get((y, *sorted([k, p])), {}).get(method)
                if val:
                    w, z = group[0]["sales"], info[y, p]["sales"]
                    distances.append((-D(val), max(w, z) / min(w, z), p))
            picks = (
                [z for _, _, z in sorted(distances)[: len(group) - 1]]
                if len(distances) >= len(group) - 1
                else []
            )
            assert picks == selected[y, k][method].split(), (
                y,
                k,
                method,
                picks,
                selected[y, k][method],
            )
            alternative = [group[0], *[info[y, z] for z in picks]]
            assert calc(alternative, a)[0] == r[method], (k, y, method)
            if method == "peer":
                assert r["proposed"].split() == picks
                assert calc(alternative, a, "normalized")[0] == r["combined"]
        ref = r["v6" if a else "third"]
        assert int(r["tier"]) == (ref == r["persistence"]) + (ref == r["nine"])
        floor = (
            min(x[f] for x in group for f in ("sales", "prior", "qs", "qp")) >= 1000000
        )
        attr = all(
            x[field] is not None
            for field in (("group", "oldgroup") if a else ("qg",))
            for x in group
        )
        cfo = all(
            x[field] is not None
            for field in (("cfo", "ni") if a else ("cash9", "earn9"))
            for x in group
        )
        bridge = not set(baseline["risks"].split()) & {"missing_half", "sales_bridge"}
        assert int(r["quality"]) == floor + attr + cfo + bridge
        result.append(r)
    assert not expected
    return result


def summarize(b):
    for mode in ("annual", "q1", "open"):
        panel = [r for r in b if r["mode"] == mode and int(r["year"]) >= 2020]
        key = "v6" if mode == "annual" else "third"
        for method in [
            key,
            "normalized",
            "strict",
            "peer",
            "combined",
            "continuing" if mode != "annual" else "debtBasis",
            "agree",
            "allChecks",
        ]:
            active = [r for r in panel if r[method]]
            graded = [r for r in active if r.get("actual")]
            good = sum(r[method] == r["actual"] for r in graded)
            base = sum(r[key] == r["actual"] for r in graded)
            flips = sum(
                (r[method] == r["actual"]) != (r[key] == r["actual"]) for r in graded
            )
            yield {
                "mode": mode,
                "method": method,
                "attempts": len(panel),
                "issued": len(active),
                "changed": sum(r[method] != r[key] for r in active),
                "graded": len(graded) if mode != "open" else None,
                "hits": good if mode != "open" else None,
                "paired_base": base if mode != "open" else None,
                "discordance": flips if mode != "open" else None,
            }


if __name__ == "__main__":
    b = ledger("--sources" in sys.argv)
    save("us-checks.csv", summarize(b))
