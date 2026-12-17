"""Check issuer dependence, accounting diagnostics, prior eligibility and retained source figures."""

from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal as D
from hashlib import sha256
import gzip
import json
from statistics import mean
import sys

from review6 import (
    filtered,
    score,
    label,
    spread,
    C5,
    HERE,
    MAIN,
    PHASES,
    PRIMARY,
    SIGN,
    TEMP,
    data,
    evidence,
    indexed,
    inputs,
    records,
    same,
    table,
)
from archives import raw
from interim import csv_rows, by_key
from statistics_check import intervals, scores

ROOT = HERE / "finance"


def rows(name):
    return records(ROOT / (name + ".csv"))


def check(r, **fields):
    for k, v in fields.items():
        same(r[k], v, "0.00000051")


def linked(graded):
    # Merge intersecting peer sets, including transitive links through another period.
    components = []
    for r in graded:
        group = {r["cik"], *r["peers"].split()}
        new = []
        for c in components:
            if c & group:
                group.update(c)
            else:
                new.append(c)
        components = new + [group]
    mapping = {k: min(c) for c in components for k in c}
    return [dict(r, cik=mapping[r["cik"]]) for r in graded], mapping


def analysis(panel, book, graded, method, reference):
    grouped, index = linked(graded)
    contrasts = [dict(r, v6=r[reference]) for r in grouped]
    stats = scores(contrasts, method)
    bounds = intervals(contrasts, method)
    count = Counter(r["cik"] for r in grouped)
    low, high = (100 * bounds["cik_gain_" + k] for k in ("low", "high"))
    values = dict(graded=len(graded), groups=len(count), largest=max(count.values()))
    if method == "first_quarter":
        missing = sum(not r["actual"] and r[method] != r[reference] for r in book)
        net = stats["hits"] - stats["v6_hits"]
        check(
            panel,
            **values,
            linked_lower_pp=low,
            linked_upper_pp=high,
            corrected=stats["corrected"],
            spoiled=stats["spoiled"],
            ungraded_disagreements=missing,
            minimum_gain_pp=100 * (net - missing) / len(book),
            maximum_gain_pp=100 * (net + missing) / len(book),
        )
    else:
        omit = [
            100 * scores([r for r in contrasts if r["cik"] != k], method)["gain"]
            for k in count
        ]
        check(
            panel,
            **values,
            all_ciks=len(index),
            low_pp=low,
            high_pp=high,
            gain_pp=100 * stats["gain"],
            omit_low_pp=min(omit),
            omit_high_pp=max(omit),
        )
        assert panel["largest_group"] == min(
            k for k, n in count.items() if n == max(count.values())
        )
    return index


def linked_interim():
    transfer = [r for r in csv_rows("transfer") if r["remainder"]]
    tests = csv_rows("diagnostics")
    assert len(tests) == 24
    for r in tests:
        p, field, ref = (r[k] for k in ("phase", "target", "reference"))
        if field == "third_quarter":
            book = csv_rows(p + "-grades")
        else:
            book = [dict(c, actual=c[field]) for c in transfer if c["phase"] == p]
        analysis(r, book, [c for c in book if c["actual"]], "first_quarter", ref)
    print("24 connected issuer comparisons for Q3 and known annual outcomes")


def diagnosis():
    details = indexed(rows("calls"))
    for phase in PHASES:
        before = evidence(phase, "baseline")
        for tag in (phase, phase + "-extra"):
            book = table(tag, "predictions")
            known = table(tag, "comparisons")
            linked_rows = [r for r in rows("shared-groups") if r["phase"] == tag]
            assert len(linked_rows) == 2
            for r in linked_rows:
                index = analysis(
                    r, book, list(known.values()), PRIMARY, r["comparator"]
                )
            diagnostic = defaultdict(list)
            for k, c in book.items():
                d = details.pop(k)
                assert d["panel"] == tag and all(
                    c[x] == d[x]
                    for x in (*MAIN, "sic", "accession", "peers", "change_conflict")
                )
                group = [data(before[k[0], i]) for i in [k[1], *c["peers"].split()]]
                s = group[0]["rev"]
                ratio = max(max(s / t["rev"], t["rev"] / s) for t in group[1:])
                check(
                    d,
                    own_change=group[0]["change"],
                    max_peer_ratio=ratio,
                    extreme=int(ratio > 10),
                    score=c["score"],
                    baseline_growth_gap=c["sales_spread"],
                    baseline_margin_gap=c["margin_spread"],
                    change_gap=c["change_spread"],
                )
                assert d["actual"] == known.get(k, {}).get("actual", "")
                if k in known:
                    assert d["component"] == index[k[1]]
                    check(
                        d,
                        next_growth_gap=known[k]["growth_pp"],
                        next_margin_gap=known[k]["margin_pp"],
                    )
                diagnostic["all"].append(d)
                diagnostic["beyond_ten" if ratio > 10 else "within_ten"].append(d)
                if c["persistence"] != c[PRIMARY]:
                    sign = SIGN[c["persistence"]]
                    own = sign * group[0]["change"] < -1e-10
                    assert int(d["own_conflict"]) == own
                    diagnostic["conflict"].append(d)
                    diagnostic[c["persistence"]].append(d)
                    diagnostic["absolute_too" if own else "relative_only"].append(d)
                    if k in known:
                        assert int(d["lost_growth"]) == (
                            sign * float(known[k]["growth_pp"]) <= 1 + 1e-10
                        )
                        assert int(d["lost_margin"]) == (
                            sign * float(known[k]["margin_pp"]) <= 0.5 + 1e-10
                        )
            for r in rows("diagnosis"):
                if r["panel"] != tag:
                    continue
                group = diagnostic.pop(r["group"])
                valid = [g for g in group if g["actual"]]
                counts = {}
                for method in MAIN:
                    s = scores(valid, method)
                    counts[method], counts[method + "_reversals"] = (
                        s["hits"],
                        s["reversals"],
                    )
                changed = [g for g in valid if g[PRIMARY] != g["persistence"]]
                lost = Counter((x["lost_growth"], x["lost_margin"]) for x in changed)
                good = sum(g["actual"] == g[PRIMARY] for g in changed)
                check(
                    r,
                    calls=len(group),
                    graded=len(valid),
                    missing=len(group) - len(valid),
                    changes=len(changed),
                    **counts,
                    gained=good,
                    lost=lost["0", "0"],
                    both_wrong=len(changed) - good - lost["0", "0"],
                    growth_only=lost["1", "0"],
                    margin_only=lost["0", "1"],
                    lost_both=lost["1", "1"],
                )
            assert not diagnostic
    assert not details
    print("453 calls, all 32 annual diagnostics and eight shared group intervals")


def definitions(archive):
    amounts = {
        "IBM": [49884 + 5059, 13445 - 1048, 13445 - 1048 - 637],
        "HP": [1358 + 8263, 9748],
        "HPE": [3969 + 13504, 17660],
        "Cummins": [660 + 4784],
        "PayPal": [10574 - 78 + 574],
        "Baker Hughes": [None],
        "Tenet": [13267, 13267 - 94],
        "Novelis": [951 - 1689],
        "BorgWarner": [1382 - 671, 1382 - 30 - 671],
        "Knight-Swift": [(799063 - x) / 1000 for x in (438, 819150, 819150 - 253923)],
    }
    for item in rows("definitions"):
        value = amounts[item["name"]].pop(0)
        if value is None:
            assert not item["value_usd_m"] and not item["percent_of_sales"]
        else:
            check(
                item,
                value_usd_m=value,
                percent_of_sales=100 * value / float(item["sales_usd_m"]),
            )
    assert all(not v for v in amounts.values())
    if archive:
        from html import unescape
        import re

        docs = {}
        for r in rows("sources"):
            blob = gzip.decompress(
                (TEMP / "f011-cycle6-finance" / (r["file"] + ".gz")).read_bytes()
            )
            assert sha256(blob).hexdigest() == r["sha256_raw"]
            if r["url"].endswith(".htm"):
                docs[r["url"]] = blob
        for r in rows("filings"):
            assert r["accession"].replace("-", "") in r["url"]
            body = " ".join(
                unescape(re.sub(r"<[^>]+>", " ", docs[r["url"]].decode())).split()
            )
            scale = 1000 if r["name"] == "Knight-Swift" else 1
            for field in ("sales_usd_m", "prior_sales_usd_m"):
                number = f"{int(scale * D(r[field])):,}"
                assert number in body, (r["name"], number)
            if r["name"] == "Knight-Swift":
                assert all(
                    x in body
                    for x in ("799,063", "819,150", "253,923", "233,836", "438")
                )
            if r["name"] == "IBM":
                assert all(
                    x in body
                    for x in ("13,445", "1,048", "637", "54,943", "5,059", "49,884")
                )
        print(len(docs), "archived SEC statements and ten comparative sales pairs")


def classification(t):
    if t["gap"].startswith("debt"):
        total, cur, later = [
            D(t[k]) if t[k] else None
            for k in ("lease_total", "lease_current", "lease_later")
        ]
        matched = cur is not None and cur >= 0 and later is not None and later >= 0
        if total is not None and total >= 0:
            if matched:
                return (
                    "total_and_matching_pair"
                    if cur + later == total
                    else "total_conflicts_with_pair"
                )
            return "total_without_pair"
        if matched:
            return "pair_without_total"
        if (cur is not None and cur >= 0 and t["later"] and D(t["later"]) >= 0) or (
            later is not None and later >= 0 and t["current"] and D(t["current"]) >= 0
        ):
            return "mixed_pair"
        return "other_debt_gap"
    if not t["gap"]:
        return "complete"
    if t["other"] and t["ocf"]:
        return "other_outlay"
    if t["continuing"] and t["discontinued"] and (t["plant"] or t["assets"]):
        return "separate_operating_flows"
    return "other_cash_gap"


def prior(archive):
    selected = {r["accession"]: r for r in rows("tags")}
    machines = {r["accession"]: r["machinery"] for r in rows("machinery")}
    sources = {r["cik_or_quarter"]: r for r in records(C5 / "sources.csv")}
    for p in PHASES:
        cases = indexed(records(C5 / f"{p}-attempts.csv"))
        archive_rows = defaultdict(list)
        eligible = defaultdict(list)
        outlays = defaultdict(list)
        for row in inputs(C5 / f"{p}-baseline.jsonl.gz"):
            k = row["year"], row["cik"]
            t = cases[k]
            if (
                t["sales_check"]
                or t["reason"] == "no_comparable_baseline"
                or t["gaps"]
                not in ("debt_to_revenue_percent", "free_cash_flow_margin_percent", "")
            ):
                continue
            candidate = dict(
                gap=t["gaps"],
                cik=k[1],
                issued=t["reason"] == "forecast",
                end=date.fromisoformat(row["end"]),
            )
            if t["gaps"]:
                candidate.update(selected.pop(row["accession"]))
                if t["gaps"].startswith("free"):
                    candidate["machinery"] = machines.pop(row["accession"])
                    if candidate["ocf"] and (
                        candidate["other"] or candidate["machinery"]
                    ):
                        cat = (
                            "both"
                            if candidate["other"] and candidate["machinery"]
                            else (
                                "other_only" if candidate["other"] else "machine_only"
                            )
                        )
                        outlays[cat].append(k[1])
                archive_rows[k[1]].append((row, candidate))
            candidate["class"] = classification(candidate)
            eligible[k[0], t["sic"]].append(candidate)
        for item in rows("tag-counts"):
            if item["phase"] != p:
                continue
            name = item["source"]
            ids, additions = [], []
            for group in eligible.values():
                valid = [r for r in group if r["class"] in (name, "complete")]
                ids.extend(r["cik"] for r in valid if r["class"] == name)
                additions.extend(
                    bool(r["gap"])
                    for r in valid
                    if not r["issued"]
                    and sum(abs((r["end"] - s["end"]).days) <= 120 for s in valid) >= 3
                )
            check(
                item,
                members=len(ids),
                issuers=len(set(ids)),
                new_possible=len(additions),
                target_missing=sum(additions),
                peers_only=additions.count(False),
            )
        for item in rows("additional-outlays"):
            if item["phase"] == p:
                ids = outlays.pop(item["available"], [])
                check(item, with_ocf=len(ids), issuers=len(set(ids)))
        assert not outlays
        if archive:
            for cik, items in archive_rows.items():
                company = json.loads(raw(sources[cik]))
                assert str(company["cik"]).zfill(10) == cik
                for row, t in items:
                    start = {
                        a
                        for tag, a, b, _ in row["facts"]
                        if tag in cases[row["year"], cik]["supported_tags"].split()
                        and b == row["end"]
                        and a
                        and 334 <= (t["end"] - date.fromisoformat(a)).days <= 394
                    }
                    (first,) = start
                    for name, tag in TAGS.items():
                        if name not in t:
                            continue
                        entries = (
                            company["facts"]["us-gaap"]
                            .get(tag, {})
                            .get("units", {})
                            .get("USD", [])
                        )
                        wanted = first if name in FLOW else None
                        vals = {
                            r["val"]
                            for r in entries
                            if r["form"] == "10-K"
                            and r["accn"] == row["accession"]
                            and r["filed"] == row["filed"]
                            and r["end"] == row["end"]
                            and r.get("start") == wanted
                        }
                        assert (float(t[name]) if t[name] else None) == (
                            vals.pop() if len(vals) == 1 else None
                        )
        print(p, "prior archive issuer groups", len(archive_rows))
    assert not selected and not machines


TAGS = dict(
    lease_total="LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities",
    lease_current="LongTermDebtAndCapitalLeaseObligationsCurrent",
    lease_later="LongTermDebtAndCapitalLeaseObligations",
    current="LongTermDebtCurrent",
    later="LongTermDebtNoncurrent",
    total="LongTermDebt",
)
FLOW = dict(
    ocf="NetCashProvidedByUsedInOperatingActivities",
    plant="PaymentsToAcquirePropertyPlantAndEquipment",
    assets="PaymentsToAcquireProductiveAssets",
    other="PaymentsToAcquireOtherProductiveAssets",
    machinery="PaymentsToAcquireMachineryAndEquipment",
    continuing="NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
    discontinued="CashProvidedByUsedInOperatingActivitiesDiscontinuedOperations",
)
TAGS.update(FLOW)


def examples():
    profiles = {}
    baseline, outcomes = [evidence("final", stage) for stage in ("baseline", "actual")]
    for row in rows("examples"):
        k = int(row["slot"]), row["cik"]
        original = baseline[k]
        m = profiles[k] = data(original)
        actual = outcomes[k]
        after = data(actual)
        check(
            row,
            sales=m["rev"],
            prior_sales=m["prior"],
            change_pp=m["change"],
            next_sales=after["rev"],
            income=round(m["margin"] * m["rev"] / 100),
            next_income=round(after["margin"] * after["rev"] / 100),
            debt=round(m["leverage"] * m["rev"] / 100),
        )
        assert (
            actual["filed"] == row["next_filed"]
            and original["filed"] == row["base_filed"]
        )
        assert (
            actual["accession"].replace("-", "") in row["next_url"]
            and original["accession"].replace("-", "") in row["url"]
        )
        for entry, period, amount in (
            (original, m["older"], "prior_income"),
            (actual, original["end"], "comparison_income"),
        ):
            assert int(row[amount]) in {
                v
                for t, a, b, v in entry["facts"]
                if t == "NetIncomeLoss" and b == period
            }
        assert int(row["ocf"]) - abs(int(row["outlay"])) == m["fcf"]
    changes = {
        "future_revision_forbidden": ("0000788920", "income", 1371000),
        "tax_reserve": ("0000943819", "income", 248773000),
        "include_property": ("0000788920", "cash", -6499000),
        "notes_carrying": ("0000788920", "leverage", -64000),
        "debt_carrying": ("0001078271", "leverage", -2409000),
    }
    calls = table("final", "comparisons")
    for test in rows("sensitivities"):
        yr, k = int(test["slot"]), test["cik"]
        call = calls[yr, k]
        members = {
            issuer: profiles[yr, issuer].copy()
            for issuer in [k, *call["peers"].split()]
        }
        if test["scenario"] != "as_filed":
            issuer, field, increment = changes[test["scenario"]]
            m = members[issuer]
            delta = 100 * increment / m["rev"]
            if field == "income":
                m["change"] += delta
                m["margin"] += delta
                prior = next(
                    int(r["prior_income"])
                    for r in rows("examples")
                    if r["cik"] == issuer
                )
                m["earnings"] += 100 * increment / prior
            else:
                m[field] += delta
        group = list(members.values())
        gap = spread(group, "change")
        assert score(group) == (float(test["score"]), test["v6"])
        assert test["persistence"] == label(group) and test["candidate"] == filtered(
            label(group), gap
        )
        assert test["actual"] == call["actual"]
        check(
            test,
            change_gap=gap,
            fcf_margin=members[k]["cash"],
            debt_to_sales=members[k]["leverage"],
        )
    quarter = by_key("inputs") | by_key("final-actual")
    for row in rows("interim-example"):
        y, q, k = int(row["year"]), int(row["quarter"]), row["cik"]
        obs = quarter[y, q, k]
        assert obs["accession"] == row["accession"] and obs["filed"] == row["filed"]
        sales, prior, net = [int(row[x + "_usd"]) for x in ("sales", "prior", "income")]
        check(row, yoy_pct=100 * (sales - prior) / prior, margin_pct=100 * net / sales)
        for year, amount in ((y, sales), (y - 1, prior), (y, net)):
            assert amount in {
                v
                for t, a, b, v in obs["facts"]
                if a == f"{year}-" + ("01-01" if q == 1 else "07-01")
            }
    print("23 as-filed and altered forecasts, nine interim statements")


if __name__ == "__main__":
    archived = "--sources" in sys.argv
    linked_interim()
    diagnosis()
    examples()
    definitions(archived)
    prior(archived)
