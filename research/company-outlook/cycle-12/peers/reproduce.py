"""Offline P1 peer review. Use --originals to re-extract the 45 local SEC filings."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
from math import log, isclose
from statistics import median
import csv
import json
import sys

from source import BASE, HERE, PANELS, csvfile, roster, original, extract, visible

USD = "RevenueFromContractWithCustomerExcludingAssessedTax"
PPE = "PropertyPlantAndEquipmentNet"
PPE_FIN = "PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetAfterAccumulatedDepreciationAndAmortization"
NOW = ["2026-07-01", "2026-09-30"]
THEN = ["2025-07-01", "2025-09-30"]
END = ["2026-09-30"]
FINANCE = set("""
LongTermDebt LongTermDebtCurrent LongTermDebtNoncurrent DebtAndCapitalLeaseObligations
LongTermDebtAndCapitalLeaseObligationsCurrent LongTermDebtAndCapitalLeaseObligations
ShortTermBorrowings NotesPayable NotesPayableCurrent LongTermNotesPayable
LongTermLineOfCredit LineOfCredit ConvertibleDebtCurrent ConvertibleDebtNoncurrent
DebtInstrumentCarryingAmount ConvertibleNotesPayable RealEstateInvestmentPropertyNet
OperatingLeaseRightOfUseAsset MinorityInterest StockholdersEquity InventoryRealEstate
CashAndCashEquivalentsAtCarryingValue
""".split())
INCOME = {"CostOfRevenue", "CostOfGoodsAndServicesSold", "OperatingIncomeLoss",
          "ProfitLoss", "InterestExpenseNonoperating", "NetIncomeLossAttributableToNoncontrollingInterest"}
METHODS = ("original", "sales", "automated", "complete", "expert", "strict", "hybrid")


def bilingual(en, he):
    return {"en": en, "he": he}


def table(name):
    with (HERE / name).open() as stream:
        return list(csv.DictReader(stream, delimiter="|"))


def check_order():
    for part in ("rubric", "design", "judgments"):
        for line in (HERE / (part + ".sha256")).read_text().splitlines():
            digest, path = line.split()
            assert sha256((HERE / path).read_bytes()).hexdigest() == digest


def unique(rows):
    assert rows and len({v["usd"] for v in rows}) == 1, rows
    return rows[0]


def select(raw, r, p):
    """Retain the actual tags, dimensions and contexts used. Do not add overlapping tags."""
    q = list(extract(raw))
    terms = p["anchors"].split(";")
    text = visible(raw).casefold()
    assert all(x.casefold() in text for x in terms)

    def main(tags, dates=END):
        return [v for v in q if v["tag"] in tags and v["dates"] == dates and not v["dims"]]

    sales = r["tags"].split()
    assert set(sales) <= {USD, "Revenues", "SalesRevenueNet"}
    n = main(["NetIncomeLoss"], NOW)
    if r["source_panel"] == "11":
        # Preserve the original value where the same amount occurs with lower precision in prose.
        n = [v for v in n if v["usd"] == int(r["net_income"])]
    f = dict(sales=unique(main(sales, NOW)), prior_sales=unique(main(sales, THEN)),
             net_income=unique(n), assets=unique(main(["Assets"])))
    for key, rows in (
        ("liabilities", main(["Liabilities"])),
        ("ppe", main([PPE]) or main([PPE_FIN])),
    ):
        if rows:
            f[key] = unique(rows)
    if p["dimension"] != "-":
        # Match the smallest number of axes. Pulte discloses both the segment and its lines.
        mix = [v for v in q if v["dates"] == NOW and v["tag"] in {USD, "Revenues"}
               and any(d.removesuffix("Member") == p["dimension"] for d in v["dims"])
               and (p["code"] != "Pulte" or "OperatingSegmentsMember" in v["dims"])]
        f["mix"] = unique([v for v in mix if len(v["dims"]) == min(len(w["dims"]) for w in mix)])
    for v in main(FINANCE) + main(INCOME, NOW):
        if not any(w["tag"] == v["tag"] and w["usd"] == v["usd"] for w in f.values()):
            # Preserve distinct values at different reporting precisions.
            f[v["tag"] + (".other" if v["tag"] in f else "")] = v
    return f


def packet():
    sources = {}
    by_code = {r["code"]: r for r in table("profiles.psv")}
    for code, r in roster():
        body, meta = original(r)
        sources[code] = dict(**meta, values=select(body, r, by_code[code]))
    return sources


def validate_inputs(records):
    entries = {}
    for code, r in roster():
        rec = records[code]
        p = r["source_panel"]
        assert rec["filed"] == r["q3_filed"] <= "2026-12-12"
        assert rec["url"] == r["q3_url"] and r["q3"] == rec["accession"]
        assert r["annual_filed"] <= "2026-12-12"
        if p == "11":
            for k in ("sales", "prior_sales", "net_income"):
                assert int(r[k]) == rec["values"][k]["usd"], (code, k)
        else:
            import gzip
            path = BASE / PANELS[p][1].replace(".csv", "-inputs.jsonl.gz")
            with gzip.open(path, "rt") as f:
                q = next(x for x in map(json.loads, f) if x["quarter"] == 3 and x["cik"] == r["cik"])
            assert q["accession"] == rec["accession"]
            for k in ("sales", "prior_sales", "net_income"):
                x = rec["values"][k]
                assert [x["tag"], *x["dates"], x["usd"]] in q["facts"], (code, k)
        entries[code] = r
    return entries


def profile(p, r, rec):
    def number(key):
        return rec["values"].get(key, {}).get("usd")

    scale = float(r.get("fy_sales") or r["revenue"])
    sales, prior, profit = (number(k) for k in ("sales", "prior_sales", "net_income"))
    assets, ppe, liabilities, mix = (number(k) for k in ("assets", "ppe", "liabilities", "mix"))
    assert min(scale, sales, prior, assets) > 0
    assert ppe is None or 0 <= ppe <= assets
    assert mix is None or 0 <= mix <= sales
    return dict(
        cik=r["cik"], code=p["code"], name=r["name"], sic=r["sic"], role=r["role"],
        panel=r.get("panel", r["source_panel"]), source_panel=r["source_panel"], group=r["group"],
        url=rec["url"], accession=rec["accession"], filed=rec["filed"], retrieved_utc=rec["retrieved_utc"],
        source="SEC 10-Q", period="2026-09-30", search_terms=p["anchors"].split(";"),
        annual_url=r["annual_url"], annual_filed=r["annual_filed"], annual_accession=r["annual"],
        fy_sales=scale, sales=sales, prior_sales=prior, net_income=profit, assets=assets, ppe=ppe,
        liabilities=liabilities, liabilities_assets=liabilities / assets if liabilities is not None else None,
        ppe_assets=ppe / assets if ppe is not None else None, ppe_tag=rec["values"].get("ppe", {}).get("tag"),
        mix_label=bilingual(p["mix_en"], p["mix_he"]), mix_sales=mix,
        mix_percent=100 * mix / sales if mix is not None else None,
        growth_percent=100 * (sales / prior - 1), margin_percent=100 * profit / sales,
        profile=bilingual(p["en"], p["he"]),
    )


def judgment(t, c, p, rank, original_codes):
    ratio = c["fy_sales"] / t["fy_sales"]
    scale = abs(log(ratio))
    complete = None
    if None not in (t["ppe_assets"], c["ppe_assets"]):
        complete = scale + abs(t["ppe_assets"] - c["ppe_assets"])
    return dict(target=t["cik"], candidate=c["cik"], target_code=t["code"], candidate_code=c["code"],
                grade=p["grade"], relevance=p["relevance"], rank=rank, original=c["code"] in original_codes,
                registered_alternate=c["group"] == t["code"] and c["role"] == "alternate",
                fy_sales_ratio=ratio, sales_distance=scale, complete_distance=complete,
                reason=bilingual(p["en"], p["he"]))


def directions(t, others):
    g = t["growth_percent"] - median(r["growth_percent"] for r in others)
    m = t["margin_percent"] - median(r["margin_percent"] for r in others)
    if g > 1 + 1e-10 and m > 0.5 + 1e-10:
        return "positive", g, m
    if g < -1 - 1e-10 and m < -0.5 - 1e-10:
        return "negative", g, m
    return "neutral", g, m


def evaluate(t, issuers, original, judgments):
    assert original["status"] == "pending"
    frozen = original["peers"].split()
    original_codes = [issuers[c]["code"] for c in frozen]
    within = [v for v in issuers.values() if v["sic"] == t["sic"] and v["cik"] != t["cik"]]
    pairs = []
    grade_counts = Counter()
    for j in judgments:
        for key in j["candidates"].split():
            candidate = next(v for v in within if v["code"] == key)
            pairs.append(judgment(t, candidate, j, len(pairs) + 1 if j["grade"] in "AB" else None, original_codes))
            grade_counts[j["grade"]] += 1
    by_id = {p["candidate"]: p for p in pairs}
    assert len(by_id) == len(pairs) == len(within) and len(frozen) == 2
    fallback = any(p["complete_distance"] is None for p in pairs)
    for pair in pairs:
        pair["automated_distance"] = pair["sales_distance"] if fallback else pair["complete_distance"]
    ties = {k: [[a["candidate"], b["candidate"]] for a, b in combinations(pairs, 2) if a[k] == b[k]]
            for k in ("sales_distance", "automated_distance")}
    expert = [p for p in pairs if p["rank"]]
    assert [x["grade"] for x in expert] == sorted(x["grade"] for x in expert)

    def dist(p):
        return p["automated_distance"], p["candidate"]

    methods = dict(
        original=[by_id[c] for c in frozen],
        sales=sorted(pairs, key=lambda p: (p["sales_distance"], p["candidate"])),
        automated=sorted(pairs, key=dist),
        complete=[] if fallback else sorted(pairs, key=dist),
        expert=expert, strict=[p for p in expert if p["grade"] == "A"],
        hybrid=sorted(expert, key=lambda p: (p["grade"], *dist(p))),
    )
    results = []
    for method, order in methods.items():
        for k in ([2] if method == "original" else [1, 2, 3]):
            available = len(order) >= k
            chosen = order[:k] if available else []
            names = [p["candidate"] for p in chosen]
            call, g, m = directions(t, [issuers[c] for c in names]) if available else (None, None, None)
            if method == "original":
                assert call == original["third"]
                for value, a, b in ((g, "growth_gap", "input_g3"), (m, "margin_gap", "input_m3")):
                    assert isclose(value, float(original.get(a) or original[b]), abs_tol=1e-8)
            year = "Q" + original["quarter"] if "quarter" in original else original["panel"][:2]
            results.append(dict(
                target=t["cik"], target_code=t["code"], sic=t["sic"], panel=t["panel"],
                method=method, k=k, peers=names, peer_codes=[p["candidate_code"] for p in chosen],
                grades=[p["grade"] for p in chosen], relevance=[p["relevance"] for p in chosen],
                capacity=len(order), call=call, growth_gap=g, margin_gap=m, original=original["third"],
                changed=(call != original["third"]) if call else None,
                overlap=len(set(names) & set(frozen)) if call else None,
                membership_changed=(set(names) != set(frozen)) if call else None,
                outcome_peers=frozen, outcome_codes=original_codes, horizon="2027" + year,
                deadline=original["deadline"], status="pending", fallback=fallback and method in ("automated", "hybrid"),
                abstention=None if call else ("missing_intensity" if method == "complete" else "insufficient_peers"),
            ))
    case = dict(target=t["cik"], code=t["code"], original_peers=frozen, original_codes=original_codes,
                grades=dict(grade_counts), ties=ties, fallback=fallback, candidates=len(pairs))
    return pairs, results, case


def summarize(calls):
    for method in METHODS:
        for k in ([2] if method == "original" else [1, 2, 3]):
            sample = [r for r in calls if r["method"] == method and r["k"] == k]
            calls_made = [r for r in sample if r["call"]]
            grades = Counter(g for r in calls_made for g in r["grades"])
            links = Counter(g for r in calls_made for g in r["relevance"])
            yield dict(method=method, k=k, targets=len(sample), issued=len(calls_made),
                       abstained=len(sample) - len(calls_made), slots=sum(grades.values()),
                       primary=grades["A"], comparable=grades["A"] + grades["B"],
                       rejected=grades["X"], unknown=grades["U"],
                       direct=links["D"], relevant=links["D"] + links["R"],
                       all_comparable=sum(set(r["grades"]) <= {"A", "B"} for r in calls_made),
                       changed=sum(r["changed"] for r in calls_made),
                       same_direction=sum(not r["changed"] for r in calls_made),
                       reversed=sum(r["changed"] and "neutral" not in (r["call"], r["original"]) for r in calls_made),
                       changed_sets=sum(r["membership_changed"] for r in calls_made),
                       retained_slots=sum(r["overlap"] for r in calls_made),
                       fallback=sum(r["fallback"] for r in calls_made))


def run(records):
    rows = validate_inputs(records)
    companies = {}
    for p in table("profiles.psv"):
        code = p["code"]
        item = profile(p, rows[code], records[code])
        companies[item["cik"]] = item
    assert len(companies) == len(rows) == 45
    pairs, calls, cases = [], [], []
    for t in companies.values():
        if t["role"] != "target":
            continue
        original = next(v for v in csvfile(PANELS[t["source_panel"]][1]) if v["cik"] == t["cik"])
        judgments = [x for x in table("decisions.psv") if x["target"] == t["code"]]
        p, c, case = evaluate(t, companies, original, judgments)
        pairs.extend(p)
        calls.extend(c)
        cases.append(case)
    assert len(cases) == 13 and len(pairs) == 86 and len(calls) == 247
    return dict(version="P1", cutoff="2026-12-12", origin="2026Q3", currency="USD", pending=True,
                issuers=list(companies.values()), pairs=pairs, cases=cases, calls=calls, summary=list(summarize(calls)))


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=1) + "\n"


if __name__ == "__main__":
    check_order()
    evidence = HERE / "evidence.json"
    if "--originals" in sys.argv:
        sources = packet()
        if evidence.exists():
            assert evidence.read_text() == dump(sources)
        else:
            evidence.write_text(dump(sources))
    report = run(json.loads(evidence.read_text()))
    (HERE / "review.json").write_text(dump(report))
    for row in report["summary"]:
        if row["k"] == 2:
            print(row)
