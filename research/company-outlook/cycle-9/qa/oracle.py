"""Independent read-only audit of the 13 December checkpoint, from frozen receipts and EDGAR files."""

import csv
import gzip
import json
from collections import Counter, defaultdict
from datetime import date, timedelta
from hashlib import sha256
from math import isclose, isfinite
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
RUNTIME = ROOT / ".runtime"
LOCAL = RUNTIME / "f011-cycle9"
STUDY = {n: HERE.parent / f"cycle-{n}" for n in range(2, 9)}
ARCHIVE = {
    "original": RUNTIME / "f011-cycle2/followups/20261213T182303Z",
    "screened": RUNTIME / "f011-cycle3/prospective/followups/20261213T182414723352Z",
}
ANNUAL = {
    "original": STUDY[2] / "forward-predictions.csv",
    "screened": STUDY[3] / "prospective-predictions.csv",
}
GUIDANCE = {"software": STUDY[4] / "events/forward", "holiday": STUDY[6] / "events/forward"}
WINDOWS = {
    "q1": ("01/01/2027", "31/03/2027", "30/06/2027"),
    "q2": ("01/04/2027", "30/06/2027", "30/09/2027"),
    "annual": ("01/01/2026", "31/12/2026", "06/03/2028"),
}
SALES = ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet")
EARNINGS = ("NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic")
LABELS = ("negative", "neutral", "positive")
CHECK_DATE = date(2026, 12, 13)
TOL = 1e-10


def records(path):
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def by_cik(path):
    source = records(path)
    indexed = {r["cik"]: r for r in source}
    assert len(indexed) == len(source)
    return indexed


def members(r):
    return [r["cik"], *r.get("peers", "").split()]


def verify_hashes(base, path):
    lines = path.read_text().splitlines()
    for line in lines:
        digest, fn = line.split("  ", 1)
        assert sha256((base / fn).read_bytes()).hexdigest() == digest, fn
    return len(lines)


def locks():
    print(
        "Prior files",
        {part: verify_hashes(ROOT, LOCAL / f"before-{part}.sha256") for part in ("research", "project")},
    )
    for folder, name, receipt, key in (
        (STUDY[2], "forward", "forward-record.json", "forecast_sha256"),
        (STUDY[3], "prospective", "prospective-record.json", "seal"),
        (GUIDANCE["software"], "forecasts", "record.json", "manifest_sha256"),
        (STUDY[5], "shadow", "shadow.utc", None),
        (STUDY[6], "shadow", "shadow.utc", None),
        (GUIDANCE["holiday"], "forecasts", "forecasts.utc", None),
        (STUDY[7], "predictions", "forecasts.utc", None),
        (STUDY[7], "follow", "follow.utc", None),
        (STUDY[8], "predictions", "forecasts.utc", None),
    ):
        manifest = folder / f"{name}.sha256"
        text = (folder / receipt).read_text()
        if key:
            obj = json.loads(text)
            assert obj["validation_credit"] == 0
            utc, digest = obj["recorded_utc"], obj[key]
        else:
            utc, digest, ref = text.split()
            assert ref == manifest.name
        assert utc < "2026-12-13T18:23:03"
        assert sha256(manifest.read_bytes()).hexdigest() == digest
        verify_hashes(folder, manifest)
    for r in records(HERE / "annual-receipts.csv"):
        d = ARCHIVE[r["panel"]]
        seal = (d / "complete.json").read_bytes()
        assert d.name == r["snapshot"] and sha256(seal).hexdigest() == r["sha256"]
        for fn, digest in json.loads(seal).items():
            assert sha256((d / fn).read_bytes()).hexdigest() == digest
            if fn.endswith(".sha256"):
                assert (d / fn).read_bytes() == (ANNUAL[r["panel"]].parent / fn).read_bytes()


def same(a, b):
    assert isclose(float(a), float(b), rel_tol=1e-12, abs_tol=1e-10), (a, b)


def day(iso):
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def read_raw(path, cik, digest):
    body = gzip.decompress(path.read_bytes())
    assert sha256(body).hexdigest() == digest, cik
    obj = json.loads(body)
    assert int(obj["cik"]) == int(cik)
    return obj


def observations(panels):
    roles = defaultdict(dict)
    for panel, rows in panels.items():
        for k, r in rows.items():
            roles[k][panel] = r["accession"]
    sec = by_cik(HERE / "sec.csv")
    assert len(roles) == 149 and roles.keys() == sec.keys()
    second = by_cik(HERE / "finance/sec-confirmation.csv")
    assert sec.keys() == second.keys() and all(sec[k]["sha256"] == second[k]["sha256"] for k in sec)
    supplements = LOCAL / "2026-12-13"
    for base, log, urltype in (
        (supplements, "receipt.csv", "submissions"),
        (ARCHIVE["original"], "observations.csv", "api/xbrl/companyfacts"),
    ):
        with (base / log).open() as stream:
            data = list(csv.reader(stream))
        assert len(data) == len({r[0] for r in data}) == (99 if base == supplements else 95)
        for k, utc, url, digest in data:
            assert utc.startswith("2026-12-13T") and url == f"https://data.sec.gov/{urltype}/CIK{k}.json"
            if base == supplements:
                assert sec[k]["timestamp_basis"] == "download"
                fields = ("observed_utc", "url", "sha256")
            else:
                fields = ("facts_utc", "facts_url", "facts_sha256")
            assert [sec[k][x] for x in fields] == [utc, url, digest]
    history, tie_errors = {}, []
    for k, roles_by_issuer in roles.items():
        s = sec[k]
        assert set(s["panels"].split()) == roles_by_issuer.keys()
        if "screened" in roles_by_issuer:
            path = ARCHIVE["screened"] / f"{k}-submissions.gz"
            assert s["timestamp_basis"] == "archive_write"
        else:
            path = supplements / f"{k}.gz"
        obj = read_raw(path, k, s["sha256"])
        assert s["url"] == f"https://data.sec.gov/submissions/CIK{k}.json"
        assert s["observed_utc"].startswith("2026-12-13T") and s["name"] == obj["name"]
        raw = obj["filings"]["recent"]
        events = [dict(zip(raw, row, strict=True)) for row in zip(*raw.values(), strict=True)]
        history[k] = {r["accessionNumber"]: r for r in events}
        assert len(history[k]) == len(events)
        assert all(x["filingTo"] < "2026-12-12" for x in obj["filings"]["files"])
        assert min(raw["filingDate"]) < "2026-01-01"
        assert (
            max(raw["filingDate"]) < "2026-12-12"
            and max(raw["acceptanceDateTime"]) < "2026-12-12T18:29:09.995469Z"
        )
        assert s["post_freeze"] == "0"
        for role, acc in roles_by_issuer.items():
            f = history[k][acc]
            if role in ANNUAL:
                assert f["form"] == "10-K" and f["reportDate"] == "2025-12-31"
                assert day(f["filingDate"]) == panels[role][k]["filed"]
                assert not any(r["form"] == "10-K" and r["reportDate"] > "2025-12-31" for r in events)
            else:
                assert f["form"] == "8-K" and f["filingDate"] == panels[role][k]["issued"]

        def key(f):
            return (f["filingDate"], f["acceptanceDateTime"], f["accessionNumber"])

        end = max(events, key=key)
        assert s["latest_accepted_utc"] == end["acceptanceDateTime"]
        if (s["latest_accession"], s["latest_form"], s["latest_filed"]) != (
            end["accessionNumber"],
            end["form"],
            day(end["filingDate"]),
        ):
            tie_errors.append(k)
        f = max((r for r in events if r["form"] in ("10-K", "10-Q")), key=key)
        assert (s["last_periodic"], s["periodic_accession"], s["indexed_period"], s["periodic_filed"]) == (
            f["form"],
            f["accessionNumber"],
            day(f["reportDate"]),
            day(f["filingDate"]),
        )
        assert (
            s["periodic_url"]
            == f"https://www.sec.gov/Archives/edgar/data/{int(k)}/{f['accessionNumber'].replace('-', '')}/{f['primaryDocument']}"
        )
        if "original" in roles_by_issuer:
            obj = read_raw(ARCHIVE["original"] / f"{k}.gz", k, s["facts_sha256"])
            assert all(
                r["filed"] < "2026-12-12"
                for group in obj["facts"].values()
                for tag in group.values()
                for seq in tag["units"].values()
                for r in seq
            )
        else:
            assert not any(s[field] for field in ("facts_utc", "facts_sha256", "facts_url"))
    print(
        "Fresh issuer submissions",
        len(history),
        "last filing",
        max(f["filingDate"] for t in history.values() for f in t.values()),
        "latest accession mismatches",
        len(tie_errors),
    )
    assert not tie_errors, tie_errors
    return history


def spread(values):
    return values[0] - median(values[1:])


def classify(g, m):
    if g > 1 + TOL and m > 0.5 + TOL:
        return "positive"
    if g < -1 - TOL and m < -0.5 - TOL:
        return "negative"
    return "neutral"


def band(score):
    return "negative" if score < 35 else "positive" if score >= 65 else "neutral"


def points(value, weight, scale):
    return round(min(weight, max(0, (1 + value / scale) * weight / 2)), 1)


def amount(facts, end, tags, start=None):
    for tag in tags:
        vals = facts.get((tag, start, end), set())
        if vals:
            (value,) = vals
            return value


def annual(facts, strict):
    end = "2025-12-31"

    def current(*tags):
        return amount(facts, end, tags, "2025-01-01")

    def prior(*tags):
        return amount(facts, "2024-12-31", tags, "2024-01-01")

    def closing(tag):
        return amount(facts, end, (tag,))

    sales, prev = current(*SALES), prior(*SALES)
    if strict:
        for read in (current, prior):
            assert len({read(t) for t in SALES} - {None}) == 1
    income, prev_income = current(*EARNINGS), prior(*EARNINGS)
    assert sales > 0 and prev > 0 and prev_income > 0
    cash = current("NetCashProvidedByUsedInOperatingActivities")
    spend = current("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets")
    debt = closing("LongTermDebt")
    if debt is None:
        debt = closing("LongTermDebtCurrent") + closing("LongTermDebtNoncurrent")
    margin = 100 * income / sales
    operating = current("OperatingIncomeLoss")
    interest = current("InterestExpenseNonoperating", "InterestExpenseDebt")
    return [
        100 * (sales / prev - 1),
        100 * (income / prev_income - 1),
        margin,
        100 * (cash - abs(spend)) / sales,
        -100 * debt / sales,
        closing("AssetsCurrent") / closing("LiabilitiesCurrent"),
        margin - 100 * prev_income / prev,
        100 * operating / sales if operating is not None else None,
        operating / interest if operating is not None and interest and interest > 0 else None,
    ]


def quarter(facts, month):
    def sales(year):
        tags = (*SALES, "RevenueFromContractWithCustomerIncludingAssessedTax")
        return {t: amount(facts, f"{year}-09-30", (t,), f"{year}-{month}-01") for t in tags}

    curr, last = sales(2026), sales(2025)
    profit = amount(facts, "2026-09-30", ("NetIncomeLoss",), f"2026-{month}-01")
    if not any(curr[k] and last[k] for k in SALES) or profit is None:
        return
    today = set(curr.values()) - {None}
    prior = set(last.values()) - {None}
    if len(today) != 1 or len(prior) != 1 or min(today | prior) <= 0:
        return
    return 100 * (min(today) / min(prior) - 1), 100 * profit / min(today)


def facts_for_filing(gaap, f):
    by_date = defaultdict(set)
    for tag, spec in gaap.items():
        for row in spec["units"].get("USD", []):
            if (
                row["accn"] == f["accessionNumber"]
                and row["form"] == f["form"]
                and row["filed"] == f["filingDate"]
            ):
                assert isfinite(row["val"])
                if f["form"] != "10-Q" or row.get("fp") == "Q3":
                    by_date[tag, row.get("start"), row["end"]].add(row["val"])
    return by_date


def baseline(annual_calls, history):
    sources = {r["cik_or_quarter"]: r for r in records(STUDY[7] / "sources.csv")}
    ratios, q3, blocked, asset = {}, {}, set(), set()
    for k, r in annual_calls.items():
        source = sources[k]
        assert source["retrieved_utc"] < "2026-12-12T21:44:11"
        obj = read_raw(RUNTIME / source["archive"] / f"{k}.gz", k, source["sha256_raw_json_or_sub_txt"])
        gaap = obj["facts"]["us-gaap"]
        ratios[k] = annual(
            facts_for_filing(gaap, history[k][r["accession"]]), source["archive"] == "f011-cycle3"
        )
        events = [e for e in history[k].values() if e["filingDate"] >= "2026-01-01"]
        for e in events:
            form = e["form"].removesuffix("/A")
            items = e["items"].split(",") if form == "8-K" else []
            if form in {"15-12B", "15-12G", "15-15D"} or "5.01" in items:
                blocked.add(k)
            if "2.01" in items:
                asset.add(k)
        choices = [e for e in events if e["form"] == "10-Q" and e["filingDate"] > "2026-09-30"]
        if choices and k not in blocked:
            first = min(choices, key=lambda v: (v["filingDate"], v["accessionNumber"]))
            facts = facts_for_filing(gaap, first)
            third, nine = quarter(facts, "07"), quarter(facts, "01")
            if third and nine:
                q3[k] = first["accessionNumber"], third, nine
    return ratios, q3, blocked, asset


def verify_guidance(panel, forecasts):
    folder = GUIDANCE[panel]
    data = RUNTIME / ("f011-cycle4-events" if panel == "software" else "f011-cycle6-events") / "forward"
    for r in records(folder / "inputs/exhibits.csv"):
        fn = r["symbol"] + r["filed"] + ".ex" if panel == "software" else r["accession"] + "-" + r["file"]
        assert sha256((data / fn).read_bytes()).hexdigest() == r["sha256"]
    for f in forecasts.values():
        lo, hi, last, prior, year = (float(f[k + "_m"]) for k in ("low", "high", "last", "prior", "year"))
        ratios = []
        for r in records(folder / "lagged-errors.csv"):
            if f["symbol"] != r["symbol"]:
                continue
            assert r.get("resolved", r.get("announced")) < f["issued"] < f["recorded_utc"]
            keys = ("midpoint_usd", "reported_usd") if panel == "software" else ("midpoint_m", "actual_m")
            ratio = float(r[keys[0]]) / float(r[keys[1]])
            same(ratio, r["ratio"])
            ratios.append(ratio)
        assert len(ratios) == 4
        same(median(ratios), f["median_ratio"])
        mid = (lo + hi) / 2
        estimates = {
            "raw": mid,
            "adjusted": mid / median(ratios),
            "growth": year * last / prior,
            "last": last,
            "year": year,
        }
        for method, v in estimates.items():
            same(v, f[method + "_m"])
            d = "up" if v > 1.01 * year else "down" if v < 0.99 * year else "flat"
            assert d == f[method + "_direction"]
        assert f["always_up_direction"] == "up" and f["status"] == "pending"
        start = date.fromisoformat(f.get("target_start", f.get("start")))
        assert start <= CHECK_DATE < start + timedelta(days=74)
        assert estimates["adjusted"] > hi
        if panel == "holiday":
            same((estimates["adjusted"] + mid) / 2, f["tie_m"])


WEIGHTS = (12, 10, 10, 5, 2, 1, 5)
SCALES = (20, 30, 20, 15, 30, 0.8, 5)
METHODS = ("v6", "third", "growth", "margin", "both", "nine", "persistence", "neutral")


def ratios_to_score(ids, ratios):
    gaps = [spread(col) if None not in col else None for col in zip(*(ratios[m] for m in ids))]
    parts = [points(val, w, s) for val, w, s in zip(gaps, WEIGHTS, SCALES)]
    total = round(sum(parts), 1)
    return gaps, parts, total, round(total * 100 / 45, 1)


def verify_annual(r, ratios, shadow):
    ids = members(r)
    k = r["cik"]
    gaps, parts, total, score = ratios_to_score(ids, ratios)
    same(score, r["score"])
    assert r["v6"] == band(score) and r["neutral"] == "neutral"
    assert r["persistence"] == classify(gaps[0], gaps[2])
    direction = LABELS.index(r["v6"]) - 1
    for field, delta in zip(
        ["sales", "earnings", "margin", "cash", "leverage", "liquidity", "change", "operating", "service"],
        gaps,
        strict=True,
    ):
        if field not in r:
            continue
        if delta is None:
            assert not r[field] and not r[field + "_spread"]
            continue
        same(delta, r[field + "_spread"])
        min_gap = {"margin": 0.5, "sales": 1}.get(field, 0)
        assert r[field] == (r["v6"] if direction * delta > min_gap + TOL else "neutral")
    if "other_group" in r:
        assert r["other_peers"] == band(ratios_to_score([k, *r["other_group"].split()], ratios)[-1])
        assert r["sector"] == (r["cash"] if 10 <= int(r["sic"][:2]) <= 39 else r["v6"])
        assert r["cycle"] == r["v6"]
    for n, rule, delta in [(5, "cash", gaps[3]), (6, "change", gaps[6])]:
        entry = shadow[n][k]
        same(entry[rule + "_spread"], delta)
        original = r["persistence"]
        opposed = delta * (LABELS.index(original) - 1) < -TOL
        expected = "neutral" if opposed else original
        assert expected == entry[rule + "_persistence"]
        r[rule + "_persistence"] = expected
    r["annual_margin"] = r["margin"]
    return parts, total


def verify_quarter(q, annual_calls, interim, parts, total):
    group = members(q)
    assert q["annual_accessions"].split() == [annual_calls[m]["accession"] for m in group]
    assert q["interim_accessions"].split() == [interim[m][0] for m in group]
    for field, j in [("nine", 2), ("third", 1)]:
        g, m = map(spread, zip(*(interim[c][j] for c in group)))
        assert q[field] == classify(g, m)
        same(q[field + "_growth"], g)
        same(q[field + "_margin"], m)
    assert list(map(float, q["annual_parts"].split())) == parts
    same(q["annual_points"], total)
    pg, pm = points(g, 12, 20), points(m, 10, 20)
    same(q["growth_points"], pg)
    same(q["margin_points"], pm)
    for key, extra, divisor in (
        ("v6", 0, 45),
        ("growth", pg, 57),
        ("margin", pm, 55),
        ("both", pg + pm, 67),
        ("flat_growth", 6, 57),
        ("flat_margin", 5, 55),
        ("flat_both", 11, 67),
    ):
        value = round(100 * round(total + extra, 1) / divisor, 1)
        same(value, q[key + "_score"])
        assert q[key] == band(value)


def check_panels(panels, histories):
    sales = by_cik(STUDY[3] / "prior-ledger-sales.csv")
    scope = {
        k
        for k, r in by_cik(STUDY[8] / "finance/amounts.csv").items()
        if r["prior_usd"] != r["original_prior_usd"]
    }
    assert len(scope) == 9
    assert not panels["original"].keys() & panels["screened"].keys()
    statuses = records(HERE / "status.csv")
    inventory = {(r["panel"], r["horizon"], r["cik"]): r for r in statuses}
    assert len(inventory) == len(statuses) == 271
    for panel, calls in panels.items():
        if panel in GUIDANCE:
            verify_guidance(panel, calls)
            assert len(calls) == 3
            for k, r in calls.items():
                s = inventory[panel, "guidance", k]
                assert (s["name"], s["peers"], s["announce_by"], s["deadline"], s["reason"]) == (
                    r["symbol"],
                    "",
                    "31/03/2027",
                    "30/04/2027",
                    "quarter_in_progress",
                )
            continue
        ratios, q3, blocked, assets = baseline(calls, histories)
        graded = by_cik(ARCHIVE[panel] / "grades.csv")
        previous = {n: by_cik(STUDY[n] / f"shadow-{panel}.csv") for n in (5, 6, 7)}
        assert all(d.keys() == calls.keys() for d in [graded, *previous.values()])
        paired = {name: by_cik(STUDY[8] / f"{name}-{panel}.csv") for name in WINDOWS}
        q2 = by_cik(STUDY[7] / f"q2-{panel}.csv")
        eligible = {k for k, r in calls.items() if set(members(r)) <= q3.keys()}
        assert eligible == q2.keys() and all(eligible == d.keys() for d in paired.values())
        assert (len(calls), len(eligible)) == ((95, 29) if panel == "original" else (50, 31))
        for k, r in calls.items():
            group = set(members(r))
            assert len(group) == len(members(r)) in (3, 4) and group <= calls.keys()
            assert all(calls[m]["sic"] == r["sic"] for m in group)
            assert (r["fiscal"], r["as_of"], r["deadline"]) == ("31/12/2025", "12/12/2026", "06/03/2028")
            assert all(
                table[k][field] == r[field]
                for table in previous.values()
                for field in (
                    "v6",
                    "persistence",
                    "neutral",
                    "peers",
                    "accession",
                    "score",
                    "as_of",
                    "deadline",
                )
            )
            parts, total = verify_annual(r, ratios, previous)
            assert not graded[k]["actual"] and not graded[k]["outcome"]
            assert graded[k]["status"] == (
                "pending_target_no_next_annual_by_deadline"
                if panel == "original"
                else "pending_target_no_verified_annual"
            )
            if k in eligible:
                q = paired["q1"][k]
                verify_quarter(q, calls, q3, parts, total)
                assert all(
                    x[field] == q[field]
                    for field in (
                        "third",
                        "nine",
                        "peers",
                        "v6",
                        "persistence",
                        "neutral",
                        "interim_accessions",
                    )
                    for x in (q2[k], previous[7][k])
                )
                assert all(q[f] == r[f] for f in ("v6", "persistence", "neutral", "peers", "accession"))
                for horizon, cohort in paired.items():
                    row = cohort[k]
                    assert all(row[f] == q[f] for f in row if f not in ("start", "end", "by"))
                    assert (row["start"], row["end"], row["by"]) == WINDOWS[horizon] and row[
                        "status"
                    ] == "pending"
            else:
                assert not previous[7][k]["third"] and not previous[7][k]["nine"]
            for horizon in WINDOWS if k in eligible else ("annual",):
                s = inventory[panel, horizon, k]
                assert (
                    s["peers"] == r["peers"]
                    and s["name"] == r["name"]
                    and s["deadline"] == WINDOWS[horizon][2]
                )
                assert s["reason"] == (graded[k]["status"] if horizon == "annual" else "window_not_open")
                assert int(s["quarterly_pair"]) == int(k in eligible)
                for flag, ids in {
                    "control_or_reporting": blocked,
                    "asset_event": assets,
                    "bought_out": {"0000944148", "0001005757", "0001847590", "0001372020"},
                    "reverse_acquisition": {"0000866829"},
                    "successor": {"0001575828"},
                    "q3_recast": scope if k in eligible else set(),
                }.items():
                    assert set(s[flag].split()) == group & ids, (k, flag, s[flag], group & ids)
                assert s["annual_sales_flag"] == (
                    sales[k]["conflicting_sales"] if panel == "original" else ""
                )
        print(
            panel,
            "full",
            len(calls),
            "quarterly",
            len(eligible),
            "issuers",
            len(set().union(*(members(q) for q in q2.values()))),
        )
    assert all(r["as_of"] == "13/12/2026" and r["status"] == "pending" and not r["actual"] for r in statuses)
    distributions = records(HERE / "distribution.csv")
    for s in distributions:
        n, p, method = s["horizon"], s["panel"], s["method"]
        q = by_cik(STUDY[8] / f"{n}-{p}.csv")
        cohort = panels[p] if n == "annual" else q
        assert int(s["frozen"]) == len(cohort)
        if method in ("growth", "margin", "both", "third", "nine"):
            cohort = q
        rows = [r for r in cohort.values() if r[method]]
        counts = Counter(r[method] for r in rows)
        assert int(s["available"]) == len(rows)
        assert all(counts[label] == int(s[label]) for label in LABELS)
        assert sum(x[method] != x["v6"] for x in rows) == int(s["differs_v6"])
        assert s["graded"] == "0" and not any(s[f] for f in ("accuracy", "severe", "fp", "fn", "ci"))
    assert len(distributions) == 66
    print(
        "Guidance 6, pending targets by horizon", len(inventory), "method distributions", len(distributions)
    )


def examples():
    """Check historical exhibits against the earlier SEC archives by period and accession."""
    sources = {r["cik_or_quarter"]: r for r in records(STUDY[7] / "sources.csv")}
    amounts = {}
    for name in ("statements", "q2-statements"):
        for r in records(HERE / f"finance/{name}.csv"):
            cik, end = r["cik"], r["quarter_end"]
            s = sources[cik]
            doc = read_raw(RUNTIME / s["archive"] / f"{cik}.gz", cik, s["sha256_raw_json_or_sub_txt"])
            for role in ("net", "sales", "prior"):
                year = int(end[:4]) - int(role == "prior")
                start = f"{year}-{int(end[5:7]) - 2:02d}-01"
                rows = doc["facts"]["us-gaap"][r[role + "_tag"]]["units"]["USD"]
                values = {
                    x["val"]
                    for x in rows
                    if x["accn"] == r["accession"]
                    and x["form"] == "10-Q"
                    and x["filed"] == r["filed"]
                    and x.get("start") == start
                    and x["end"] == str(year) + end[4:]
                }
                assert values == {int(r[role + "_usd"])}, (cik, role, values)
            amounts[cik, end] = tuple(int(r[key + "_usd"]) for key in ("sales", "prior", "net"))
    assert len(amounts) == 34
    for name in ("cases", "q2-cases"):
        for r in records(HERE / f"finance/{name}.csv"):
            period = {"third": "09-30", "actual": "03-31", "next": "06-30"}[r["observed"]]
            year = int(r["origin"][-4:]) + int(r["observed"] != "third")
            growth, margin = [], []
            for cik in members(r):
                sales, prior, net = amounts[cik, f"{year}-{period}"]
                if cik == r["cik"]:
                    if r["basis"] == "pro_forma_prior":
                        prior = 1_345_500_000
                    if r["basis"] == "continuing_income":
                        net = 74_900_000
                    if r["basis"] == "incompatible_original_prior":
                        prior = amounts[cik, "2025-03-31"][0]
                growth.append(100 * (sales / prior - 1))
                margin.append(100 * net / sales)
            g, m = spread(growth), spread(margin)
            assert classify(g, m) == r["direction"]
            same(g, r["growth_pp"])
            same(m, r["margin_pp"])
    print("34 historical filings, 102 USD cells and 12 example calculations")


def main():
    locks()
    panels = {p: by_cik(d) for p, d in ANNUAL.items()} | {
        p: by_cik(d / "forecasts.csv") for p, d in GUIDANCE.items()
    }
    history = observations(panels)
    check_panels(panels, history)
    examples()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    main()
