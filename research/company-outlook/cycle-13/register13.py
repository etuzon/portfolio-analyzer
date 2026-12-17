"""Dated forecast calculation, trained constants and immutable supplemental predictions."""

import json
import subprocess
from collections import Counter

from change13 import INDICATORS
from files13 import D, lock, read, save, verify

HORIZONS = ("q1", "fy")


def assert_hash():
    for label in ("protocol", "inputs"):
        verify(label)
    assert len(read("population.csv")) == 1740


def codes(i):
    return ("other", "adverse") if i == "deterioration" else ("flat", "down", "up")


def isolated(arr):
    args = [
        "bwrap",
        "--clearenv",
        "--unshare-all",
        "--die-with-parent",
        "--ro-bind",
        "/usr",
        "/usr",
        "--symlink",
        "usr/lib",
        "/lib",
        "--symlink",
        "usr/lib64",
        "/lib64",
        "--ro-bind",
        str(D / "change13.py"),
        "/change.py",
        "--",
        "/usr/bin/python3",
        "-I",
        "-B",
        "-S",
    ]
    probe = 'import os,socket;assert set(os.listdir("/"))=={"change.py","usr","lib","lib64"};assert not os.path.exists("/proc");assert socket.if_nameindex() in ([],[(1,"lo")])'
    subprocess.run(args + ["-c", probe], check=True)
    return json.loads(
        subprocess.check_output(
            args + ["/change.py"], input=json.dumps(arr, allow_nan=False).encode()
        )
    )


def amounts():
    return {(r["sample"], r["cik"], r["period"], int(r["year"])): r for r in read("amounts.csv")}


def build(book, items, role):
    pairs = []
    for u, h in items:
        year = int(u["year"])
        t = "Q3" if role == "lead" else "Q1" if h == "q1" else "FY"
        y = year + 1 if role == "actual" else year - int(t == "FY")
        pair = [book[u["sample"], u["cik"], t, y - j] for j in (0, 1)]
        if role == "actual":
            if u["sample"] != "exposed":
                raise ValueError("Future work prohibited")
            assert pair[0]["end"] > f"{year}-12-12"
        else:
            assert all(
                a["cut"] <= f"{year}-12-12" and (a["problem"] or a["filed"] <= a["cut"])
                for a in pair
            )
            if role == "lead":
                assert pair[0]["acc"] == u["q3"] or pair[0]["problem"]
        pairs.append(
            [
                {
                    k: v
                    for k, v in x.items()
                    if k
                    not in [
                        "sample",
                        "cik",
                        "acc",
                        "form",
                        "filed",
                        "accepted",
                        "end",
                        "cut",
                        "url",
                    ]
                }
                for x in pair
            ]
        )
    return isolated(pairs)


def attempts(stage):
    for u in read("population.csv"):
        y = int(u["year"])
        if ("pending" if y == 2026 else "early" if y <= 2018 else "later") != stage:
            continue
        for h in HORIZONS:
            if y == 2025 and h == "fy":
                continue
            yield u, h


def register(book):
    verify("train")
    train = read("training.csv")
    modal = {(r["horizon"], r["indicator"]): r["mode"] for r in train}
    for stage in ("pending", "later"):
        rows = []
        jobs = list(attempts(stage))
        x = build(book, jobs, "lead")
        z = build(book, jobs, "season")
        for (u, h), a, b in zip(jobs, x, z, strict=True):
            y = int(u["year"])
            c = u["cik"]
            sample = u["sample"]
            url = book[sample, c, "Q3", y]["url"]
            prev = book[sample, c, "Q1" if h == "q1" else "FY", y - int(h == "fy")]["url"]
            for i in INDICATORS:
                proxy = {"positive": "up", "neutral": "flat", "negative": "down"}[u["third"]]
                if i == "deterioration":
                    proxy = "adverse" if proxy == "down" else "other"
                first, delta, reason, ok = a[i]
                old, season, problem, match = b[i]
                row = dict(
                    horizon=h,
                    year=y,
                    cik=c,
                    name=u["name"],
                    sic=u["sic"],
                    indicator=i,
                    call=first,
                    season=old,
                    flat=codes(i)[0],
                    mode=modal[h, i],
                    combined=proxy,
                    change=delta,
                    season_change=season,
                    reason=reason,
                    season_reason=problem,
                    source=url,
                    season_source=prev,
                    cohort=u["cohort"],
                    recorded=f"{'13' if stage == 'pending' else '12'}/12/{y}",
                    open=f"01/04/{y + 1}" if h == "q1" else f"01/01/{y + 2}",
                    deadline=f"30/06/{y + 1 + int(h == 'fy')}",
                    corroborated=ok,
                    season_corroborated=match,
                    peers=u["peers"],
                )
                rows.append(row)
        assert len(rows) == (2534 if stage == "pending" else 11417)
        name = "forward" if stage == "pending" else "hindcasts"
        save(name + ".csv", rows)
        lock(name, ["train.sha256", name + ".csv"])
        print(name, len(rows), Counter(r["indicator"] for r in rows if r["call"]))


def train(book):
    jobs = list(attempts("early"))
    early = build(book, jobs, "lead")
    actual = build(book, jobs, "actual")
    evidence = []
    for (u, h), x, o in zip(jobs, early, actual, strict=True):
        for i in INDICATORS:
            evidence.append(
                dict(
                    horizon=h,
                    year=u["year"],
                    cik=u["cik"],
                    indicator=i,
                    call=x[i][0],
                    actual=o[i][0],
                    reason=x[i][2],
                    actual_reason=o[i][2],
                )
            )
    save("early.csv", evidence)
    results = []
    for h in HORIZONS:
        for i in INDICATORS:
            rr = [r for r in evidence if r["indicator"] == i and r["horizon"] == h and r["actual"]]
            counts = Counter(r["actual"] for r in rr)
            chosen = max(codes(i), key=lambda code: counts[code])
            if not counts:
                chosen = ""  # no early outcomes for this exact concept
            for c in ("all", *codes(i)):
                q = [r for r in rr if r["call"] and c in ("all", r["call"])]
                results.append(
                    dict(
                        horizon=h,
                        indicator=i,
                        mode=chosen,
                        observed=len(rr) if c == "all" else counts[c],
                        level=c,
                        n=len(q),
                        hits=sum(r["actual"] == r["call"] for r in q),
                    )
                )
    save("training.csv", results)
    lock("train", ["inputs.sha256", "early.csv", "training.csv"])


def main():
    assert_hash()
    book = amounts()
    train(book)
    register(book)


if __name__ == "__main__":
    main()
