"""Assemble the local Cycle 12 research archive as a single offline HTML file."""

import csv
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from statistics import median
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def read(name, keep=""):
    with (ROOT / (name + ".csv")).open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    if keep:
        return [{key: row.get(key, "") for key in keep.split()} for row in rows]
    return rows


def by_cik(rows):
    index = {r["cik"]: r for r in rows}
    assert len(index) == len(rows)
    return index


def compact(rows):
    fields = list(rows[0])
    return [fields, [[r[k] for k in fields] for r in rows]]


def check_links(obj):
    if isinstance(obj, list):
        for item in obj:
            check_links(item)
    elif isinstance(obj, dict):
        for k, item in obj.items():
            if k.endswith("url") or k == "urls":
                for url in item if isinstance(item, list) else [item]:
                    if url:
                        p = urlsplit(url)
                        assert p.scheme == "https" and p.netloc and not p.username, url
            else:
                check_links(item)


def guidance():
    output = {}
    for cycle in (4, 6):
        folder = f"../cycle-{cycle}/events/forward"
        notes = (ROOT / folder / "README.md").read_text()
        for row in read(folder + "/forecasts"):
            identifier = row["accession"].replace("-", "")
            url, = re.findall(r"https://www\.sec\.gov/Archives/edgar/data/\d+/" + identifier + r"/[^)]+", notes)
            assert (float(row["low_m"]) + float(row["high_m"])) / 2 == float(row["raw_m"])
            output[row["cik"]] = dict(url=url, low=row["low_m"], high=row["high_m"], date=row["issued"],
                                      start=row.get("target_start", row.get("start")),
                                      end=row.get("target_end", row.get("end")), midpoint=row["raw_m"])
    assert len(output) == 6
    return output


def archive():
    d = {k: read(k) for k in ("metrics", "loss", "abstention", "power", "overlap", "capacity", "international", "international_sources", "no_reuse", "stability", "matched_calibration", "lag_metrics", "field_accuracy", "reserve_limits", "calibration")}
    d["following"] = read("following_metrics")
    assert {r["method"]: int(r["hits"]) for r in d["following"] if r["method"] in ("third", "nine", "persistence", "v6", "neutral")} == {
        "third": 78, "nine": 66, "persistence": 59, "v6": 52, "neutral": 61}
    following = read("following")
    assert len(following) == 781 and len(d["following"]) == 21
    for comparison in d["following"]:
        m = comparison["method"]
        paired = [r for r in following if r[m] and r["actual"]]
        assert len(paired) == int(comparison["n"])
        assert sum(r[m] == r["actual"] for r in paired) == int(comparison["hits"])
        assert sum(r["nine"] == r["actual"] for r in paired) == int(comparison["reference_hits"])
    assert all(r["attempted"] == "781" and r["n"] == "133" for r in d["following"][:5])
    d["guidance"] = guidance()
    with (ROOT / "forward/relationships.psv").open(encoding="utf8") as fp:
        d["relationships"] = list(csv.DictReader(fp, delimiter="|"))
    d["regime"] = read("regime")
    assert d["reserve_limits"][-1]["bound"] == "363"
    d["peer"] = json.loads((ROOT / "peers/review.json").read_text())
    assert len(d["peer"]["calls"]) == 247
    sources = by_cik(read("peers/historical-sources", "cik name sic afiled url"))
    d["experts"] = [r | sources[r["cik"]] for r in read("peers/historical")]
    d["reconcile"], d["debt"] = read("finance/cases"), read("finance/debt")
    d["second"] = read("finance/second")
    d["groups"] = by_cik(read("finance/groups"))
    companies = by_cik(read("coverage"))
    deep = by_cik(read("finance/companies"))
    assert len(companies) == 784 and len(deep) == 443 and len(d["groups"]) == 138
    for key, row in deep.items():
        assert companies[key]["url"] == row["url"]
        companies[key].update(row)
    for row in companies.values():
        row["deep"] = row["cik"] in deep
        if row["sales"] and row["prior_sales"] and row["parent"]:
            sales = float(row["sales"])
            for k, value in (("growth", 100 * (sales / float(row["prior_sales"]) - 1)),
                             ("margin", 100 * float(row["parent"]) / sales)):
                assert math.isclose(float(row.setdefault(k, value)), value, abs_tol=1e-6)
            if row["consolidated"]:
                row.setdefault("group_margin", 100 * float(row["consolidated"]) / sales)
    d["post"] = by_cik(read("finance/extension/notes"))
    later = by_cik(read("finance/extension/sources"))
    assert len(later) == 192 and not later.keys() & deep.keys()
    assert len(d["post"]) == 19 and d["post"].keys() <= later.keys()
    assert all(record["url"] == companies[key]["url"] for key, record in d["post"].items())
    assert companies["0001815566"]["parent"] == "-57203388" and d["post"]["0001815566"]["case"] == "reversed"
    extension = by_cik(read("finance/extension/companies"))
    assert extension.keys() == later.keys()
    for k, row in extension.items():
        assert all(companies[k][field] == row[field] for field in ("url", "currency", "sales", "prior_sales", "parent", "consolidated"))
    d["extra"] = extension
    d["impacts"] = [r for r in read("finance/extension/groups") if r["impacted"]]
    assert len(d["impacts"]) == 4 and all(r["call"] == r["other"] for r in d["impacts"])
    assert sum(r["owner_changed"] == "1" for r in extension.values()) == 3
    d["companies"] = companies
    old, new = read("prior_calls"), read("forward/forecasts")
    assert len(old) == 409 and len(new) == 1702 and {r["status"] for r in old + new} == {"pending"}
    assert {r["cik"] for r in old + new} | {i for r in old + new for i in r["peers"].split()} | {i for r in old for i in r["alternate"].split()} == set(companies)
    conditional = read("support/screens")
    assert [sum(bool(r[k]) for r in conditional) for k in ("evidence_only", "support_only", "joint")] == [1306, 1319, 990]
    for row, flag in zip(new, conditional, strict=True):
        assert all(row[k] == flag[k] for k in ("panel", "cik", "horizon", "primary"))
        row["conditional"] = [bool(flag[k]) for k in ("evidence_only", "support_only", "joint")]
    for row in old:
        if row["midpoint_m"]:
            assert row["midpoint_m"] == d["guidance"][row["cik"]]["midpoint"]
    d["prior"], d["forward"] = old, new
    for r, s in zip(old + new, read("group_screen"), strict=True):
        assert (r["panel"], r["cik"]) == (s["panel"], s["cik"])
        r.update(horizon=s["horizon"], screen=s["status"], checks={k: s[k] for k in "source accounting period revenue earnings cash stability event peers".split()})
    d["members"] = by_cik(read("forward/members", "cik name sic annual_url q2_url q3_url form currency"))
    d["panels"] = read("forward/panels")
    assert Counter(r["panel"] for r in new) == {r["panel"]: int(r["calls"]) for r in d["panels"]}
    assert sum(int(r["changes"]) for r in d["panels"]) == sum(r["primary"] != r["benchmark"] for r in new) == 482
    history = [r for r in read("experiments") if r["year"] >= "2020"]
    assert len(history) == 3400
    lag_rows = read("lag_calls")
    for r in d["metrics"] + d["lag_metrics"]:
        source = history if r in d["metrics"] else lag_rows
        h, m = r["horizon"], r["method"]
        sample = [i for i in source if i["horizon"] == h and (int(r["attempted"]) == 850 or i["reviewed"] == "1")]
        issued = [i for i in sample if i[m]]
        graded = [i for i in issued if i["actual"]]
        assert (len(sample), len(issued), len(graded), sum(i[m] == i["actual"] for i in graded),
                sum(i["reference"] == i["actual"] for i in graded)) == tuple(
            int(r[k]) for k in ("attempted", "issued", "n", "hits", "reference_hits"))
    for r in d["abstention"]:
        assert sum(int(r[k]) for k in ("issued", "unknown_withheld", "hits_withheld", "errors_avoided")) == int(r["attempts"])
    for r in d["calibration"]:
        for n, k, v in [("train", "train_hits", "estimate"), ("n", "hits", "rate")]:
            assert (math.isclose(int(r[k]) / int(r[n]), float(r[v])) if int(r[n]) else r[v] == "")
    fields = "year cik name url sales prior ni group old oldgroup matched normalized_ok"
    d["inputs"] = {f"{mode}-{r['year']}-{r['cik']}": r for mode in ("annual", "quarter")
                   for r in read(mode + "_match", fields)}
    d["failures"] = []
    failures = read("failures")
    for cik in dict.fromkeys(r["target"] for r in failures):
        obs = next(r for r in history if (r["year"], r["cik"], r["horizon"]) == ("2024", cik, "q1"))
        pair = {"name": obs["name"], "cik": cik}
        for mode in ("interim", "outcome"):
            entries = [r for r in failures if r["target"] == cik and r["mode"] == mode]
            assert [r["cik"] for r in entries] == [cik, *obs["peers"].split()]
            g, m = [float(entries[0][k]) - median(float(r[k]) for r in entries[1:]) for k in ("growth", "margin")]
            value = "positive" if g > 1 and m > .5 else "negative" if g < -1 and m < -.5 else "neutral"
            assert value == obs["third" if mode == "interim" else "actual"]
            pair[mode] = dict(rows=entries, growth=g, margin=m, value=value)
        d["failures"].append(pair)
    for row in history:
        for key in ("labor", "financing", "seq_gap", "gross_gap", "orders_gap", "growth_gap", "size_ratio"):
            del row[key]
    d["records"] = compact(history)
    d["content"] = json.loads((ROOT / "content.json").read_text())
    for row in d["matched_calibration"]:
        if row["group"] == "all":
            loss = next(i for i in d["loss"] if i["horizon"] == row["horizon"] and i["dimension"] == row["dimension"])
            assert row["n"] == loss["graded"] and math.isclose(float(loss["brier"]), float(row["brier"]))
    assert {r["url"] for r in d["content"]["sources"]} <= {r["url"] for r in read("link_checks") if r["status"] == "200"}
    check_links(d)
    return d


def generate():
    js = "\n".join((HERE / (s + ".js")).read_text() for s in ("common", "summary", "history", "audit", "peers", "pending", "navigate"))
    data = json.dumps(archive(), ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    return ((HERE / "template.html").read_text()
            .replace("@@CSS@@", (HERE / "style.css").read_text())
            .replace("@@SCRIPT@@", js).replace("@@DATA@@", data))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to preserve consistency checks")
    out = HERE / "index.html"
    report = generate()
    if sys.argv[1:] == ["--check"]:
        assert out.read_text() == report, "Stale snapshot"
    elif not sys.argv[1:]:
        out.write_text(report)
    else:
        raise SystemExit("Use build.py [--check]")
    print(f"{out.name} · {len(report.encode()):,} bytes")

