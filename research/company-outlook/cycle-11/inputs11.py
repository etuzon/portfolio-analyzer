"""Collect dated US inputs, never later comparatives. Baseline facts anchored on immutable accession IDs."""

import collections
import concurrent.futures
import csv
import datetime
import gzip
import hashlib
import json
from pathlib import Path

from blind.method import REVENUE, unique
from documents11 import R, read


def dump(path, rows):
    rows = list(rows)
    import io

    f = io.StringIO()
    w = csv.DictWriter(f, list(rows[0]))
    w.writeheader()
    w.writerows(rows)
    p = Path(path)
    if p.exists():
        assert p.read_bytes() == f.getvalue().encode(), path
    else:
        p.write_bytes(f.getvalue().encode())


def ids(r):
    return [r["cik"], *r["peers"].split()]


def ledger():
    return sum(
        (
            read("../cycle-10/" + n + ".csv")
            for n in ["known-predictions", "forward", "forwardMix", "forwardExt"]
        ),
        [],
    )


def wanted():
    by = {}
    for r in ledger():
        for k, a, q in zip(
            ids(r),
            r["annual_accessions"].split(),
            r["interim_accessions"].split(),
            strict=True,
        ):
            key = (int(r["year"]), k)
            v = (a, q, r["sic"])
            assert by.setdefault(key, v) == v
    for r in read("../cycle-10/recruit/extension/attempts.csv"):
        if r["reason"] == "unpaired":
            assert (2026, r["cik"]) not in by
            by[2026, r["cik"]] = (r["annual"], r["q3"], r["sic"])
    return by


def units(key, tag, spans):
    xx = {v for t, s, e, v in spans if (s, e) == key and t == tag}
    return unique(list(xx))


def compute(job):
    k, entries, src = job
    path = R / src["archive"] / (k + ".gz")
    b = gzip.decompress(path.read_bytes())
    assert hashlib.sha256(b).hexdigest() == src["sha256_raw_json_or_sub_txt"]
    body = json.loads(b)
    assert int(body["cik"]) == int(k)
    aa = {a: (y - 1, "10-K") for y, a, q, s, n in entries}
    aa.update({q: (y, "10-Q") for y, a, q, s, n in entries})
    facts = collections.defaultdict(list)
    dates = collections.defaultdict(set)
    for t in (
        *REVENUE,
        "RevenueFromContractWithCustomerIncludingAssessedTax",
        "NetIncomeLoss",
        "ProfitLoss",
        "NetIncomeLossAvailableToCommonStockholdersBasic",
        "NetIncomeLossAttributableToNoncontrollingInterest",
        "NetCashProvidedByUsedInOperatingActivities",
        "IncomeLossFromContinuingOperationsIncludingPortionAttributableToNoncontrollingInterest",
        "IncomeLossFromDiscontinuedOperationsNetOfTax",
        "PaymentsToAcquirePropertyPlantAndEquipment",
        "PaymentsToAcquireProductiveAssets",
        "LongTermDebt",
        "LongTermDebtCurrent",
        "LongTermDebtNoncurrent",
        "AssetsCurrent",
        "LiabilitiesCurrent",
        "Assets",
        "PropertyPlantAndEquipmentNet",
        "RetainedEarningsAccumulatedDeficit",
        "Liabilities",
        "InterestExpenseNonoperating",
        "OperatingIncomeLoss",
        "PaymentsToAcquireBusinessesNetOfCashAcquired",
        "ProceedsFromDivestitureOfBusinesses",
    ):
        units0 = body["facts"].get("us-gaap", {}).get(t, {}).get("units", {})
        for v in units0.get("USD") or units0.get("usd") or []:
            ac = v["accn"]
            if ac not in aa:
                continue
            y, form = aa[ac]
            if (
                v["form"] != form
                or v["filed"] > f"{y + 1}-06-30"
                and form == "10-K"
                or v["filed"] > f"{y}-12-{13 if y == 2026 else 12}"
                and form == "10-Q"
            ):
                continue
            dates[ac].add(v["filed"])
            facts[ac].append((t, v.get("start"), v["end"], v["val"]))
    out = []
    for y, a, q, sic, name in entries:
        day = datetime.date.fromisoformat
        starts = {}
        for b in (y - 1, y - 2, y - 3):
            vals = [
                s
                for t, s, e, v in facts[a]
                if e == f"{b}-12-31"
                and t in REVENUE
                and s
                and 335 <= (day(e) - day(s)).days + 1 <= 395
            ]
            starts[b] = min(vals, default=None)

        def flow(t, b, ac=a, quarter=False):
            if ac == a:
                return (
                    units((starts[b], f"{b}-12-31"), t, facts[a]) if starts[b] else None
                )
            return units(
                (
                    f"{b}-07-01" if quarter else f"{b}-01-01",
                    f"{b}-09-30" if ac == q else f"{b}-12-31",
                ),
                t,
                facts[ac],
            )

        def bal(t, b=y - 1):
            return units((None, f"{b}-12-31"), t, facts[a])

        def rev(b, ac=a, quarter=False):
            return unique(
                [x for tag in REVENUE if (x := flow(tag, b, ac, quarter)) != None]
            )

        def owner(b):
            return next(
                (
                    x
                    for t in (
                        "NetIncomeLoss",
                        "ProfitLoss",
                        "NetIncomeLossAvailableToCommonStockholdersBasic",
                    )
                    if (x := flow(t, b)) != None
                ),
                None,
            )

        def year(b, t):
            return flow(t, b)

        sales, prior, pre = [rev(b) for b in (y - 1, y - 2, y - 3)]
        ni, old = owner(y - 1), owner(y - 2)
        debt, cur, non = [
            bal(t)
            for t in ["LongTermDebt", "LongTermDebtCurrent", "LongTermDebtNoncurrent"]
        ]
        component = cur + non if None not in [cur, non] else None
        cap = next(
            (
                x
                for t in [
                    "PaymentsToAcquirePropertyPlantAndEquipment",
                    "PaymentsToAcquireProductiveAssets",
                ]
                if (x := flow(t, y - 1)) != None
            ),
            None,
        )
        q3, qold = [rev(b, q, True) for b in (y, y - 1)]
        g = flow("ProfitLoss", y - 1)
        h = flow("ProfitLoss", y - 2)
        priorAssets = bal("Assets", y - 2)
        assert len(dates[a]) == len(dates[q]) == 1
        row = dict(
            year=y,
            cik=k,
            sic=sic,
            name=name,
            a=a,
            q=q,
            afiled=min(dates[a]),
            qfiled=min(dates[q]),
            start=starts[y - 1],
            priorStart=starts[y - 2],
            sales=sales,
            prior=prior,
            previous=pre,
            ni=ni,
            old=old,
            group=g,
            oldgroup=h,
            cfo=flow("NetCashProvidedByUsedInOperatingActivities", y - 1),
            capex=cap,
            debt=debt if debt != None else component,
            pair=component,
            assets=bal("AssetsCurrent"),
            liabs=bal("LiabilitiesCurrent"),
            priorAssets=priorAssets,
            ppe=bal("PropertyPlantAndEquipmentNet", y - 2),
            liabilities=bal("Liabilities", y - 2),
            retained=bal("RetainedEarningsAccumulatedDeficit", y - 2),
            qs=q3,
            qp=qold,
            qn=flow("NetIncomeLoss", y, q, True),
            qg=flow("ProfitLoss", y, q, True),
            cont=flow(
                "IncomeLossFromContinuingOperationsIncludingPortionAttributableToNoncontrollingInterest",
                y,
                q,
                True,
            ),
            cash9=flow("NetCashProvidedByUsedInOperatingActivities", y, q),
            earn9=flow("NetIncomeLoss", y, q),
            interest=flow("InterestExpenseNonoperating", y, q),
            op9=flow("OperatingIncomeLoss", y, q),
            nci=flow("NetIncomeLossAttributableToNoncontrollingInterest", y, q, True),
            source=src["archive"],
            digest=src["sha256_raw_json_or_sub_txt"],
        )
        assert all(row[t] != None for t in ["sales", "prior", "qs", "qp", "qn"]), (
            y,
            k,
            sic,
            row,
        )
        out.append(row)
    return out


def prepare():
    prior = {r["cik_or_quarter"]: r for r in read("../cycle-10/archives.csv")}
    recent = {
        r["cik_or_quarter"]: r
        for f in ["", "international/", "extension/"]
        for r in read("../cycle-10/recruit/" + f + "sources.csv")
    }
    names = {
        (int(r["year"]), r["cik"]): r["name"] for r in read("../cycle-7/attempts.csv")
    }
    for fn in ["", "international/", "extension/"]:
        for r in read("../cycle-10/recruit/" + fn + "attempts.csv"):
            names[2026, r["cik"]] = r["name"]
    jobs = collections.defaultdict(list)
    for (y, k), (a, q, sic) in wanted().items():
        jobs[k, y == 2026].append((y, a, q, sic, names[y, k]))
    work = [(k, v, (recent if z else prior)[k]) for (k, z), v in sorted(jobs.items())]
    with concurrent.futures.ProcessPoolExecutor(5) as pool:
        out = [a for batch in pool.map(compute, work, chunksize=5) for a in batch]
    print(len(out))
    dump("inputs.csv", sorted(out, key=lambda r: (r["year"], r["cik"])))


if __name__ == "__main__":
    prepare()
