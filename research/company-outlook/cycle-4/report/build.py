"""Keep the offline comparison tied to the paired research results."""
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
STATS = ("n","hits","accuracy","positive_actual","positive_fn","negative_actual","negative_fn",
         "neutral_actual","neutral_fn","reversals","balanced_accuracy","macro_f1")
DIFF = ("changed","corrected","spoiled","cik_clusters","cik_gain_low","gain","cik_gain_high")
METHODS = {"v6","margin_peers","neutral","persistence"}


def load():
    with (HERE.parent / "robustness.csv").open() as fp:
        results = {(r["phase"], r["sample"], r["model"]): r for r in csv.DictReader(fp)
                   if r["sample"] in ("all","no_RBI_selected")}
    for phase in ["early","final"]:
        with (HERE.parent / f"{phase}-sensitivity.csv").open() as fp:
            for row in csv.DictReader(fp):
                if row["dimension"] in ("unseen_group","changed_set") and row["value"] == "1":
                    results[phase,row["dimension"],row["model"]] = row
    data = {}
    for (phase, group, model), row in results.items():
        block = data.setdefault(phase,{}).setdefault(group,{})
        fields = STATS + (DIFF if model=="margin_peers" else ())
        block[model] = {k:json.loads(row[k]) for k in fields}
    for phase, groups in data.items():
        assert len(groups)==4
        for group, methods in groups.items():
            assert set(methods)==METHODS and len({m["n"] for m in methods.values()})==1
            margin = methods["margin_peers"]
            assert -.2<=margin["cik_gain_low"]<=0<=margin["cik_gain_high"]<=.2
        with (HERE.parent / f"{phase}-grades.csv").open() as fp:
            grades = list(csv.DictReader(fp))
        assert sum(bool(r["actual"]) for r in grades)==groups["all"]["v6"]["n"]
        groups["all"]["v6"]["issued"] = len(grades)
    return data,results


def build():
    data,_ = load()
    page = HERE / "index.html"
    before = page.read_text()
    left, content = before.split('<script type="application/json" id="data">')
    right = content.split("</script>", 1)[1]
    body = json.dumps(data, separators=(",", ":"), allow_nan=False,sort_keys=True)
    after = left + '<script type="application/json" id="data">' + body + "</script>" + right
    if "--check" in sys.argv:
        assert before==after, "Rebuild the chart from the checked CSVs"
    else:
        page.write_text(after)


if __name__=="__main__":
    build()
