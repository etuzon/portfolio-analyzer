"""A separate oracle with exact rational numbers. Never fills a missing source."""

from audit import *
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
import sys

limits = {
    "acceleration": F(1),
    "operating": F(1, 2),
    "net": F(1, 2),
    "cash": F(1),
    "interest": F(1, 4),
    "liquidity": F(1, 10),
}
labels = (*limits, "deterioration")


def classes(k):
    return ["other", "adverse"] if k == "deterioration" else ["flat", "down", "up"]


def direction(x, c):
    return "flat" if abs(x) <= c + F(1, 10**10) else "up" if x > 0 else "down"


def need(condition):
    if not condition:
        raise ValueError


def evaluate(a, b):
    need(a["period"] == b["period"] and int(a["year"]) == int(b["year"]) + 1)

    def val(t, k):
        need(not t["problem"])
        return F(t[k])

    def single(k):
        if k == "liquidity":

            def ratio(t):
                x, y = val(t, "assets"), val(t, "liabs")
                need(x >= 0 and y > 0)
                return x / y

            return ratio(a) - ratio(b), 1
        d = "ytd" if k in ("cash", "interest") else "sales"
        s, p = val(a, d), val(a, "prev_" + d)
        need(s > 0 and p > 0)
        keys = [d] + ([k] if k != "acceleration" else [])
        points = [(a, d), (a, "prev_" + d)]
        verified = True
        for field in keys:
            if b["problem"] or not b.get(field):
                verified = False
            else:
                need(val(b, field) == val(a, "prev_" + field))
                if field == d:
                    points.append((b, d))
        if k == "acceleration":
            prior = val(b, "prev_sales")
            need(verified and prior > 0)
            points.append((b, "prev_sales"))
            change = 100 * (s * prior - p * p) / (p * prior)
        else:
            x, y = val(a, k), val(a, "prev_" + k)
            need(k != "interest" or min(x, y) >= 0)
            change = 100 * (x * p - y * s) / (s * p)
            if k == "interest":
                change = -change
        need(set.intersection(*(set(r[key + "_tags"].split()) for r, key in points)))
        return change, int(verified)

    results = {}
    for k, edge in limits.items():
        try:
            diff, v = single(k)
            results[k] = direction(diff, edge), float(diff), v
        except (ValueError, KeyError):
            results[k] = ("", None, 0)
    triad = [results[k] for k in ("operating", "cash", "acceleration")]
    n = sum(k[0] == "down" for k in triad)
    results["deterioration"] = (
        (("adverse" if n >= 2 else "other"), n, int(all(k[2] for k in triad)))
        if all(k[0] for k in triad)
        else ("", None, 0)
    )
    return results


def check():
    sources = index("amounts.csv", "sample", "cik", "period", "year")
    pop = index("population.csv", "year", "cik")

    @lru_cache(None)
    def value(s, c, p, y):
        a, b = [sources[s, c, p, str(i)] for i in (y, y - 1)]
        return evaluate(a, b), a

    counters = Counter()
    training = index("training.csv", "horizon", "indicator", "level")
    for name in ("early", "history", "forward"):
        rr = index(name + ".csv", "year", "cik", "horizon", "indicator")
        expected = {
            (y, c, h, k)
            for y, c in pop
            if ("early" if y < "2019" else "forward" if y == "2026" else "history")
            == name
            for h, k in product(("q1", "fy"), labels)
            if (h, y) != ("fy", "2025")
        }
        assert set(rr) == expected
        if name == "history":
            sealed = index("hindcasts.csv", "year", "cik", "horizon", "indicator")
            assert set(sealed) == set(rr)
            assert all(
                not col.startswith("actual") for col in next(iter(sealed.values()))
            )
        if name == "forward":
            assert all(not col.startswith("actual") for col in next(iter(rr.values())))
        for key, r in rr.items():
            y, c, h, k = key
            u = pop[y, c]
            s = u["sample"]
            fy = h == "fy"
            t = "FY" if fy else "Q1"
            year = int(y)
            if name == "history":
                same(r, **sealed[key])
            values = {"call": ("Q3", year, "")}
            if name != "forward":
                values["actual"] = (t, year + 1, "actual_")
            if name != "early":
                values["season"] = (t, year - fy, "season_")
                comb = (
                    {"negative": "adverse"}.get(u["third"], "other")
                    if k == "deterioration"
                    else {"positive": "up", "negative": "down", "neutral": "flat"}[
                        u["third"]
                    ]
                )
                same(
                    r,
                    flat=classes(k)[0],
                    combined=comb,
                    mode=training[h, k, "all"]["mode"],
                    cohort=u["cohort"],
                    peers=u["peers"],
                    sic=u["sic"],
                    name=u["name"],
                    recorded=f"{13 if name == 'forward' else 12}/12/{y}",
                    open=f"01/0{1 if fy else 4}/{year + 1 + fy}",
                    deadline=f"30/06/{year + 1 + fy}",
                )
            for field, (period, obs, pre) in values.items():
                comps, a = value(s, c, period, obs)
                label, delta, v = comps[k]
                assert (a["cut"] > y + "-12-12") == (field == "actual")
                assert bool(label) != bool(r[pre + "reason"])
                same(r, **{field: label})
                if name != "early":
                    same(
                        r,
                        **{
                            pre + "change": delta,
                            pre + "corroborated": v,
                            pre + "source": a["url"],
                        },
                    )
                counters["measures"] += 1
        if name == "early":
            for (h, k, l), r in training.items():
                usable = [
                    t
                    for t in rr.values()
                    if (t["horizon"], t["indicator"]) == (h, k) and t["actual"]
                ]
                obs = Counter(t["actual"] for t in usable)
                paired = [t for t in usable if t["call"] and l in ("all", t["call"])]
                mode = max(classes(k), key=obs.__getitem__) if usable else ""
                same(
                    r,
                    n=len(paired),
                    mode=mode,
                    observed=len(usable) if l == "all" else obs[l],
                    hits=sum(t["actual"] == t["call"] for t in paired),
                )
        print(name, len(rr), "issued", sum(bool(r["call"]) for r in rr.values()))
    print("Independent rational calls, benchmarks and outcomes", counters["measures"])


def controls():
    # Test only the published synthetic inputs here. Evaluate them using rational arithmetic.
    sys.path.insert(0, str(here))
    from oracle13 import scenarios
    from change13 import calculate

    by = Counter()
    unique = set()
    trace = sha256()
    for regime, fault, j, pair, claims, changes in scenarios():
        buf = json.dumps(pair, sort_keys=True).encode()
        trace.update(buf)
        unique.add(digest(buf))
        by[regime, fault] += 1
        if fault == "period":
            for fn in [lambda: evaluate(*pair), lambda: calculate(pair)]:
                try:
                    fn()
                except ValueError:
                    continue
                raise AssertionError("Bad period")
            continue
        got = calculate(pair)
        for i, (k, (label, num, v)) in enumerate(evaluate(*pair).items()):
            assert claims[i] == label == got[k][0]
            assert v == got[k][3]
            assert num == (float(got[k][1]) if got[k][1] else None)
    for r in rows("simulation.csv"):
        same(r, n=by[r["regime"], r["fault"]], passed=by[r["regime"], r["fault"]])
    same(
        rows("control_counts.csv")[0],
        attempted=sum(by.values()),
        distinct=len(unique),
        digest=trace.hexdigest(),
    )
    from change13 import classify

    for edge in limits.values():
        t = Decimal(str(float(edge)))
        for sign, x in product(
            (-1, 1), ("0", "0.0000000001", "0.00000000010001", "-0.0000000001")
        ):
            z = sign * (t + Decimal(x))
            assert classify(z, t) == direction(F(z), edge)
    print(
        "Controls",
        sum(by.values()),
        "distinct pairs",
        len(unique),
        "boundary probes",
        len(limits) * 8,
    )


if __name__ == "__main__":
    check()
    controls()
