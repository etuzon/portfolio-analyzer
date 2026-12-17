"""Independent timing, evidence reuse, accounting scope and guidance checks."""

import itertools
import re
from collections import defaultdict
from datetime import datetime
from fractions import Fraction as F
from html import unescape
from statistics import mean, median

from archives import BASE, CACHE, NEW, REVENUE, members, read, rows, verified
from financial import equal
from metrics import quality


def audit_exposure():
    files = sorted(BASE.parent.glob("cycle-[2-9]/**/*.jsonl.gz"))
    grades = [r for s in ["early", "final"] for r in rows(s + "-grades.csv")]
    wanted = {(c, int(r["year"]) + 1, int(r["quarter"])) for r in grades for c in members(r)}
    all_companies = {c for c, _, _ in wanted}
    starts = ["", "01-01", "04-01", "07-01", "10-01"]
    ends = ["", "03-31", "06-30", "09-30", "12-31"]

    def gather(sources):
        accessions = set()
        exact = set()
        shared = set()
        for path in sources:
            for r in read(path):
                c = r["cik"]
                if r.get("accession"):
                    accessions.add(r["accession"])
                if c not in all_companies:
                    continue
                for t, s, e, _ in r.get("facts", []):
                    if not s or not e or (t not in REVENUE and t != "NetIncomeLoss"):
                        continue
                    year = e[:4]
                    for q in (1, 3):
                        k = (c, int(year), q)
                        if k not in wanted:
                            continue
                        a, b = year + "-" + starts[q], year + "-" + ends[q]
                        if (s, e) == (a, b):
                            exact.add(k)
                        elif s <= a and b <= e:
                            shared.add(k)
        return exact, shared, accessions

    extra = set()
    for file in ["../cycle-8/finance/inline.csv", "../cycle-8/finance/example-sources.csv"]:
        for r in rows(file):
            if r["tag"] not in REVENUE and r["tag"] != "NetIncomeLoss":
                continue
            for q in (1, 3):
                if r["start"][5:] == starts[q] and r["end"][5:] == ends[q]:
                    extra.add((r["cik"], int(r["end"][:4]), q))
    for file in ["../cycle-9/finance/statements.csv", "../cycle-9/finance/q2-statements.csv"]:
        for r in rows(file):
            q = ends.index(r["quarter_end"][5:])
            for k in (0, 1):
                extra.add((r["cik"], int(r["quarter_end"][:4]) - k, q))
    for i in range(2, 8):
        for file in [
            "inputs/revenues.csv",
            "inputs/facts.csv",
            "closing-facts.csv",
            "forward/inputs/facts.csv",
            "forward/inputs/inline.csv",
        ]:
            path = BASE.parent / f"cycle-{i}/events" / file
            if not path.is_file():
                continue
            for r in rows(path):
                c = r.get("cik")
                if not c:
                    c = next(
                        s["cik"] for s in rows(path.parent / "releases.csv") if s["symbol"] == r["symbol"]
                    )
                for q in (1, 3):
                    if r["start"][5:] == starts[q] and r["end"][5:] == ends[q]:
                        extra.add((c.zfill(10), int(r["end"][:4]), q))
    old = gather(files)
    new = gather(list(BASE.glob("*inputs.jsonl.gz")) + list((BASE / "recruit").rglob("*.jsonl.gz")))
    seen = {(r["panel"], r["year"], r["cik"]): r for r in rows("finance/exposure.csv")}
    attempted = {
        r["cik"]
        for path in NEW.values()
        for r in rows(path + "/attempts.csv")
        if r["annual_filed"] or r["q2_filed"] or r["q3_filed"]
    }
    assert len(attempted) == 1184
    strict = {(r["year"], r["cik"]): r for r in rows("recruitment-exposure.csv")}
    isolated = []
    for r in grades:
        keys = [(c, int(r["year"]) + 1, int(r["quarter"])) for c in members(r)]
        overlaps = []
        for name, (exact, broad, acs) in [("input_", new), ("prior_", old)]:
            for field, mask in [
                ("explicit", not exact.isdisjoint(keys)),
                ("target", keys[0] in exact),
                ("aggregate", not broad.isdisjoint(keys)),
                ("accession", not acs.isdisjoint(r["outcome_accessions"].split())),
            ]:
                equal(r, name + field, int(mask))
                overlaps.append(mask)
        equal(r, "clear", int(old[0].isdisjoint(keys)))
        equal(r, "strict", int(not any(overlaps)))
        if r["sample"] == "final" and not any(overlaps):
            s = strict.pop((r["year"], r["cik"]))
            screening = attempted.intersection(members(r))
            assert sorted(screening) == s["screened_members"].split()
            equal(s, "isolated", int(not screening))
            if not screening:
                isolated.append(r)
        if not r["actual"]:
            continue
        report = seen.pop((r["sample"], r["year"], r["cik"]))
        equal(report, "prior_explicit", int(not old[0].isdisjoint(keys) or not extra.isdisjoint(keys)))
    assert not seen and not strict
    v = [r for r in isolated if r["actual"]]
    print(
        "Prior extracts",
        len(files),
        "exposure rows",
        len(grades),
        "outside additional screen",
        len(isolated),
        "graded",
        len(v),
        "Q3",
        sum(r["third"] == r["actual"] for r in v),
        "acceleration",
        sum(r["accel"] == r["actual"] for r in v),
    )


def guidance():
    details = rows("finance/guidance-cases.csv")
    for n in range(4, 8):
        folder = BASE.parent / f"cycle-{n}/events"
        original = rows(folder / "inputs/releases.csv")
        for f in ["closing-releases.csv", "settlements.csv"]:
            if (folder / f).is_file():
                original += rows(folder / f)
        ordered = defaultdict(list)
        for r in original:
            ordered[r["symbol"]].append(r)
        history = defaultdict(list)
        for symbol, sequence in ordered.items():
            seq = sorted(sequence, key=lambda r: r["released"])
            assert len(seq) == 17
            for call, reported in itertools.pairwise(seq):
                if symbol == "EBAY" and call["released"] <= "2023-07-26":
                    continue
                mid = (F(call["low_usd"]) + F(call["high_usd"])) / 2000000
                actual = F(reported["sales_usd"]) / 1000000
                history[symbol].append((call["released"], reported["released"], mid, actual))
        for r in details:
            if int(r["cycle"]) != n:
                continue
            s, t = r["symbol"], r["issue"]
            own = [v for v in history[s] if v[1] < t][-4:]
            all_others = [
                v
                for key, values in history.items()
                if key != s
                for v in [item for item in values if item[1] < t][-4:]
            ]
            assert len(own) == 4 and [v[1] for v in own] == r["own_results"].split()
            _, day, raw, actual = next(x for x in history[s] if x[0] == t)
            assert day == r["result"]
            equal(r, "actual_m", actual)
            estimates = {"raw": raw, "issuer": raw / median([u / v for _, _, u, v in own])}
            if len(all_others) == 8:
                estimates["donor"] = raw / median([u / v for _, _, u, v in all_others])
            else:
                assert not r["donor_m"]
            for model, v in estimates.items():
                equal(r, model + "_m", v)
                equal(r, model + "_ape", 100 * abs(v - actual) / actual)
    for r in rows("finance/guidance-summary.csv"):
        if r["subset"] not in ("paired", "donors_available"):
            continue
        errors = [
            F(x[r["model"] + "_ape"])
            for x in details
            if x["cycle"] == r["cycle"]
            and x[r["model"] + "_ape"]
            and (r["subset"] == "paired" or x["donor_m"])
        ]
        equal(r, "n", len(errors))
        equal(r, "mape", mean(errors))
    print(
        "Known guidance calls checked",
        len(details),
        "with donor histories",
        sum(bool(x["donor_m"]) for x in details),
    )


def conditions():
    ref = {}
    for item in rows("g17.csv"):
        date = datetime.strptime(item["date"], "%d/%m/%Y")
        y = int(item["origin"])
        assert date < datetime(y, 12, 12)
        data = unescape(
            verified(CACHE / "f011-cycle10/g17" / (date.strftime("%Y%m%d") + ".gz"), item["sha256"]).decode()
        )
        for sector in ["manufacturing", "mining", "utilities"]:
            match = re.search(
                r"<th[^>]*>" + sector + r"[^<]*</th>(.*?)</tr>", data, re.DOTALL | re.IGNORECASE
            )
            cells = re.findall("<td[^>]*>([^<]*)</td>", match.group(1), re.IGNORECASE)
            assert len(cells) == 13
            ref[item["origin"], sector] = float(cells[-1].replace("−", "-"))
            equal(item, sector, ref[item["origin"], sector])
    us = {
        (str(r["year"] // 100), r["cik"])
        for r in read("../cycle-6/final-baseline.jsonl.gz")
        if r["country"] == "US" and r["year"] % 100 == 6
    }
    us.update(("2020", r["cik"]) for r in read("../cycle-7/baseline-2020.jsonl.gz") if r["country"] == "US")
    grouped = defaultdict(list)
    for r in rows("final-grades.csv") + rows("known-grades.csv"):
        y, s = r["year"], r["sic"]
        if (y, r["cik"]) not in us:
            continue
        if 20 <= int(s[:2]) <= 39:
            sector = "manufacturing"
        elif 10 <= int(s[:2]) <= 14:
            sector = "mining"
        elif s in ["4911", "4922", "4923", "4924", "4931", "4932"]:
            sector = "utilities"
        else:
            continue
        for label in [y, "falling" if ref[y, sector] < 0 else "flat_or_rising"]:
            grouped[r["sample"], sector, label].append(r)
    checks = rows("industry-conditions.csv")
    for x in checks:
        grp = grouped[x["sample"], x["sector"], x["origin_or_sign"]]
        equal(x, "issued", len(grp))
        quality(x, x["model"], [r for r in grp if r["actual"] and r["accel"] and r[x["model"]]])
    print("G.17 observations", len(ref), "industry checks", len(checks))


def check_screens():
    actual = defaultdict(set)
    for r in read("final-outcomes.jsonl.gz"):
        if r["fiscal_year"] != 2026 or r["quarter"] != 1:
            continue
        for tag, a, b, x in r["facts"]:
            if (a, b) == ("2026-01-01", "2026-03-31"):
                actual[r["cik"], tag].add(F(x))
    checked = defaultdict(set)
    for r in rows("finance/screen-facts.csv"):
        if all(r[k] for k in ("second", "third", "nine")):
            first = F(r["nine"]) - F(r["third"]) - F(r["second"])
            equal(r, "recovered", first)
            matches = actual[r["cik"], r["tag"]] == {first}
            equal(r, "matching", int(matches))
            if matches:
                checked[r["cik"]].add("profit" if r["tag"] == "NetIncomeLoss" else "sales")
        else:
            assert not r["recovered"] and r["matching"] == "0"
    some = both = 0
    for r in rows("finance/screens.csv"):
        matched = {k for k in members(r) if checked[k]}
        assert sorted(matched) == r["matched"].split()
        if r["actual"]:
            some += bool(matched)
            both += all(len(checked[k]) == 2 for k in members(r))
    print("Q1 recoverable amount in", some, "graded groups. Both measures across trio in", both)


if __name__ == "__main__":
    guidance()
    conditions()
    audit_exposure()
    check_screens()
