"""Trace US inputs and score arithmetic from frozen SEC extract accessions."""

from evidence import *
from concurrent.futures import ProcessPoolExecutor


def num(v):
    return float(v) if v else None


def inspect(company):
    k, source, rows = company
    body = gzip.decompress((R / source / (k + ".gz")).read_bytes())
    raw = json.loads(body)
    assert int(raw["cik"]) == int(k)
    selected = {r[typ] for r in rows for typ in ("a", "q")}
    vals = collections.defaultdict(set)
    dates = collections.defaultdict(set)
    for tag, info in raw["facts"]["us-gaap"].items():
        for x in info["units"].get("USD", []) + info["units"].get("usd", []):
            if x["accn"] in selected:
                vals[x["accn"], tag, x.get("start"), x["end"]].add(x["val"])
                dates[x["accn"]].add((x["form"], x["filed"]))
    for r in rows:
        assert digest(body) == r["digest"]
        y = int(r["year"])
        a = r["a"]
        q = r["q"]
        assert dates[a] == {("10-K", r["afiled"])} and dates[q] == {
            ("10-Q", r["qfiled"])
        }
        assert str(y) + "-01-01" <= r["afiled"] <= str(y) + "-06-30" and str(
            y
        ) + "-10-01" <= r["qfiled"] <= str(y) + ("-12-13" if y == 2026 else "-12-12")

        def amount(source, start, end, tag):
            s = vals[source, tag, start, end]
            if len(s) == 1:
                return next(iter(s))

        def fy(t, l=1):
            return amount(
                a, r["start" if l == 1 else "priorStart"], f"{y - l}-12-31", t
            )

        def bal(t, l=1):
            return amount(a, None, f"{y - l}-12-31", t)

        def latest(t, z=y, nine=False):
            return amount(q, f"{z}-" + ("01-01" if nine else "07-01"), f"{z}-09-30", t)

        def first(tags, func):
            for t in tags:
                n = func(t)
                if n is not None:
                    return n

        def sales(f):
            amounts = {n for t in GAAP if (n := f(t)) is not None}
            assert len(amounts) == 1 and min(amounts) > 0
            return amounts.pop()

        fields = {}
        for l, sk, ik, gk in [
            (1, "sales", "ni", "group"),
            (2, "prior", "old", "oldgroup"),
        ]:
            fields[sk] = sales(lambda t: fy(t, l))
            fields[ik] = first(
                [
                    "NetIncomeLoss",
                    "ProfitLoss",
                    "NetIncomeLossAvailableToCommonStockholdersBasic",
                ],
                lambda t: fy(t, l),
            )
            fields[gk] = fy("ProfitLoss", l)
        short, long = bal("LongTermDebtCurrent"), bal("LongTermDebtNoncurrent")
        both = short + long if None not in (short, long) else None
        total = bal("LongTermDebt")
        fields.update(
            qs=sales(latest),
            qp=sales(lambda t: latest(t, y - 1)),
            qn=latest("NetIncomeLoss"),
            qg=latest("ProfitLoss"),
            cfo=fy("NetCashProvidedByUsedInOperatingActivities"),
            capex=first(
                [
                    "PaymentsToAcquirePropertyPlantAndEquipment",
                    "PaymentsToAcquireProductiveAssets",
                ],
                fy,
            ),
            debt=both if total is None else total,
            pair=both,
            assets=bal("AssetsCurrent"),
            liabs=bal("LiabilitiesCurrent"),
            ppe=bal("PropertyPlantAndEquipmentNet", 2),
            priorAssets=bal("Assets", 2),
            cash9=latest("NetCashProvidedByUsedInOperatingActivities", nine=True),
            earn9=latest("NetIncomeLoss", nine=True),
        )
        for t, n in fields.items():
            assert num(r[t]) == n, (k, y, t, r[t], n)
    return len(rows)


def audit_inputs():
    groups = collections.defaultdict(list)
    for r in table("inputs.csv"):
        groups[r["cik"], r["source"]].append(r)
    with ProcessPoolExecutor(3) as workers:
        print(
            "traced company periods",
            sum(
                workers.map(
                    inspect, [(k, s, v) for (k, s), v in groups.items()], chunksize=8
                )
            ),
        )


def v6(rows, mode):
    if len(rows) < 3:
        return None, None
    v = []
    for r in rows:
        x, y, n, o, c, d, h, u, l = [
            r[t] for t in "sales prior ni old cfo capex debt assets liabs".split()
        ]
        if mode in ("partial", "strict"):
            if None not in (r["group"], r["oldgroup"]):
                n, o = r["group"], r["oldgroup"]
            elif mode == "strict":
                return None, None
        if mode == "debt" and r["pair"] is not None:
            h = r["pair"]
        if None in (x, y, n, o, c, d, h, u, l) or min(x, y, o, l) <= 0 or min(h, u) < 0:
            return None, None
        v.append(
            [
                100 * (x - y) / y,
                100 * (n - o) / o,
                100 * n / x,
                100 * (c - abs(d)) / x,
                100 * h / x,
                u / l,
                100 * n / x - 100 * o / y,
            ]
        )
    points = []
    for j, (w, s) in enumerate(
        [(12, 20), (10, 30), (10, 20), (5, 15), (2, -30), (1, 0.8), (5, 5)]
    ):
        z = diff([row[j] for row in v])
        points.append(round(min(w, max(0, w / 2 + w / 2 * z / s)), 1))
    score = round(round(sum(points), 1) * 100 / 45, 1)
    return (
        "negative" if score < 35 else "neutral" if score < 65 else "positive"
    ), score


def check():
    pool = {}
    for r in table("inputs.csv"):
        for k in list(r)[10:-2]:
            r[k] = num(r[k])
        pool[r["year"], r["cik"]] = r
    prior = {
        (r["year"], r["cik"]): r
        for f in ["known-predictions", "forward", "forwardMix", "forwardExt"]
        for r in table("../cycle-10/" + f + ".csv")
    }
    scores = {(r["year"], r["cik"]): r for r in table("scores.csv")}
    choices = {(r["year"], r["cik"]): r for r in table("selection.csv")}
    sims = {(r["year"], *sorted((r["a"], r["b"]))): r for r in table("similarity.csv")}
    all_pools = collections.defaultdict(set)
    for (y, k), r in pool.items():
        all_pools[y, r["sic"]].add(k)
    for (y, k), r in choices.items():
        g = all_pools[y, r["sic"]] - {k}
        for method in [
            "peer",
            "customer",
            "business",
            "geography",
            "recurring",
            "two",
            "three",
            "five",
            "capital",
            "lagSales",
            "size",
        ]:
            n = {"two": 2, "three": 3, "five": 5}.get(
                method, len(r["original"].split())
            )
            distances = []
            for p in g:
                a = pool[y, k]
                b = pool[y, p]
                secondary = abs(math.log(b["sales"] / a["sales"]))
                if method in {"two", "three", "five", "size"}:
                    z = secondary
                elif method == "lagSales":
                    z = abs(math.log(b["prior"] / a["prior"]))
                elif method == "capital":
                    if any(
                        v["ppe"] is None or v["ppe"] < 0 or (v["priorAssets"] or 0) <= 0
                        for v in [a, b]
                    ):
                        continue
                    z = abs(a["ppe"] / a["priorAssets"] - b["ppe"] / b["priorAssets"])
                else:
                    s = sims.get((y, *sorted((k, p))), {}).get(method)
                    if not s:
                        continue
                    z = -float(s)
                distances.append((z, secondary, p))
            proposed = (
                [item[-1] for item in sorted(distances)[:n]]
                if len(distances) >= n
                else []
            )
            assert proposed == r[method].split(), (y, k, method)
    out = {
        (m, r["year"], r["cik"]): r[field]
        for phase in ["early", "final"]
        for m, n, field in [("annual", 7, "annual"), ("q1", 8, "actual")]
        for r in table(f"../cycle-{n}/{phase}-grades.csv")
    }
    replay = {(r["mode"], r["year"], r["cik"]): r for r in table("replay.csv")}
    assert len(out) == len(replay) == 3360
    tests = 0
    deletions = collections.Counter()
    for r in table("calls.csv"):
        mode, y, k = r["mode"], r["year"], r["cik"]
        ann = mode == "annual"
        if mode != "open":
            a = replay[mode, y, k]
            assert a["actual"] == out[mode, y, k] and r.items() <= a.items()
        signed = prior[y, k]
        for t in [
            "peers",
            "v6",
            "third",
            "nine",
            "growth",
            "margin",
            "both",
            "neutral",
            "persistence",
            "accel",
        ]:
            assert signed[t] == r[t], (k, t)
        peers = r["peers"].split()
        base = r["v6" if ann else "third"]
        get = lambda keys: [pool[y, j] for j in [k, *keys]]
        rows = get(peers)
        assert all(q["sic"] == r["sic"] for q in rows)
        assert [a["a"] for a in rows] == signed["annual_accessions"].split() and [
            a["q"] for a in rows
        ] == signed["interim_accessions"].split()

        def pred(group, norm="base"):
            if ann:
                return v6(group, norm)[0]
            return call(group, norm, "qs", "qp", "qn", "qg")

        assert pred(rows) == base
        if ann or (mode == "open" and r["v6"]):
            for opt, field in [("base", "original"), ("partial", "normalized")]:
                assert v6(rows, opt)[1] == num(scores[y, k][field])
            assert v6(rows, "base")[1] == float(signed["v6_score"])
        methods = {"normalized": pred(rows, "partial"), "strict": pred(rows, "strict")}
        if ann:
            methods["debtBasis"] = pred(rows, "debt")
        if not ann:
            methods["continuing"] = call(rows, "partial", "qs", "qp", "qn", "cont")
        for mid in list(choices[y, k])[5:]:
            proposed = choices[y, k][mid].split()
            methods[mid] = pred(get(proposed))
        methods["combined"] = pred(get(choices[y, k]["peer"].split()), "partial")
        tier = int(base == r["nine"]) + int(base == r["persistence"])
        floor = all(min(x["qs"], x["qp"], x["sales"], x["prior"]) >= 1e6 for x in rows)
        explicit = all(
            x["qg"] is not None if not ann else None not in (x["group"], x["oldgroup"])
            for x in rows
        )
        cfo = all(
            None not in ((x["cfo"], x["ni"]) if ann else (x["cash9"], x["earn9"]))
            for x in rows
        )
        flags = signed["risks"].split()
        bridge = not set(flags) & {"sales_bridge", "missing_half"}
        quality = sum([floor, bridge, explicit, cfo])
        assert (int(r["tier"]), int(r["quality"])) == (tier, quality)
        stable = all(
            pred([rows[0], *others]) == base
            for others in itertools.combinations(rows[1:], len(rows) - 2)
        )
        methods["stable"] = base if stable else None
        methods["agree"] = base if tier == 2 else None
        if len(peers) == 3 and mode == "q1":
            deletions[stable, int(y) >= 2020] += 1
        for t, x in methods.items():
            assert (r[t] or None) == x, (mode, y, k, t, x, r[t])
            tests += 1
    print(
        "US original outcomes",
        len(replay),
        "numeric scores",
        len(scores),
        "variant cells",
        tests,
        "Q1 three-peer deletion",
        deletions,
    )


if __name__ == "__main__":
    check()
    audit_inputs()
