"""Publish an offline HTML file from the local, already graded Cycle 19 study."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
FACTORS = ("wrate crate wrtyrate baddebt assetcur warranty netwrite absorption provision "
           "reserve arload payments reestimate standardrate assetloss remaining unbilled "
           "debtgap rentgap creditgap intrate overhead gross salesdown fixed").split()
BENCH = "v6 v7 early stream q3own nineown annual frequency sectorcall always never".split()


def read(name, columns=None):
    with (BASE / (name + ".csv")).open(encoding="utf-8", newline="") as file:
        records = list(csv.DictReader(file))
    if columns:
        records = [{field: row[field] for field in columns.split()} for row in records]
    return records


def load_json(name, default):
    path = BASE / (name + ".json")
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


def snapshot():
    ledger = read("ledger")
    assert len(ledger) == 3100
    annual = [r for r in ledger if r["horizon"] == "future"]
    common = [r for r in annual if r["actual"] and r["v6"] and r["q3own"]]
    quiet = [r for r in common if r["v6"] == r["q3own"] == "0"]
    assert (len(annual), len(common), len(quiet)) == (781, 665, 237)
    assert [sum(r[k] == "1" for r in quiet) for k in ["actual", "severe"]] == [98, 13]
    # Storing each decision's shared metadata once keeps the standalone file small.
    same = "cik year name sector cluster decision filed accepted url prev_url reasons quarter_pp fixed_pp".split()
    core = {}
    for row in ledger:
        key = row["cik"], row["year"]
        values = {k: row.pop(k) for k in same}
        assert core.setdefault(key, values) == values
        row.update(cik=key[0], year=key[1])
    tables = dict(core=list(core.values()), ledger=ledger)
    for name in ("baseline pairs common overlay coverage selective scope quality residual "
                 "errors secondary native returns return_summary notes inputs timeline causes severe_timing stations station_check swings").split():
        tables[name] = read(name)
    tables["memory"] = [row for row in read("memory") if row["mode"] == "silent" and row["reference"] == "either"]
    tables["us_checks"] = read("finance/us_checks")
    tables["revisit"] = read("revisit")
    hebrew = dict(line.split(" ", 1) for line in (HERE / "revisit-he.txt").read_text(encoding="utf-8").splitlines())
    for row in tables["revisit"]:
        if row["row_id"] not in hebrew:
            assert row["check"].startswith("Concordant non-event.")
        row["check_he"] = hebrew.get(row["row_id"], "המדדים הסכימו ולא הייתה שחיקה. אין התרעה נוספת להסביר.")
    tables["slices"] = read("slices", "axis value method n tp fp fn tn severe_misses accuracy delta")
    tables["omit"] = read("omit", "exclude value method reference n tp fp gained lost added removed severe_gained severe_lost delta")
    for name in ("graded", "metrics", "checks", "paired"):
        tables["au_" + name] = read("qa/challenge/" + name)
    for name in ("results", "predictions", "outcomes"):
        tables["il_" + name] = read("finance/" + name)
    data = {
        "bench": BENCH, "methods": FACTORS,
        "factors": load_json("factors", {}),
        "stories": {k: load_json(path, []) for k, path in
                    [("israel", "finance/cases"), ("investors", "investors/cases"), ("severe", "severe")]},
        "tables": {k: [list(rows[0]), *[list(row.values()) for row in rows]]
                   for k, rows in tables.items()},
    }
    assert len(data["stories"]["severe"]) == 13
    assert set(data["factors"]) == set(FACTORS + ["sectorcall"])
    assert len(tables["stations"]) == 26 and len(tables["swings"]) == 3
    assert all(any(href == r["release"] for card in data["stories"]["severe"]
                   for _, href in card["links"]) for r in read("qa/news"))
    assert len(tables["revisit"]) == 69
    assert len(tables["au_graded"]) == 38
    assert len(tables["returns"]) == 23
    return data


def build():
    data = snapshot()
    payload = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("<", r"\u003c")
    page = """<!doctype html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Company Outlook · Cycle 19</title>
<style>__CSS__</style>
</head>
<body>
<a id="skip" href="#main">Skip to content</a>
<header></header>
<main id="main" tabindex="-1"><noscript>Enable JavaScript to view this offline report. <span lang="he" dir="rtl">יש להפעיל JavaScript כדי לקרוא את הדוח המקומי.</span></noscript></main>
<footer></footer>
<script id="data" type="application/json">__JSON__</script>
<script>__JS__</script>
</body>
</html>
"""
    page = page.replace("__CSS__", (HERE / "style.css").read_text(encoding="utf-8"))
    page = page.replace("__JS__", (HERE / "report.js").read_text(encoding="utf-8"))
    (HERE / "index.html").write_text(page.replace("__JSON__", payload), encoding="utf-8")
    print("Built index.html", len(payload), "data characters.", len(data["factors"]),
          "factor descriptions.", len(data["stories"]["severe"]), "severe cases.")


if __name__ == "__main__":
    build()
