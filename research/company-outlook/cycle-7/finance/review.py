"""Rebuild financial predictions and grades from archived whole-entity facts without the study engine."""

from collections import defaultdict
from datetime import datetime
from decimal import Decimal as D
from hashlib import sha256
from runpy import run_path

from debt import CALC, inputs
from oversight import HERE, ROOT, read, save

BASE = HERE.parent
PRIOR = run_path(str(ROOT / "cycle-5/finance/review.py"))
records = PRIOR["statements"]
TAGS = set(PRIOR["SALES"])
SALES = TAGS | {PRIOR["TAX"]}
SPANS = {
    "nine": ("01-01", "09-30"),
    "third": ("07-01", "09-30"),
    "next": ("04-01", "06-30"),
    "annual": ("01-01", "12-31"),
}
MODELS = ("nine", "third", "v6", "persistence", "neutral")
PHASES = ("early", "final")
SPREADS = CALC["spreads"]
SIGN = CALC["joint_direction"]


def times():
    t0 = datetime.fromisoformat((HERE / "diagnostic.utc").read_text().strip())
    for folder, file in ((HERE, "diagnostic.sha256"), (BASE, "controls.sha256")):
        for line in (folder / file).read_text().splitlines():
            digest, p = line.split("  ", 1)
            assert sha256((folder / p).read_bytes()).hexdigest() == digest
    for step in ("method", "forecasts", "early", "final"):
        stamp, h, path = (BASE / (step + ".utc")).read_text().strip().split()
        assert t0 < (t0 := datetime.fromisoformat(stamp))
        manifest = BASE / path
        assert sha256(manifest.read_bytes()).hexdigest() == h
        for line in manifest.read_text().splitlines():
            digest, p = line.split("  ", 1)
            assert sha256((BASE / p).read_bytes()).hexdigest() == digest, p


def key(r):
    return int(r["year"]), r["cik"]


def members(row):
    return [(int(row["year"]), a) for a in [row["cik"], *row["peers"].split()]]


def measure(s, p, n):
    assert s > 0 and p > 0
    return {"sales": 100 * (s - p) / p, "margin": 100 * n / s}


def interim(doc, part):
    if not doc.get("accession"):
        return
    y = doc["fiscal_year"]
    first, last = SPANS[part]
    a = 1 if part == "annual" else 0
    deadline = {"annual": "06-30", "next": "09-30"}.get(part, "12-12")
    assert f"{y}-{last}" < doc["filed"] <= f"{y + a}-{deadline}"
    total, common = [], set(TAGS)
    for yr in (y, y - 1):
        data = [
            (t, D(str(v)))
            for t, s, e, v in doc["facts"]
            if (s, e) == (f"{yr}-{first}", f"{yr}-{last}")
        ]
        sales = {v for t, v in data if t in SALES}
        if len(sales) != 1 or min(sales) <= 0:
            return
        total.extend(sales)
        common &= {t for t, v in data}
        if yr == y:
            net = {v for t, v in data if t == "NetIncomeLoss"}
            if len(net) != 1:
                return
    if common:
        return (*total, *net, common)


def residual(fy, f, ytd, base):
    if not f or f[1] != base or not f[3] & ytd[3]:
        return
    year = fy["year"]
    A, B, N = [f[j] - ytd[j] for j in range(3)]
    if min(A, B) <= 0:
        return
    for tag, s, e, value in fy["facts"]:
        if not s:
            continue
        t = year - int(s[:4])
        if (s[5:], e[5:]) == ("01-01", "09-30"):
            expected = ytd
        elif (s[5:], e[5:]) == ("10-01", "12-31"):
            expected = (A, B, N)
        else:
            continue
        assert t in (0, 1)
        if (tag in SALES and D(str(value)) != expected[t]) or (
            t == 0 and tag == "NetIncomeLoss" and D(str(value)) != expected[2]
        ):
            return
    return A, B, N, f[3] & ytd[3]


def close(x, y):
    assert abs(D(x) - D(y)) < D("1e-8"), (x, y)


def direction(row, kind, values):
    if all(values):
        vec = [measure(*v[:3]) for v in values]
        gaps = SPREADS(vec)
        assert row[kind] == SIGN(gaps), (key(row), kind, gaps, row[kind])
        close(row[kind + "_growth"], gaps["sales"])
        close(row[kind + "_margin"], gaps["margin"])
    else:
        assert not row[kind], (key(row), kind, values, row[kind])
        if kind + "_missing" in row:
            assert row[kind + "_missing"] == members(row)[values.index(None)][1]
    if kind + "_status" in row:
        assert (row[kind + "_status"] == "graded") == bool(row[kind])


def forecasts():
    groups, interim_data = {}, {}
    for r in records(BASE / "inputs.jsonl.gz"):
        assert r["year"] == r["fiscal_year"] and key(r) not in interim_data
        interim_data[key(r)] = r
        nine, third = [interim(r, m) for m in MODELS[:2]]
        concerns = any(
            e["form"].removesuffix("/A") in {"15-12B", "15-12G", "15-15D"}
            or e["form"].removesuffix("/A") == "8-K"
            and "5.01" in e["items"].split(",")
            for e in r["events"]
        )
        if nine and third and nine[3] & third[3] and not concerns:
            groups[key(r)] = {"nine": nine, "third": third}
    return groups, interim_data


def annual_inputs(needed):
    files = [BASE / "baseline-2020.jsonl.gz"] + [
        ROOT / f"cycle-6/{h}-baseline.jsonl.gz" for h in PHASES
    ]
    result = {}
    for path in files:
        for r in records(path):
            y, k = key(r)
            if y > 10000:
                if y % 100 != 6:
                    continue
                y //= 100
            if (y, k) not in needed:
                continue
            assert (y, k) not in result
            assert (
                r["end"] == f"{y - 1}-12-31"
                and f"{y}-01-01" <= r["filed"] <= f"{y}-06-30"
            )
            # Identical NetIncomeLoss amounts may have adjacent starts. Retain the revenue-aligned entry.
            if r["accession"] == "0001239819-19-000029":
                assert all(
                    ["NetIncomeLoss", f"2018-01-0{d}", "2018-12-31", 11004241]
                    in r["facts"]
                    for d in (1, 2)
                )
                r = dict(
                    r,
                    facts=[
                        x
                        for x in r["facts"]
                        if x[:2] != ["NetIncomeLoss", "2018-01-02"]
                    ],
                )
            info = PRIOR["baseline"](r)
            assert CALC["from_usd"](r, True)[1][1] == f"{y - 2}-12-31"
            result[y, k] = dict(
                **info, sic=r["sic"], filing=r["accession"], name=r["name"]
            )
    assert set(result) == needed
    return result


def raw_calls():
    attempts = {key(r): r for r in read(BASE / "attempts.csv")}
    calls = {key(r): r for r in read(BASE / "predictions.csv")}
    assert {k for k, r in attempts.items() if r["reason"] == "forecast"} == set(calls)
    assert all(
        r["cik"] not in {"0000827054", "0000097476", "0001097864"}
        for r in attempts.values()
    )
    available, docs = forecasts()
    qualified = {k for k, r in attempts.items() if not r["annual_reason"]}
    assert qualified == {k for k in docs if k[0] < 2026}
    bases = annual_inputs(qualified)
    pool = defaultdict(set)
    for k in qualified:
        assert attempts[k]["accession"] == bases[k]["filing"]
        assert bool(attempts[k]["interim"]) == (k not in available)
        if k in available:
            pool[k[0], bases[k]["sic"]].add(k)
    assert {k for group in pool.values() if len(group) >= 3 for k in group} == set(
        calls
    )
    for k, r in calls.items():
        other = pool[k[0], r["sic"]] - {k}
        s = bases[k]["sales"]

        def order(p, s=s):
            v = bases[p]["sales"]
            return max(v, s) / min(v, s), p[1]

        assert members(r)[1:] == sorted(other, key=order)[:3]
        assert r["as_of"] == f"12/12/{k[0]}" and bases[k]["filing"] == r["accession"]
        ids = members(r)
        delta = SPREADS([bases[i]["m"] for i in ids])
        points, v6 = CALC["score"](delta)
        assert D(r["score"]) == points and r["v6"] == v6, (k, r["score"], points)
        assert r["persistence"] == SIGN(delta) and r["neutral"] == "neutral"
        for field in (
            "sales",
            "margin",
            "cash",
            "leverage",
            "earnings",
            "liquidity",
            "change",
        ):
            close(r[field + "_spread"], delta[field])
        assert len({bases[i]["sales"] for i in ids}) == len(ids)
        assert r["interim_accessions"].split() == [docs[i]["accession"] for i in ids]
        for label in MODELS[:2]:
            direction(r, label, [available[i][label] for i in ids])
    print(
        f"Rebuilt {len(calls)} annual and interim calls, {len(qualified)} candidates.",
        flush=True,
    )
    for panel in ("original", "screened"):
        vintage, _ = inputs(panel)
        shadows = read(BASE / f"shadow-{panel}.csv")
        assert {r["cik"] for r in shadows} == set(vintage)
        for r in shadows:
            baseline = vintage[r["cik"]]
            for field in [
                "year",
                "cik",
                "sic",
                "peers",
                "accession",
                "fiscal",
                "as_of",
                "deadline",
                "score",
                "v6",
                "persistence",
                "neutral",
            ]:
                assert r[field] == baseline[field]
            assert r["unavailable"].split() == [
                k[1] for k in members(r) if k not in available
            ]
            for label in MODELS[:2]:
                direction(
                    r, label, [available.get(k, {}).get(label) for k in members(r)]
                )
            calls[key(r)] = r
        print(
            panel,
            len(shadows),
            sum(bool(r["nine"]) for r in shadows),
            "eligible",
            flush=True,
        )
    return calls, bases, available


def simulation():
    def convert(x):
        row = {
            k: D(v)
            for k, v in x.items()
            if k not in ("case", "cik") and not k.startswith("expected")
        }
        s, p, n, h = [
            row[k] for k in ("sales", "previous_sales", "profit", "previous_earnings")
        ]
        m = measure(s, p, n)
        m.update(
            earnings=100 * (n - h) / h,
            change=m["margin"] - 100 * h / p,
            cash=100 * (row["ocf"] - abs(row["outlay"])) / s,
            leverage=-100 * row["debt"] / s,
            liquidity=row["assets"] / row["liabilities"],
        )
        return [m] + [
            measure(*[row[q + a] for a in ("_sales", "_prior", "_net")])
            for q in MODELS[:2]
        ]

    peers = [convert(r) for r in read(BASE / "simulation-peers.csv")]
    raw = read(BASE / "simulations.csv")
    audit = read(BASE / "simulation-results.csv")
    assert (
        len(raw)
        == len(
            {
                tuple(
                    v
                    for k, v in r.items()
                    if k != "case" and not k.startswith("expected")
                )
                for r in raw
            }
        )
        == 3675
    )
    for r, out in zip(raw, audit, strict=True):
        a, b, c = [SPREADS(rows) for rows in zip(convert(r), *peers, strict=True)]
        points, v6 = CALC["score"](a)
        assert out["case"] == r["case"] and out["passed"] == "True"
        assert D(out["score"]) == D(r["expected_score"]) == points
        for k, v in {
            "v6": v6,
            "persistence": SIGN(a),
            "nine": SIGN(b),
            "third": SIGN(c),
        }.items():
            assert out[k] == r["expected_" + k] == v
    print(len(audit), "synthetic profiles, no validation credit.", flush=True)


def history():
    exposure = defaultdict(set)
    for r in read(ROOT / "graded-cases.csv"):
        exposure["annual_target"].add((int(r["outcome_end"][-4:]), r["cik"]))
    for n in range(2, 7):
        old = ROOT / f"cycle-{n}"
        for path in sorted(old.glob("*-grades.csv")):
            for r in read(path):
                if r.get("actual") and r["outcome"].startswith("31/12"):
                    exposure["annual_target"].add((int(r["outcome"][-4:]), r["cik"]))
        for path in sorted(old.rglob("*.jsonl.gz")):
            kind = (
                "interim"
                if path.parent.name == "interim"
                else "actual"
                if "actual" in path.name
                else "basis"
            )
            for r in records(path):
                if "accession" in r:
                    exposure[kind].add(r["accession"])
                for t, s, e, v in r.get("facts", []):
                    if not s or t not in SALES | {"NetIncomeLoss"}:
                        continue
                    if s[5:] == "04-01" and e == s[:4] + "-06-30":
                        exposure["explicit"].add((int(s[:4]), r["cik"]))
                    # Strict sensitivity. Even a partial overlap with the quarter in an aggregate
                    # of sales or net income in the older extracts counts as economic exposure.
                    y = int(s[:4])
                    if s <= f"{y}-06-30" and e >= f"{y}-04-01":
                        exposure["overlap"].add((y, r["cik"]))
                    if e >= f"{y + 1}-04-01":
                        exposure["overlap"].add((y + 1, r["cik"]))
    print("Previous evidence", {k: len(v) for k, v in exposure.items()}, flush=True)
    return exposure


def contrast(bases, keys, alt):
    vectors = [bases[k][alt] for k in keys]
    return CALC["score"](SPREADS(vectors))


def evaluate():
    calls, bases, evidence = raw_calls()
    exp = history()
    embedded = {
        (y - a, k) for r in calls.values() for y, k in members(r) for a in (0, 1, 2)
    }
    grades, example = [], []
    examples = [key(r) for r in calls.values() if key(r) == (2025, "0001438423")]
    for phase in PHASES:
        outcomes = {
            k: {key(r): r for r in records(BASE / f"{phase}-{k}.jsonl.gz")}
            for k in ("next", "annual")
        }
        assert set(outcomes["next"]) == set(outcomes["annual"])
        values = {}
        for k, fy in outcomes["annual"].items():
            nxt = outcomes["next"][k]
            assert nxt["fiscal_year"] == k[0] + 1 and fy["fiscal_year"] == k[0]
            assert not nxt.get("accession") or not any(
                nxt["accession"] in exp[t] for t in ("interim", "basis", "actual")
            )
            values[k] = dict(
                evidence[k], next=interim(nxt, "next"), annual=interim(fy, "annual")
            )
            values[k]["fourth"] = residual(
                fy, values[k]["annual"], values[k]["nine"], bases[k]["sales"]
            )
        for r in read(BASE / f"{phase}-grades.csv"):
            anchor = key(r)
            assert all(r[t] == v for t, v in calls[anchor].items())
            keys = members(r)
            outcome = {(y + 1, k) for y, k in keys}
            for period in ("next", "annual", "fourth"):
                amounts = [values[k][period] for k in keys]
                direction(r, period, amounts)
            for part in ("next", "annual"):
                assert r[part + "_filings"].split() == [
                    outcomes[part][k].get("accession", "-") for k in keys
                ]
            filings = r["annual_filings"].split()
            assert int(r["prior_basis"]) == bool(set(filings) & exp["basis"])
            status = (
                "known_target"
                if anchor in exp["annual_target"]
                else "seen_filing"
                if filings[0] in exp["actual"]
                else "seen_peers"
                if set(filings) & exp["actual"]
                else "new_group"
            )
            assert r["exposure"] == status
            assert int(r["q3_known"]) == bool(
                set(r["interim_accessions"].split()) & exp["interim"]
            )
            assert int(r["clear"]) == outcome.isdisjoint(exp["explicit"])
            assert int(r["unembedded"]) == outcome.isdisjoint(embedded)
            if r["annual"]:
                assert int(r["comparison_recast_flag"]) == any(
                    values[k]["annual"][1] != bases[k]["sales"] for k in keys
                )
            pair, alternate = [
                contrast(bases, keys, m) for m in ("by_pair", "by_asset")
            ]
            distances = [
                max(bases[anchor]["sales"], bases[k]["sales"])
                / min(bases[anchor]["sales"], bases[k]["sales"])
                for k in keys[1:]
            ]
            grades.append(
                dict(
                    phase=phase,
                    **{
                        k: r[k]
                        for k in (
                            "year",
                            "cik",
                            "sic",
                            "peers",
                            "score",
                            *MODELS,
                            "next",
                            "annual",
                            "fourth",
                            "exposure",
                            "prior_basis",
                            "clear",
                            "unembedded",
                            "asset_event",
                            "comparison_recast_flag",
                        )
                    },
                    no_overlap=int(outcome.isdisjoint(exp["overlap"] | embedded)),
                    max_multiple=round(max(distances), 5),
                    extreme=int(max(distances) > 10),
                    signed_component=sum(bases[k]["signed_component"] for k in keys),
                    debt_diff=sum(bases[k]["debt_diff"] for k in keys),
                    capex_diff=sum(bases[k]["capex_diff"] for k in keys),
                    pair_score=pair[0],
                    pair_direction=pair[1],
                    other_score=alternate[0],
                    other_direction=alternate[1],
                    covered_sales=round(
                        values[anchor]["nine"][0] / values[anchor]["annual"][0], 6
                    )
                    if values[anchor]["annual"]
                    else "",
                )
            )
            if anchor in examples:
                for t in ("nine", "third", "annual", "fourth", "next"):
                    for j, k in enumerate(keys):
                        a, b, n, concept = values[k][t]
                        z = measure(a, b, n)
                        example.append(
                            {
                                "period": t,
                                "cik": k[1],
                                "name": bases[k]["name"],
                                "prior_sales": b,
                                "sales": a,
                                "income": n,
                                "growth": round(z["sales"], 6),
                                "margin": round(z["margin"], 6),
                                "growth_gap": round(D(r[t + "_growth"]), 6)
                                if j == 0
                                else None,
                                "margin_gap": round(D(r[t + "_margin"]), 6)
                                if j == 0
                                else None,
                                "result": r[t] if j == 0 else "",
                                "concept": " ".join(sorted(concept)),
                                "interim": r["interim_accessions"].split()[j]
                                if t in ("nine", "third", "fourth")
                                else "",
                                "report": r["annual_filings"].split()[j]
                                if t in ("annual", "fourth")
                                else r["next_filings"].split()[j]
                                if t == "next"
                                else "",
                            }
                        )
    assert len(grades) == len({key(r) for r in grades}) == 1680
    save("grades.csv", grades)
    save("example.csv", example)
    for stage in PHASES:
        for label in ("all", "clear", "unembedded", "both", "no_overlap"):
            subset = [
                x
                for x in grades
                if x["phase"] == stage
                and x["next"]
                and (
                    label == "all"
                    or (label == "both" and x["clear"] == x["unembedded"] == "1")
                    or str(x.get(label)) == "1"
                )
            ]
            print(
                stage,
                label,
                len(subset),
                {m: sum(x["next"] == x[m] for x in subset) for m in MODELS},
            )
    return grades


if __name__ == "__main__":
    times()
    simulation()
    evaluate()
