"""Independent read-only reconstruction using rational arithmetic on frozen SEC source rows."""

from collections import Counter, defaultdict
from datetime import date, datetime
from fractions import Fraction as R
from functools import lru_cache
from statistics import mean

from archive import HERE, check, records

BANDS = {
    "acceleration": R(1), "operating": R(1, 2), "net": R(1, 2), "cash": R(1),
    "interest": R(1, 4), "liquidity": R(1, 10),
}
THREE = ("flat", "down", "up")
TWO = ("other", "adverse")
REV = dict(up="down", down="up", adverse="other", other="adverse", flat="flat")
SOURCES = {}


def get(name):
    return records(HERE.parent / (name + ".csv"))


def scalar(raw):
    return None if raw in (None, "", "conflict") else R(raw)


def classify(v, i):
    tol = R(1, 10**10) + BANDS[i]
    return "flat" if abs(v) <= tol else "up" if v > 0 else "down"


def near(actual, expected, details, tolerance=R(1, 10**12)):
    if expected is None:
        check(actual == "", (details, actual, expected))
    else:
        check(actual != "" and abs(R(actual) - expected) <= tolerance * max(1, abs(expected)),
              (details, actual, expected))


def read_dates():
    for r in get("amounts"):
        fp, y = r["period"], int(r["year"])
        key = (r["sample"], r["cik"], y, fp)
        check(key not in SOURCES, "repeated source")
        SOURCES[key] = r
        if r["problem"]:
            continue
        mm = {"Q1": 3, "Q3": 9, "FY": 12}[fp]
        end = date(y, mm, 30 if mm == 9 else 31)
        deadline = date(y, 12, 12) if mm == 9 else date(y + (mm == 12), 6, 30)
        check((end.isoformat(), deadline.isoformat(), "10-K" if mm == 12 else "10-Q")
              == (r["end"], r["cut"], r["form"]), key)
        check(end < date.fromisoformat(r["filed"]) <= deadline
              and end < datetime.fromisoformat(r["accepted"]).date() <= deadline, key)
        check(r["url"].startswith("https://www.sec.gov/Archives/edgar/data/" + str(int(r["cik"])) + "/"
                                  + r["acc"].replace("-", "") + "/"), key)


def change(new, old, i):
    if new["problem"]:
        return None, False
    if i == "liquidity":
        if old["problem"]:
            return None, False
        a, b, x, y = [scalar(r[t]) for r in (new, old) for t in ("assets", "liabs")]
        if None in (a, b, x, y) or min(a, x) < 0 or min(b, y) <= 0:
            return None, False
        return (a * y - b * x) / (b * y), True

    sales = "ytd" if i in ("cash", "interest") else "sales"
    a, b = scalar(new[sales]), scalar(new["prev_" + sales])
    labels = set(new[sales + "_tags"].split()) & set(new["prev_" + sales + "_tags"].split())
    if not a or not b or min(a, b) <= 0 or not labels:
        return None, False
    prior = old if not old["problem"] else {}
    exists = prior.get(sales) not in (None, "")
    if exists and (b != scalar(prior[sales]) or not labels.intersection(prior[sales + "_tags"].split())):
        return None, False
    if i == "acceleration":
        base = scalar(prior.get("prev_sales"))
        if not exists or not base or base <= 0 or not labels.intersection(
            prior["sales_tags"].split()).intersection(prior["prev_sales_tags"].split()):
            return None, False
        return 100 * (a * base - b**2) / (b * base), True
    now, then = scalar(new[i]), scalar(new["prev_" + i])
    if None in (now, then) or (i == "interest" and min(now, then) < 0):
        return None, False
    prior_present = prior.get(i) not in ("", None)
    if prior_present and scalar(prior[i]) != then:
        return None, False
    sign = -1 if i == "interest" else 1
    return sign * 100 * (now * b - then * a) / (a * b), exists and prior_present


@lru_cache(None)
def independent(sample, k, y, fp, i):
    if i == "deterioration":
        parts = [independent(sample, k, y, fp, a) for a in ("acceleration", "operating", "cash")]
        if any(not t[0] for t in parts):
            return "", None, False
        severity = sum(t[0] == "down" for t in parts)
        return ("adverse" if severity >= 2 else "other"), severity, all(t[2] for t in parts)
    v, verified = change(SOURCES[sample, k, y, fp], SOURCES[sample, k, y - 1, fp], i)
    return "" if v is None else classify(v, i), v, verified


def validate(rows, roster, modes):
    keys = set()
    for r in rows:
        k, y, h, i = r["cik"], int(r["year"]), r["horizon"], r["indicator"]
        fk = k, y, h, i
        check(fk not in keys, fk)
        keys.add(fk)
        p = roster[k, y]
        sample = p["sample"]
        fp = "Q1" if h == "q1" else "FY"
        checks = [("call", "", "Q3", y)]
        if "actual" in r:
            check(sample == "exposed" and y <= (2025 if h == "q1" else 2024), fk)
            checks.append(("actual", "actual_", fp, y + 1))
        if "season" in r:
            checks.append(("season", "season_", fp, y - (h == "fy")))
            mapped = dict(positive="up", negative="down", neutral="flat")[p["third"]]
            if i == "deterioration":
                mapped = "adverse" if mapped == "down" else "other"
            check((r["combined"], r["mode"], r["flat"], r["peers"]) ==
                  (mapped, modes[h, i], "other" if i == "deterioration" else "flat", p["peers"]), fk)
            check(r["recorded"] == date(y, 12, 13 if y == 2026 else 12).strftime("%d/%m/%Y"), fk)
            check(r["open"] == ("01/04/" + str(y + 1) if h == "q1" else "01/01/" + str(y + 2))
                  and r["deadline"] == "30/06/" + str(y + 1 + (h == "fy")), fk)
        for field, prefix, period, yr in checks:
            val, x, ok = independent(sample, k, yr, period, i)
            check(r[field] == val and bool(val) != bool(r[prefix + "reason"]), (fk, field, val, r[field]))
            if "season" in r:
                near(r[prefix + "change"], x, fk, R(1, 10**19))
                check(int(r[prefix + "corroborated"]) == ok, (fk, field))
                check(r[prefix + "source"] == SOURCES[sample, k, yr, period]["url"], fk)
    return len(keys)


def ratio(x, y):
    return R(x, y) if y else None


def verify_summary(rows, field, totals, prefix=""):
    count = Counter((r["actual"], r[field]) for r in rows)
    labels = TWO if totals["indicator"] == "deterioration" else THREE
    tp, recall, f1 = 0, [], []
    for label in labels:
        u = sum(n for (a, b), n in count.items() if a == label)
        v = sum(n for (a, b), n in count.items() if b == label)
        tp += count[label, label]
        recall.append(ratio(count[label, label], u))
        f1.append(ratio(2 * count[label, label], u + v))
    for key, x in [
        ("hits", tp), ("accuracy", ratio(tp, len(rows))),
        ("severe", None if labels == TWO else count["up", "down"] + count["down", "up"]),
        ("balanced", None if None in recall else mean(recall)),
        ("macro_f1", None if None in f1 else mean(f1)),
    ]:
        near(totals[prefix + key], x, (field, key, totals["indicator"]))


def metric(block, m):
    key = m["control"]
    issued = [r for r in block if r["call"]]
    paired = [r for r in issued if r[key]]
    shown = [r for r in paired if r["actual"]]
    unknown = sum(not r["actual"] and r["call"] != r[key] for r in paired)
    wins = sum(r["actual"] == r["call"] != r[key] for r in shown)
    losses = sum(r["actual"] == r[key] != r["call"] for r in shown)
    for name, value in [
        ("attempted", len(block)), ("issued", len(issued)),
        ("control_issued", sum(bool(r[key]) for r in block)),
        ("paired", len(paired)), ("graded", len(shown)), ("unknown_disagreements", unknown),
        ("wins", wins), ("losses", losses), ("gain", ratio(wins - losses, len(shown))),
        ("worst_gain", ratio(wins - losses - unknown, len(paired))),
        ("best_gain", ratio(wins - losses + unknown, len(paired))),
    ]:
        near(m[name], value, (m["indicator"], m["control"], name))
    verify_summary(shown, "call", m)
    verify_summary(shown, key, m, "control_")


def calibration(rows, m, rates):
    cases = [r for r in rows if r["call"] and r["actual"] and rates[r["call"]] is not None]
    check(len(cases) == int(m["n"]), "calibration count")
    if not cases:
        check(all(m[t] == "" for t in ("brier", "constant_brier", "ece", "constant_gap")), m)
        return
    exact = [(r["call"], int(r["call"] == r["actual"])) for r in cases]
    labels = {k for k, _ in exact}
    by = {k: mean(R(hit) for t, hit in exact if t == k) for k in labels}
    for key, val in [
        ("brier", mean((rates[k] - h) ** 2 for k, h in exact)),
        ("constant_brier", mean((rates["all"] - h) ** 2 for _, h in exact)),
        ("ece", mean(abs(by[k] - rates[k]) for k, _ in exact)),
        ("constant_gap", abs(mean(R(h) for _, h in exact) - rates["all"])),
    ]:
        near(m[key], val, (m["indicator"], key))


def split_and_costs(groups):
    # Verify the separate, peer-relative experiment directly against Cycle 8.
    mapping = {"neutral": "flat", "positive": "up", "negative": "down"}
    raw = records(HERE.parents[1] / "cycle-8/final-grades.csv")
    old = records(HERE.parents[1] / "cycle-8/early-grades.csv")
    for m in get("split"):
        i = m["indicator"]

        def code(r, stem):
            g = classify(R(r[stem + "_growth"]), "acceleration")
            profit = classify(R(r[stem + "_margin"]), "net")
            joint = g if g == profit else "flat"
            check(mapping[r[stem]] == joint, r["cik"])
            return {"relative_sales": g, "relative_margin": profit, "joint": joint}[i]

        count = Counter(code(r, "actual") for r in old if r["actual"] and int(r["year"]) < 2019)
        mode = max(THREE, key=count.__getitem__)
        eligible = [r for r in raw if r["actual"]]
        check(len(eligible) == int(m["n"]) and mode == m["mode"], i)
        actual = [code(r, "actual") for r in eligible]
        check(actual.count(mode) == int(m["mode_hits"]), i)
        for prefix, forecast in [("", [code(r, "third") for r in eligible]),
                                 ("proxy_", [mapping[r["third"]] for r in eligible])]:
            pairs = Counter(zip(actual, forecast))
            hit = {x: pairs[x, x] for x in THREE}
            near(m[prefix + "hits"], sum(hit.values()), i)
            near(m[prefix + "balanced"], mean(R(hit[x], actual.count(x)) for x in THREE), i)
            near(m[prefix + "severe"], pairs["up", "down"] + pairs["down", "up"], i)
    for m in get("costs"):
        i = m["indicator"]
        block = groups[m["horizon"], i]
        cases = [r for r in block if r["season"] and r["actual"] and r["call"]
                 and m["origin"] in ("all", r["year"])]
        outcomes = [(r[m["method"]], r["actual"]) for r in cases]
        hits = sum(a == b for a, b in outcomes)
        err = len(outcomes) - hits
        check((len(outcomes), hits, err) == tuple(int(m[k]) for k in ("n", "hits", "errors")), i)
        if i != "deterioration":
            severe = sum(a != "flat" and b != "flat" and a != b for a, b in outcomes)
            for weight in (2, 3):
                check(int(m[f"error_cost_{weight}"]) == err + (weight - 1) * severe, (i, weight))
    print("split and costs", len(get("split")), len(get("costs")))


def main():
    SOURCES.clear()
    independent.cache_clear()
    read_dates()
    roster = {(r["cik"], int(r["year"])): r for r in get("population")}
    early, known, later = [get(k) for k in ("early", "history", "forward")]
    check(validate(early, roster, {}) == 9926, "early")
    rates, modes = defaultdict(dict), {}
    for t in get("training"):
        h, i, level = t["horizon"], t["indicator"], t["level"]
        cohort = [r for r in early if r["horizon"] == h and r["indicator"] == i and r["actual"]]
        labels = TWO if i == "deterioration" else THREE
        counts = Counter(r["actual"] for r in cohort)
        mode = max(labels, key=counts.__getitem__) if counts else ""
        check(t["mode"] == mode, t)
        modes[h, i] = mode
        data = [r for r in cohort if r["call"] and level in ("all", r["call"])]
        hits = sum(r["actual"] == r["call"] for r in data)
        check(len(data) == int(t["n"]) and hits == int(t["hits"]), t)
        rates[h, i][level] = ratio(hits, len(data))
    check(validate(known, roster, modes) == 11417, "history")
    check(validate(later, roster, modes) == 2534, "forward")
    print(len(SOURCES), "inputs", len(early), "early rows", len(known), "historical rows",
          len(later), "pending rows with", sum(bool(r["call"]) for r in later), "issued")
    groups = defaultdict(list)
    for r in known:
        groups[r["horizon"], r["indicator"]].append(dict(r, reverse=REV.get(r["season"], "")))
    for f in ("metrics", "strict", "reversal", "common", "calibration"):
        results = get(f)
        for m in results:
            key = m["horizon"], m["indicator"]
            cases = groups[key]
            if f == "calibration":
                calibration(cases, m, rates[key])
            elif f == "common":
                complete = [r for r in cases if r["actual"] and r["call"] and r["season"]
                            and r["combined"] and (m["with_mode"] == "0" or r["mode"])]
                check(len(complete) == int(m["n"]), key)
                verify_summary(complete, m["method"], m)
            else:
                if f == "strict":
                    cases = [r for r in cases if all(r[s + "corroborated"] == "1" for s in ("", "season_", "actual_"))]
                metric(cases, m)
        print(f, len(results))
    split_and_costs(groups)
    for h, i in [("q1", "deterioration"), ("fy", "deterioration")]:
        for key in ("call", "season", "combined", "reverse"):
            pairs = [r for r in groups[h, i] if r["actual"] and r["call"] and r["season"]]
            print(h, i, key, Counter((r["actual"], r[key]) for r in pairs))


if __name__ == "__main__":
    main()
