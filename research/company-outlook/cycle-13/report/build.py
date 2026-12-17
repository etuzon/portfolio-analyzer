"""Assemble the local Cycle 13 research archive as a single offline HTML file."""

import csv
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TWELVE = "../cycle-12/"


def read(name, keep=""):
    with (ROOT / (name + ".csv")).open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    if keep:
        return [{key: row.get(key, "") for key in keep.split()} for row in rows]
    return rows


def earlier(name, keep=""):
    return read(TWELVE + name, keep)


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



def register():
    """Rebuild the unchanged earlier registers directly from their frozen CSVs."""
    d = dict(guidance=guidance(), companies=by_cik(earlier("coverage")),
             post=by_cik(earlier("finance/extension/notes")))
    with (ROOT / TWELVE / "forward/relationships.psv").open(encoding="utf8") as fp:
        d["relationships"] = list(csv.DictReader(fp, delimiter="|"))
    companies = d["companies"]
    assert len(companies) == 784
    old, new = earlier("prior_calls"), earlier("forward/forecasts")
    assert len(old) == 409 and len(new) == 1702 and {r["status"] for r in old + new} == {"pending"}
    assert {r["cik"] for r in old + new} | {i for r in old + new for i in r["peers"].split()} | {i for r in old for i in r["alternate"].split()} == set(companies)
    conditional = earlier("support/screens")
    assert [sum(bool(r[k]) for r in conditional) for k in ("evidence_only", "support_only", "joint")] == [1306, 1319, 990]
    for row, flag in zip(new, conditional, strict=True):
        assert all(row[k] == flag[k] for k in ("panel", "cik", "horizon", "primary"))
        row["conditional"] = [bool(flag[k]) for k in ("evidence_only", "support_only", "joint")]
    for row in old:
        if row["midpoint_m"]:
            assert row["midpoint_m"] == d["guidance"][row["cik"]]["midpoint"]
    d["prior"], d["forward"] = old, new
    for r, s in zip(old + new, earlier("group_screen"), strict=True):
        assert (r["panel"], r["cik"]) == (s["panel"], s["cik"])
        r.update(horizon=s["horizon"], screen=s["status"], checks={k: s[k] for k in "source accounting period revenue earnings cash stability event peers".split()})
    d["members"] = by_cik(earlier("forward/members", "cik name sic annual_url q2_url q3_url form currency"))
    d["panels"] = earlier("forward/panels")
    assert Counter(r["panel"] for r in new) == {r["panel"]: int(r["calls"]) for r in d["panels"]}
    assert sum(int(r["changes"]) for r in d["panels"]) == sum(r["primary"] != r["benchmark"] for r in new) == 482
    assert len(d["panels"]) == 127 and len({r["panel"] for r in old}) == 15
    return d


INDICATORS = ("acceleration", "operating", "net", "cash", "interest", "liquidity", "deterioration")
CONTROLS = ("season", "mode", "combined", "flat")


def observations():
    """Keep amounts once per filing and rejoin sources before dropping duplicate URLs."""
    history, future = read("history"), read("forward")
    assert len(history) == 11_417 and len(future) == 2_534
    assert not {k for k in future[0] if k.startswith("actual")}
    assert len({r["cik"] for r in future}) == 181
    assert sum(bool(r["call"]) for r in future) == 2_176
    assert all(r["recorded"] == "13/12/2026" for r in future)
    assert len({(r["year"],r["cik"],r["horizon"],r["indicator"]) for r in history+future}) == len(history+future)
    needed = {(r["year"], p) for r in history for p in r["peers"].split()}
    d = {"peerNames": {r["year"]+"-"+r["cik"]: r for r in earlier("quarter_match","year cik name url")
                       if (r["year"], r["cik"]) in needed}}
    assert len(d["peerNames"]) == len(needed)
    amount_keys = "sales ytd operating net cash interest assets liabs".split()
    keep = ["filed", "form", "url", *amount_keys, *("prev_"+k for k in amount_keys)]
    data = {(r["sample"], r["cik"], r["period"], int(r["year"])): {k:r[k] for k in keep} for r in read("amounts")}
    amounts = {}
    for rows, sample in [(history, "exposed"), (future, "pending")]:
        for r in rows:
            fy, y = r["horizon"] == "fy", int(r["year"])
            period = "FY" if fy else "Q1"
            refs = [("source", "Q3", y), ("season_source", period, y-int(fy))]
            if sample == "exposed":
                refs.append(("actual_source", period, y+1))
            for k,p,year in refs:
                assert data[sample,r["cik"],p,year]["url"] == r.pop(k)
                for year_part in (year, year-1):
                    item=(sample,r["cik"],p,year_part)
                    amounts["-".join(map(str,item))] = data[item]
            for k in ("actual", "season", "call"):
                if k not in r:
                    continue
                reason = r[("" if k == "call" else k+"_")+"reason"]
                assert bool(r[k]) != bool(reason)
            if r["indicator"] == "interest":
                assert r["mode"] == ""
    d.update(history=compact(history),future=compact(future),amounts=amounts)
    return d,history


def statistics(history):
    keys = ("metrics", "calibration", "split", "simulation", "power", "training", "strict", "common", "subgroups", "levels", "reversal")
    d = {k:read(k) for k in keys}
    d["simCount"], = read("control_counts")
    d["alerts"] = [x for x in read("confusion") if x["indicator"]=="deterioration" and
                   x["control"]=="flat" and x["method"]=="call" and x["label"]=="adverse"]
    assert len(d["alerts"]) == 2
    for alarm in d["alerts"]:
        comp, = [x for x in d["metrics"] if x["indicator"]=="deterioration" and
                 x["control"]=="flat" and x["horizon"]==alarm["horizon"]]
        assert int(comp["hits"]) == int(alarm["tp"])+int(alarm["tn"])
        assert int(comp["graded"]) == sum(int(alarm[k]) for k in ("tp","fn","fp","tn"))
        assert int(comp["hits"])-int(comp["control_hits"]) == (18 if alarm["horizon"]=="q1" else -53)
    assert len(d["simulation"]) == 36
    assert int(d["simCount"]["attempted"]) == sum(int(r["n"]) for r in d["simulation"])
    assert len(d["power"]) == 56
    assert len(d["metrics"]) == 56
    assert {(r["horizon"], r["indicator"], r["control"]) for r in d["metrics"]} == {
        (h,i,c) for h in ("q1","fy") for i in INDICATORS for c in CONTROLS}
    for item in d["metrics"]:
        h,i,c = (item[k] for k in ("horizon","indicator","control"))
        rows = [x for x in history if x["horizon"] == h and x["indicator"] == i]
        assert len(rows) == (850 if h == "q1" else 781)
        paired = [v for v in rows if v["call"] and v[c]]
        graded = [v for v in paired if v["actual"]]
        values = {
            "attempted":len(rows),
            "issued":sum(bool(x["call"]) for x in rows),
            "control_issued":sum(bool(x[c]) for x in rows),
            "paired":len(paired), "graded":len(graded),
            "hits":sum(x["call"] == x["actual"] for x in graded),
            "control_hits":sum(x[c] == x["actual"] for x in graded),
            "wins":sum(x["call"] == x["actual"] != x[c] for x in graded),
            "losses":sum(x[c] == x["actual"] != x["call"] for x in graded),
            "unknown_disagreements":sum(x[c] != x["call"] and not x["actual"] for x in paired),
        }
        for key,n in values.items():
            assert int(item[key] or 0) == n,(h,i,c,key,n,item[key])
        for key,hits in (("accuracy","hits"),("control_accuracy","control_hits")):
            assert (math.isclose(float(item[key]), values[hits]/len(graded),abs_tol=1e-8)
                    if graded else not item[key])
        if graded:
            assert math.isclose(float(item["gain"]), (values["wins"]-values["losses"])/len(graded),abs_tol=1e-8)
    assert len(d["reversal"]) == 14
    flip = {"up":"down", "down":"up", "flat":"flat", "adverse":"other", "other":"adverse"}
    for item in d["reversal"]:
        source, = [x for x in d["metrics"] if x["indicator"] == item["indicator"] and
                   x["horizon"] == item["horizon"] and x["control"] == "season"]
        assert all(source[k] == item[k] for k in ("graded","hits","paired"))
        matched = [x for x in history if x["indicator"] == item["indicator"] and
                   x["horizon"] == item["horizon"] and x["call"] and x["season"] and x["actual"]]
        assert sum(flip[x["season"]] == x["actual"] for x in matched) == int(item["control_hits"])
    return d


def evidence():
    d = {"pairs":read("peers/pairs"), "issuers":read("peers/screen"), "second":read("finance/second"),
         "reviews":read("finance/review"), "yields":read("finance/yield")}
    d["overlap"] = by_cik(read("overlap"))
    d["interest"] = by_cik(read("finance/forward_review"))
    d["adjustments"] = read("finance/interest_sensitivity")
    assert len(d["interest"]) == 181
    assert Counter(x["reviewed"] for x in d["interest"].values() if x["call"]) == {
        "supported":20, "unresolved":5, "mismatch":9, "":57}
    for rec in read("forward"):
        if rec["indicator"]=="interest":
            assert all(rec[k] == d["interest"][rec["cik"]][k] for k in ("call","reason","change"))
    assert len(d["adjustments"]) == 3
    assert [x["cik"] for x in d["adjustments"] if x["frozen"] != x["alternative"]] == ["0001637880"]
    for row in d["adjustments"]:
        assert row["frozen"] == d["interest"][row["cik"]]["call"]
        assert row["alternative"] == ("flat" if row["cik"]=="0001637880" else "up")
        for k in ("2025", "2026"):
            assert int(row["charge_"+k])+int(row["adjustment_"+k]) == int(row["other_"+k])
        for key,prefix in (("charge_", "original"), ("other_", "adjusted")):
            expected = 100*sum(j*int(row[key+yr])/int(row["revenue_"+yr]) for yr,j in [("2025",1),("2026",-1)])
            assert math.isclose(expected, float(row[prefix+"_change_pp"]),abs_tol=1e-9)
    assert len(d["overlap"]) == 181 and all(r["independent_increment"] == "0" for r in d["overlap"].values())
    d["schedules"] = by_cik(read("finance/schedules"))
    assert len(d["schedules"]) == 88
    assert Counter(x["amount_check"] for x in d["schedules"].values()) == {
        "same":17, "different":5, "unknown":65, "unresolved":1}
    d["taxonomy"] = next(a["url"] for a in read("finance/definitions") if a["year"] == "2026")
    assert len(d["pairs"]) == 24 and set(Counter(x["target"] for x in d["pairs"]).values()) == {2}
    assert len(d["issuers"]) == len(by_cik(d["issuers"])) == 192
    assert len({r["target"] for r in d["issuers"]}) == 64
    assert len(d["second"]) == 6
    assert {(x["target"],x["peer"]) for x in d["second"]} <= {(x["target"],x["peer"]) for x in d["pairs"]}
    for pair in d["pairs"]:
        assert pair["grade"] in ("A","B","U","X")
        assert all(pair[k+"_"+lang] for k in ("reason","cash","revenue","margin","financing","control") for lang in ("en","he"))
    for y in d["yields"]:
        sample = [x for x in d["reviews"] if x["control"] == y["control"] and x["selection"] == y["selection"]]
        assert len(sample) == int(y["reviewed"]), (y,len(sample))
        for conclusion in ("mismatch","supported","unresolved"):
            assert sum(x["decision"] == conclusion for x in sample) == int(y[conclusion])
    assert len({(r["cik"],r["control"]) for r in d["reviews"]}) == len(d["reviews"])
    assert len(d["reviews"]) == 232
    d["reviews"].sort(key=lambda r:(not r.get("note_en"),r["control"],r["name"]))
    return d


def archive():
    d,history = observations()
    d.update(register())
    d.update(statistics(history))
    d.update(evidence())
    keys = {(r["cik"],r["panel"]) for r in d["prior"]+d["forward"]}
    for k, r in d["overlap"].items():
        assert (k,r["q1"]) in keys and (k,r["fy"]) in keys
    d["content"] = json.loads((ROOT/"content.json").read_text())
    assert len(read("checkpoint")) == 149
    assert all(row.get("en") and row.get("he") for row in
               [d["content"]["decision"],*d["content"]["recommendations"],*d["content"]["limits"],*d["content"]["sources"]])
    check_links(d)
    return d


def generate():
    js = "\n".join((HERE / (s + ".js")).read_text() for s in ("common", "summary", "results", "records", "limits", "finance", "peers", "pending", "navigate"))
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

