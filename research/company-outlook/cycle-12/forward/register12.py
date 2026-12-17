"""Build forecasts in an isolated namespace after design, method and membership locks."""

import json
import subprocess
from collections import Counter, defaultdict
from datetime import UTC, datetime
from hashlib import sha256

from collect12 import C11, CUT, B, D, rows, save
from predict12 import TERMS


def digest(p):
    return sha256((D / p).read_bytes()).hexdigest()


def verify(name):
    for line in (D / f"{name}.sha256").read_text().splitlines():
        h, p = line.split("  ", 1)
        if digest(p) != h:
            raise ValueError(p)


def lock(name, files):
    if not (D / f"{name}.sha256").exists():
        now = datetime.now(UTC).isoformat()
        assert now.startswith(CUT)
        with (D / f"{name}.utc").open("x") as f:
            f.write(now + "\n")
        with (D / f"{name}.sha256").open("x") as f:
            for p in [*files, name + ".utc"]:
                f.write(f"{digest(p)}  {p}\n")
    verify(name)


def isolated(jobs):
    flags = [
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
        str(D / "predict12.py"),
        "/predict.py",
        "--",
        "/usr/bin/python3",
        "-I",
        "-B",
        "-S",
    ]
    probe = 'import os,socket;assert set(os.listdir("/"))=={"predict.py","usr","lib","lib64"};assert not os.path.exists("/proc");print(socket.if_nameindex())'
    assert subprocess.check_output(flags + ["-c", probe]).strip() in (b"[(1, 'lo')]", b"[]")
    return json.loads(
        subprocess.check_output(
            flags + ["/predict.py"], input=json.dumps(jobs, allow_nan=False).encode()
        )
    )


def earlier():
    roles = defaultdict(set)
    transfers = {}
    for src in rows(C11 / "ledger.csv"):
        panel = src["panel"]
        assert digest(B / src["source"]) == src["sha256"]
        for r in rows(B / src["source"]):
            period = (
                "FY_2026"
                if panel.startswith("annual")
                else "Q2_2027"
                if panel.startswith("q2")
                else "Q1_2027"
                if not panel.startswith("guidance")
                else "guidance"
            )
            if period == "Q1_2027":
                transfers[r["cik"]] = r
            for k in [r["cik"], *r.get("peers", "").split()]:
                roles[k].add(period)
    for r in rows(C11 / "forecasts.csv"):
        for k in [r["cik"], *r["peers"].split(), *r["alternate"].split()]:
            roles[k].add(r["panel"][:2] + "_2027")
        transfers[r["cik"]] = r
    assert len(roles) == 592
    return roles, transfers


def group_values(group):
    return [
        {
            p + "_" + f: (float(r[p + "_" + f]) if r[p + "_" + f] else None)
            for p in ("q2", "q3", "annual", "nine")
            for f in TERMS
        }
        for r in group
    ]


def forecasts():
    roles, transfers = earlier()
    grouped = defaultdict(list)
    for r in rows(D / "members.csv"):
        grouped[r["target"]].append(r)
    assert len({r["cik"] for group in grouped.values() for r in group}) == sum(
        map(len, grouped.values())
    )
    inputs = []
    for target, group in grouped.items():
        ss = [m["cik"] for m in group]
        assert ss[0] == target
        blocked = sorted(set().union(*(roles[k] for k in ss)))
        assert "guidance" not in blocked
        legacy = {}
        if target in transfers:
            earlier_row = transfers[target]
            assert earlier_row["peers"].split() == ss[1:]
            legacy = {t: earlier_row.get(t) or None for t in ("v6", "growth", "margin", "both")}
        inputs.append([group_values(group), blocked, legacy, group[0]["origin"] == "foreign"])
    results = isolated(inputs)
    records = []
    used = set()
    for members, out in zip(grouped.values(), results, strict=True):
        target = members[0]
        k = target["cik"]
        for prediction in out:
            h = prediction["horizon"]
            for m in members:
                pair = m["cik"], h
                assert h not in roles[m["cik"]] and pair not in used
                used.add(pair)
            if k in transfers:
                for field in ("third", "nine", "persistence"):
                    assert prediction[field] == transfers[k][field], (k, field)
            cohort = target["cohort"]
            strata = target["prior_panel"] or (
                target["taxonomy"] + "_" + target["currency"] if cohort == "foreign" else ""
            )
            records.append(
                dict(
                    panel="_".join(x for x in (cohort, strata, h) if x),
                    cohort=cohort,
                    cik=k,
                    name=target["name"],
                    peers=" ".join(r["cik"] for r in members[1:]),
                    sic=target["sic"],
                    as_of="13/12/2026",
                    status="pending",
                    **prediction,
                )
            )
    print(len(records), Counter(r["cohort"] for r in records), Counter(r["horizon"] for r in records))
    return sorted(records, key=lambda r: (r["panel"], r["cik"]))


def panel_summary(calls):
    panels = defaultdict(list)
    for r in calls:
        panels[r["panel"]].append(r)
    for k, group in sorted(panels.items()):
        head = group[0]
        yield {
            "panel": k,
            "horizon": head["horizon"],
            "cohort": head["cohort"],
            "open": head["open"],
            "deadline": head["deadline"],
            "calls": len(group),
            "companies": len({c for r in group for c in [r["cik"], *r["peers"].split()]}),
            "industries": len({r["sic"] for r in group}),
            "primary": head["primary_method"],
            "benchmark": head["benchmark_method"],
            "changes": sum(r["primary"] != r["benchmark"] for r in group),
            "v6": sum(bool(r["v6"]) for r in group),
            "strict": sum(bool(r["strict"]) for r in group),
            "positive": sum(r["primary"] == "positive" for r in group),
            "neutral": sum(r["primary"] == "neutral" for r in group),
            "negative": sum(r["primary"] == "negative" for r in group),
        }


if __name__ == "__main__":
    verify("design")
    lock(
        "membership",
        [
            "design.sha256",
            "custody.md",
            "collect12.py",
            "selection12.py",
            "evidence12.py",
            "predict12.py",
            "register12.py",
            "frame.csv",
            "attempts.csv",
            "sources.csv",
            "excluded-groups.csv",
            "members.csv",
            "exclusions.csv",
            "documents.csv",
            "covers.csv",
            "single-document.csv",
            "../../cycle-11/forward/ledger.csv",
            "../../cycle-11/forward/forecasts.csv",
            "../../cycle-11/forward/pending.csv",
        ],
    )
    calls = forecasts()
    save(D / "forecasts.csv", calls)
    save(D / "panels.csv", panel_summary(calls))
    lock("registration", ["membership.sha256", "forecasts.csv", "panels.csv"])
