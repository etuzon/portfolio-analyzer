"""Build the bilingual report offline. Run with python -B report/build.py from cycle-16/."""

from collections import Counter
from pathlib import Path
import csv
import json
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def validate(d):
    horizons = {h["id"]: h for h in d["horizons"]}
    assert list(horizons) == ["q1", "current", "future", "long"]
    assert len({(r["h"], r["year"], r["cik"]) for r in d["cases"]}) == len(d["cases"])
    assert Counter(r["h"] for r in d["cases"]) == {
        key: h["attempted"] for key, h in horizons.items()
    }
    for key, h in horizons.items():
        sample = [r for r in d["cases"] if r["h"] == key and r["actual"]]
        assert h["graded"] == len(sample)
        assert h["issuers"] == len({r["cik"] for r in sample})
        assert h["fallback"] == sum(bool(r["fallback"]) for r in sample)
        assert {m["id"] for m in h["methods"]} == {
            "v7", "v6", "q3", "nine", "persistence", "neutral", "mode"
        }
        for m in h["methods"]:
            act = [r["actual"] for r in sample]
            call = ["flat" if m["id"] == "neutral" else r[m["id"]] for r in sample]
            assert set(call + act) <= {"up", "flat", "down"}
            pairs = Counter(zip(call, act))
            assert m["n"] == len(act)
            assert m["hits"] == sum(count for (c, a), count in pairs.items() if c == a)
            assert m["declines"] == act.count("down")
            assert m["misses"] == act.count("down") - pairs["down", "down"]
            assert m["false"] == call.count("down") - pairs["down", "down"]
            assert m["severe"] == pairs["up", "down"] + pairs["down", "up"]
            assert 0 <= m["lo"] <= m["hi"] <= 100
        hits = {m["id"]: m["hits"] for m in h["methods"]}
        for v in h["vs"]:
            assert abs(v["delta"] - (hits["v7"] - hits[v["id"]]) * 100 / h["graded"]) < 0.006
    for r in d["cases"]:
        for link in ("source", "outcome"):
            if r.get(link):
                src = urlsplit(r[link])
                assert src.scheme == "https" and src.hostname and not src.username
    for r in d["factors"]:
        if r["n"]:
            assert 0 <= min(r["hits"], r["baseline"]) <= max(r["hits"], r["baseline"]) <= r["n"]
            assert abs(r["delta"] - (r["hits"] - r["baseline"]) * 100 / r["n"]) < 0.006


def rows(name):
    with (ROOT / f"{name}.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def enrich(d):
    # These warning flags are historical inputs. The band failures are known only at grading.
    ledger = {(r["h"], int(r["year"]), r["cik"]): r for r in rows("ledger")}
    assert len(ledger) == len(d["cases"])
    ids = {r["id"] for r in d["factors"]}
    for case in d["cases"]:
        r = ledger[case["h"], case["year"], case["cik"]]
        assert r["v7"] == case["v7"] and (r["actual"] or None) == case["actual"]
        assert r["axis"] in {"", "growth", "margin", "growth margin"}
        if r["actual"] and r["actual"] != r["v7"]:
            assert r["axis"]
        elif r["axis"]:
            assert r["actual"] == r["v7"] == "flat"
        warnings = r["warnings"].split()
        unknown = r["unknown"].split()
        assert set(warnings).isdisjoint(unknown) and set(warnings + unknown) <= ids
        case.update(warnings=warnings, unknown=unknown, axis=r["axis"])
    legs = {(r["h"],r["method"]):r for r in rows("legs")}
    d["legs"] = []
    for row in rows("leg_contrasts"):
        h, key = row["h"],row["model"]
        values = legs[h,key]
        ctrl = legs[h,row["control"]]
        assert values["n"] == row["n"] == ctrl["n"]
        hits = int(values["hits"]) - int(ctrl["hits"])
        assert hits == int(row["won"]) - int(row["lost"])
        d["legs"].append({
            "h":h, "id":key, "base":row["control"],
            **{field:int(values[field]) for field in ["n", "hits", "misses", "severe", "false"]},
            "delta":float(row["delta"]), "lo":float(row["cross_lo"]), "hi":float(row["cross_hi"]),
        })
    d["ranges"] = {
        r["h"]:{"lo":float(r["cross_lo"]), "hi":float(r["cross_hi"])}
        for r in rows("paired") if r["control"] == "v7_accuracy"
    }
    d["q4"] = {
        r["method"]:{k:int(r[k]) for k in ["attempts","hits","n","misses","declines"]}
        for r in rows("metrics") if r["h"] == "q4"
    }
    d["replay"] = {
        r["h"]:{k:int(v) for k,v in r.items() if k!="h"}
        for r in rows("finance/replay")
    }
    for r in rows("downside"):
        if r["method"] in {"v7", "q3"}:
            continue
        item = next(f for f in d["factors"] if f["h"]==r["h"] and f["id"]==r["method"])
        check = "ownMisses" if r["metric"] == "miss" else "ownFalse"
        assert item[check] == int(r["errors"]) and item["ownN"]==int(r["graded"])
        item[check+"Range"] = {"lo":float(r["cross_lo"]), "hi":float(r["cross_hi"]), "delta":float(r["delta"])}
    d["capital"] = rows("maintenance")
    assert len(d["capital"]) == 21
    for r in d["capital"]:
        for name in ("source", "result"):
            assert r[name].startswith("https://www.sec.gov/Archives/")
    d["commercial"] = []
    for method in ["reported", "organic", "price", "volume", "guide"]:
        matches = [r for r in rows("commercial") if r["method"]==method and r["decline"] and r["warning"]]
        item = dict(id=method, n=len(matches), declines=sum(int(r["decline"]) for r in matches))
        for key in ("warning", "repeat"):
            item[key+"Miss"] = sum(r["decline"]=="1" and r[key]=="0" for r in matches)
            item[key+"False"] = sum(r["decline"]=="0" and r[key]=="1" for r in matches)
        d["commercial"].append(item)
    d["guidance"] = rows("finance/cases")
    assert len(d["guidance"]) == 16
    d["israel"] = [r for r in rows("finance/comparisons")
                   if r["panel"] in ("guidance","history")]
    d["links"] = {r["source"]:r["link"] for r in rows("finance/sources")}
    for link in d["links"].values():
        src = urlsplit(link)
        assert src.scheme == "https" and src.hostname and not src.username
    for c in d["guidance"]:
        assert c["origin"] in d["links"] and c["actual_source"] in d["links"]


def generate():
    d = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    validate(d)
    enrich(d)
    payload = json.dumps(d, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    code = "\n".join(
        (HERE / f"{name}.js").read_text(encoding="utf-8")
        for name in ["common", "overview", "compare", "factors", "cases", "additional", "lessons", "israel", "methods", "render"]
    )
    assert "</script" not in code.lower()
    return (
        (HERE / "base.html").read_text(encoding="utf-8")
        .replace("/*CSS*/", (HERE / "report.css").read_text(encoding="utf-8"))
        .replace("/*CODE*/", code)
        .replace("/*DATA*/", payload.replace("<", r"\u003c"))
    )


if __name__ == "__main__":
    html = generate().encode("utf-8")
    (HERE / "index.html").write_bytes(html)
    print(f"{len(html):,} bytes")
