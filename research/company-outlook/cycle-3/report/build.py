"""Update or check only the six paired comparisons inline in index.html."""
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FIELDS = ("n", "hits", "accuracy", "positive_actual", "positive_fn", "negative_actual", "negative_fn",
          "neutral_actual", "neutral_fn", "reversals", "balanced_accuracy", "macro_f1")
CASH = ("changed", "corrected", "spoiled", "cik_clusters", "cik_gain_low", "gain", "cik_gain_high")
data = {}
with (HERE.parent / "review-metrics.csv").open() as fp:
    for r in csv.DictReader(fp):
        sample = data.setdefault(r["phase"], {}).setdefault(r["sample"], {})
        cols = FIELDS + (CASH if r["model"] == "cash" else ())
        sample[r["model"]] = {k: json.loads(r[k]) for k in cols}
assert len(data) == 2 and all(len(samples) == 3 for samples in data.values())
page = HERE / "index.html"
before = page.read_text()
left, content = before.split('<script type="application/json" id="data">')
right = content.split("</script>", 1)[1]
body = json.dumps(data, separators=(",", ":"), allow_nan=False)
output = left + '<script type="application/json" id="data">' + body + "</script>" + right
if "--check" in sys.argv:
    assert output == before, "Rebuild the report after updating its source"
else:
    page.write_text(output)
