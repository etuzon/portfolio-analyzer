"""Issuer-archive checks after the fixed guidance study. Does not replace any forecast."""
from datetime import UTC, datetime
from hashlib import sha256
import json
import re
from statistics import mean
from collections import Counter
from argparse import ArgumentParser
from time import sleep

from sources import CACHE, ROOT, day, read, words
from study import compare, predict, receipt, table

INDEX = "https://ir.microchip.com/news-events/press-releases"


def page(name, url):
    f = CACHE / ("MCHP-" + name)
    rec = f.with_suffix(".metadata")
    if not f.exists():
        if (ROOT / "audit.sha256").exists():
            raise ValueError(f"No archive for {name}")
        import httpx
        assert re.fullmatch(re.escape(INDEX) + r"(?:\?page=[0-9]+|/detail/[0-9]+/[a-z0-9-]+)", url)
        sleep(0.85)
        request = httpx.get(url, timeout=30, headers={"User-Agent": "AccountsManager-Research/1.0"})
        request.raise_for_status()
        f.write_bytes(request.content)
        rec.write_text(json.dumps(dict(url=url, utc=datetime.now(UTC).isoformat(),
                                       sha256=sha256(request.content).hexdigest())))
    data = f.read_bytes()
    info = json.loads(rec.read_text())
    assert info["url"] == url and info["sha256"] == sha256(data).hexdigest()
    return data, info


def listing():
    prev = "9999"
    for p in range(6, 60):
        blob, receipt = page(f"index-{p}", INDEX + "?page=" + str(p))
        items = re.findall(
            r'<time datetime="([^"]+)">([^<]+)</time>.+?href="(' + re.escape(INDEX) +
            r'/detail/([0-9]+)/([^"]+))"', blob.decode(), re.S,
        )
        assert len(items) == 10
        for ts, dated, url, key, title in items:
            assert ts <= prev and dated.split()[-1] in ("EST", "EDT")
            prev = ts
            yield dict(page=p, date_time=ts, zone=dated.split()[-1], key=key, release=url,
                       earnings=int("financial-results-for" in title),
                       update=int(bool(re.search("guidance|preliminary|business-update|outlook|revenue-update", title))),
                       **receipt)
        if prev < "2022-01-01":
            return
    raise ValueError("Incomplete index")


def index():
    rows = list(listing())
    assert rows[0]["date_time"] > "2026-04-01" and rows[-1]["date_time"] < "2022-01-01"
    assert len(rows) == len({r["key"] for r in rows})
    return [r for r in rows if "2022-01-01" <= r["date_time"] < "2026-04-01"]


def notices(rows):
    for row in rows:
        if row["update"] != "1":
            continue
        data, proof = page(row["key"], row["release"])
        text = words(data)
        if row["key"] == "96":
            assert "$2.135 billion to $2.177 billion" in text
            kind, lo, hi = "reaffirmed", 2135, 2177
        elif row["key"] == "35":
            assert "down sequentially about 22%" in text
            kind, lo, hi = "preliminary_decline_pct", 22, ""
        elif row["key"] == "1277":
            assert "close to the low end of our original guidance which is $1.025 billion" in text
            kind, lo, hi = "near_low", 1025, ""
        elif row["key"] == "1315":
            assert "between $1.045 billion and $1.070 billion" in text
            assert "between $1.025 billion and $1.070 billion" in text
            kind, lo, hi = "new_range", 1045, 1070
        elif row["key"] == "1350":
            assert "at the high end of its previously provided guidance" in text
            assert "between $1.109 billion and $1.149 billion" in text
            kind, lo, hi = "at_high", 1149, ""
        else:
            assert row["key"] == "1353" and "to be about $1,185 million" in text
            kind, lo, hi = "preliminary_level", 1185, ""
        yield dict(key=row["key"], issued_local=row["date_time"], zone=row["zone"], kind=kind,
                   low_or_reference=lo, high=hi, cited_old_low_m=1025 if kind == "new_range" else "", **proof)


def compare_notices(rows, notices):
    filings = [r for r in read(ROOT / "inputs/filings.csv") if r["symbol"] == "MCHP"]
    earnings = {r["date_time"][:10] for r in rows if r["earnings"] == "1"}
    releases = read(ROOT / "inputs/releases.csv") + read(ROOT / "settlements.csv")
    assert len(earnings) == 17 and earnings == {r["released"] for r in releases if r["symbol"] == "MCHP"}
    assert len({n["key"] for n in notices}) == len(notices) == 6
    calls = {r["accession"]: r for r in read(ROOT / "predictions.csv")}
    results = [r for r in read(ROOT / "cases.csv") if r["symbol"] == "MCHP"]
    for n in notices:
        stamp = n["issued_local"][:10]
        (case,) = (r for r in results if r["issued"] < stamp < r["announced"])
        call = calls[case["accession"]]
        kind = n["kind"]
        first, actual = float(call["raw_m"]), float(case["actual_m"])
        source = [r["accession"] for r in filings if r["filed"] == stamp]
        initial = float(n["low_or_reference"])
        if kind.startswith("preliminary"):
            assert len(source) == 1 and case["end"] < stamp
            amount = float(call["last_m"]) * (1 - initial / 100) if kind.endswith("pct") else initial
        else:
            assert not source and case["end"] > stamp
            if kind in ("near_low", "at_high"):
                assert initial == float(call["high_m" if kind == "at_high" else "low_m"])
                amount = initial
            else:
                amount = (initial + float(n["high"])) / 2
                assert (kind == "reaffirmed") == (amount == first)
        alternative = ""
        if kind == "new_range":
            hypothetical = (float(n["cited_old_low_m"]) + float(call["high_m"])) / 2
            alternative = 100 * (amount - hypothetical) / hypothetical
        delta = 100 * (amount - first) / first
        yield dict(source_id=n["key"], kind=kind, issuer="MCHP", original=case["issued"], update=stamp,
                   end=case["end"], result=case["announced"], accession=case["accession"],
                   filing_duplicate=" ".join(source), days_to_end=(day(case["end"]) - day(stamp)).days,
                   days_to_release=(day(case["announced"]) - day(stamp)).days, initial_m=first,
                   scenario_only=kind in ("near_low", "at_high"), implied_m=amount, change_pct=delta,
                   hypothetical_change_pct=alternative, actual_m=actual,
                   initial_ape_pct=abs(float(case["raw_error_pct"])), later_ape_pct=100 * abs(amount - actual) / actual)


def performance(cases):
    for phase in ("early", "final"):
        rows = [r for r in cases if r["phase"] == phase]
        for model in compare.METHODS:
            if phase == "early" and model == "adjusted":
                continue
            actual = Counter(r["actual_direction"] for r in rows)
            guesses = Counter(r[model + "_direction"] for r in rows)
            matched = Counter(r["actual_direction"] for r in rows if r["actual_direction"] == r[model + "_direction"])
            for d in compare.DIRECTIONS:
                tp = matched[d]
                den = actual[d] + guesses[d]
                yield dict(phase=phase, model=model, direction=d, observations=actual[d], predicted=guesses[d],
                           tp=tp, fp=guesses[d] - tp, fn=actual[d] - tp,
                           recall=tp / actual[d] if actual[d] else "", f1=2 * tp / den if den else "")


def attribution(cases):
    final = [r for r in cases if r["phase"] == "final"]
    def err(r):
        return float(r["raw_error_pct"])

    groups = {"all": final}
    for feature in ("actual_direction", "symbol", "position"):
        for key in sorted({r[feature] for r in final}):
            groups[key] = [r for r in final if r[feature] == key]
    for name, predicate in [("above midpoint", lambda e: e < 0), ("below midpoint", lambda e: e > 0)]:
        groups[name] = [r for r in final if predicate(err(r))]
    for name, extreme in [("omit largest upside", min), ("omit largest downside", max)]:
        keep_out = extreme(final, key=err)
        groups[name] = [r for r in final if r != keep_out]
    for name, rows in groups.items():
        a = [abs(err(r)) for r in rows]
        b = [abs(float(r["adjusted_error_pct"])) for r in rows]
        diff = [x - y for x, y in zip(a, b, strict=True)]
        yield dict(group=name, n=len(rows), above_midpoint=sum(err(r) < 0 for r in rows),
                   below_midpoint=sum(err(r) > 0 for r in rows), wins=sum(d > 0 for d in diff),
                   raw_mape=mean(a), adjusted_mape=mean(b), gain_pp=mean(diff),
                   contribution_24_pp=sum(diff) / len(final), initial_bias=mean(map(err, rows)),
                   adjusted_bias=mean(float(r["adjusted_error_pct"]) for r in rows))


def run(freeze, sources):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    start = receipt("audit-plan")
    assert start > receipt("results")
    if not freeze:
        assert receipt("audit") > start
    files = ["audit_plan.md", "audit-plan.sha256", "audit-plan.utc", "issuer_audit.py",
             "results.sha256", "results.utc", "predictions.sha256"]
    if freeze or sources:
        table("index", index(), freeze)
    rows = read(ROOT / "index.csv")
    if freeze or sources:
        table("notices", notices(rows), freeze)
    items = read(ROOT / "notices.csv")
    files.extend(["index.csv", "notices.csv"])
    cases = read(ROOT / "cases.csv")
    files.append(table("issuer-revisions", compare_notices(rows, items), freeze))
    files.append(table("direction-errors", performance(cases), freeze))
    files.append(table("attribution", attribution(cases), freeze))
    if freeze:
        predict.seal("audit.sha256", files)
    end = receipt("audit")
    assert all(start < datetime.fromisoformat(r["utc"]) < end for r in [*rows, *items])
    print("Reproduced", len(rows), "issuer index entries,", len(items), "interim notices and attribution.")


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--sources", action="store_true")
    args = parser.parse_args()
    run(args.freeze, args.sources)
