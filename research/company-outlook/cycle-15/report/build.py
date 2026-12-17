"""Make the standalone Cycle 15 report from local, public research outputs."""

import csv
import json
from math import isfinite
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
CYCLE = HERE.parent


def rows(name):
    with (CYCLE / f"{name}.csv").open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def generate():
    investors = json.loads((CYCLE / "investors.json").read_text(encoding="utf-8"))
    assert {i["owner"] for i in investors} == {"Davidi", "Buffett"}
    for item in investors:
        for language in ("en", "he"):
            for key in ("title", "finding", "test", "limit"):
                assert item[language][key].strip()
        assert item["sources"]
        for citation in item["sources"]:
            link = urlsplit(citation["url"])
            assert link.scheme == "https" and link.hostname and not link.username
            assert citation["en"].strip() and citation["he"].strip()

    power = rows("power")
    for r in power:
        for field in ("spread", "effect", "pairs", "attempts80", "both80"):
            assert isfinite(float(r[field])) and float(r[field]) > 0
        assert int(r["attempts80"]) == (5 * int(r["pairs"]) + 3) // 4
        assert int(r["both80"]) == 2 * int(r["attempts80"])

    capacity = rows("capacity")
    for r in capacity:
        assert int(r["rows"]) >= int(r["issuers"]) >= int(r["manufacturers"]) >= 0
    assert {r["stage"] for r in capacity} >= {"q3", "q3_repeat", "fy", "fy_repeat", "q3_fy"}
    screens = {}
    for r in rows("screens"):
        if r["screen"] in ("raw", "protected"):
            screens.setdefault(r["stage"], {})[r["screen"]] = r
    for r in capacity:
        assert r.items() <= screens[r["stage"]]["protected"].items()
    decline = next(r for r in rows("declines") if
                   (r["gain_pp"], r["discordance_pct"], r["decline_pct"]) == ("5", "25", "20"))
    eps = next(r for r in rows("finance/limits") if r["group"] == "main" and r["id"] == "all")
    stock = {
        r["group"]: r for r in rows("finance/coverage") if r["group"] in ("all", "manufacturing")
    }
    notes = rows("finance/notes")
    assert len(notes) == int(stock["all"]["stock_op_rpo"])
    assert all(r["q1_stock_allocated"] == r["annual_stock_allocated"] == "unknown" for r in notes)
    assert any(r["issuer"] == "Enphase" and r["year"] == "2023" and
               "112.125" in r["scope_and_timing"] for r in notes)
    kdp = next(r for r in rows("finance/bridges") if r["id"] == "KDP" and r["fy"] == "2021")
    enph = next(r for r in rows("finance/originals") if r["cik"] == "0001463101")
    assert (kdp["G"], kdp["A"], kdp["prior_family"], kdp["now_family"]) == ("150", "160", "18", "20")
    assert (enph["finished_2022"], enph["finished_2023"], enph["rpo_now"]) == (
        "104326000", "145617000", "480063000",
    )
    refs = [kdp["prior"], kdp["current"], enph["url_2022"], enph["url_2023"]]
    assert all(url.startswith("https://www.sec.gov/Archives/") for url in refs)
    israel = {}
    for key, filename in (("field", "israel_inputs"), ("measure", "israel_results")):
        for r in rows(filename):
            entry = israel.setdefault(r["company"], {}).setdefault(r["period"], {})
            assert r[key] not in entry and isfinite(float(r["value"]))
            entry[r[key]] = r["value"]
    payload = json.dumps(
        {"owners": investors, "power": power, "screens": screens,
         "eps": eps, "stock": stock, "refs": refs, "decline": decline, "israel": israel},
        separators=(",", ":"), ensure_ascii=False, allow_nan=False,
    ).replace("<", r"\u003c")
    code = (HERE / "report.js").read_text(encoding="utf-8")
    assert "</script" not in code.lower()
    return (
        (HERE / "base.html").read_text(encoding="utf-8")
        .replace("/*CSS*/", (HERE / "report.css").read_text(encoding="utf-8"))
        .replace("/*CODE*/", code)
        .replace("/*DATA*/", payload)
    )


if __name__ == "__main__":
    html = generate()
    (HERE / "index.html").write_bytes(html.encode("utf-8"))
    print(len(html.encode("utf-8")), "bytes")
