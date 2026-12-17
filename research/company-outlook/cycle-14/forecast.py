"""Operate only on the input projection and the calibration set. Write pre-grade calls."""

from decimal import Decimal as D
from statistics import median, mean
from files14 import PREV, read, save, lock, verify
from factors import KEYS, direction, sign
import sys

sys.path.insert(0, str(PREV))
from change13 import calculate

RECODE = {"negative": "down", "neutral": "flat", "positive": "up", "": ""}
FLIP = {"up": "down", "down": "up", "flat": "flat", "": ""}


def joint(r):
    return {k: RECODE[r[k]] for k in ("third", "v6", "persistence", "nine")} | {
        "neutral": "flat"
    }


def base(r):
    return {k: r[k] for k in ("year", "cik", "sic", "peers")}


INV = "finished raw wip inventory finished_net mix".split()


def clip(x):
    return min(D(20), max(-D(20), D(x)))


def fit(pairs):
    if len(pairs) < 30:
        return "", ""
    xx, yy = zip(*pairs)
    mx, my = mean(xx), mean(yy)
    ss = sum((x - mx) ** 2 for x in xx)
    if not ss:
        return "", ""
    beta = sum((x - mx) * (y - my) for x, y in pairs) / ss
    return my - beta * mx, beta


def train(book):
    # No post-2018 origin can enter fitting, including any earlier issuer's later labels.
    data = [
        r
        for r in read(PREV / "population.csv")
        if r["sample"] == "exposed" and int(r["year"]) <= 2018
    ]
    statements = {
        (int(r["year"]), r["cik"], r["period"]): r
        for r in read(PREV / "amounts.csv")
        if r["sample"] == "exposed" and int(r["year"]) <= 2019
    }
    samples = []
    models = []
    for h, t in [("q1", "Q1"), ("fy", "FY")]:
        for s in data:
            y, c = int(s["year"]), s["cik"]
            u, v = [statements[y + j, c, t] for j in (1, 0)]
            assert u["cut"] < "2020-12-12"
            a, num, problem, _ = calculate([u, v])["operating"]
            samples.append(
                dict(horizon=h, year=str(y), cik=c, actual=a, delta=num, reason=problem)
            )
        for k in KEYS:
            pairs = [
                (clip(book[r["year"], r["cik"]][k]), clip(r["delta"]))
                for r in samples
                if r["horizon"] == h and r["delta"] and book[r["year"], r["cik"]][k]
            ]
            intercept, slope = fit(pairs)
            models.append(
                dict(
                    horizon=h,
                    method=k,
                    n=len(pairs),
                    constant=mean(y for _, y in pairs) if pairs else "",
                    intercept=intercept,
                    slope=slope,
                )
            )
    assert len(samples) == 1418
    save("training.csv", samples)
    save("models.csv", models)
    return {(r["horizon"], r["method"]): r for r in models}


def run():
    verify("protocol")
    book = {(r["year"], r["cik"]): r for r in read("factors.csv")}
    models = train(book)
    controls = {
        (r["year"], r["cik"], r["horizon"]): r
        for r in read(PREV / "hindcasts.csv")
        if r["indicator"] == "operating"
    }
    relative = []
    own = []
    for r in read("roster.csv"):
        y, c = r["year"], r["cik"]
        if int(y) < 2020:
            continue
        assert y <= "2025"
        z = book[y, c]
        peers = [book[y, b] for b in r["peers"].split()]
        for h in ["q1", "year", "future"]:
            if y == "2025" and h == "future":
                continue
            out = dict(horizon=h, **base(r), **joint(r))
            for k in ["smooth", "latest"]:
                vals = [j[k] for j in [z, *peers]]
                out[k] = (
                    direction(
                        D(r["sales_spread"]),
                        D(vals[0]) - median([D(w) for w in vals[1:]]),
                    )
                    if all(vals)
                    else ""
                )
            for k in INV:
                s = sign(D(z[k])) if z[k] else ""
                out[k] = (
                    (
                        "flat"
                        if s != "flat" and FLIP[s] == out["third"]
                        else out["third"]
                    )
                    if s
                    else ""
                )
                out[k + "_pass"] = out[k] or out["third"]
            relative.append(out)
        for h in ["q1", "fy"]:
            if y == "2025" and h == "fy":
                continue
            u = controls[y, c, h]
            out = dict(
                horizon=h,
                **base(r),
                q3=u["call"],
                season=u["season"],
                reverse=FLIP[u["season"]],
                flat="flat",
                mode=u["mode"],
            )
            for k in KEYS:
                out[k] = sign(D(z[k])) if z[k] else ""
                m = models[h, k]
                pred = (
                    m["intercept"] + m["slope"] * clip(z[k])
                    if z[k] and m["slope"] != ""
                    else ""
                )
                out["est_" + k] = pred
            own.append(out)
    assert len(relative) == 2481 and len(own) == 1631
    save("peer_calls.csv", relative)
    save("own_calls.csv", own)
    lock(
        "calls",
        [
            "protocol.sha256",
            "files14.py",
            "extract.py",
            "facts.csv",
            "factors.py",
            "roster.csv",
            "factors.csv",
            "withheld.csv",
            "forecast.py",
            "training.csv",
            "models.csv",
            "peer_calls.csv",
            "own_calls.csv",
        ],
    )


if __name__ == "__main__":
    run()
