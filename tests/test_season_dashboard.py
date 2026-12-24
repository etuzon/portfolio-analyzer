"""Read-only public dashboard, using the isolated browser and no operational inputs."""
from datetime import date
from pathlib import Path
import json
import re

import pytest

from isolated_runtime import require_pytest_runtime

require_pytest_runtime()

from test_native_account_history_qa import chromium

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/outlook-acceptance"


@pytest.mark.parametrize("width", [390, 1440])
def test_readiness_views_match_frozen_schedule(chromium, width):
    command, evaluate = chromium
    command("Emulation.setDeviceMetricsOverride", dict(width=width, height=900, deviceScaleFactor=1, mobile=False))
    html = (DOCS / "readiness.html").read_text()
    evaluate("document.open();document.write(" + json.dumps(html) + ");document.close()")
    assert evaluate("document.documentElement.scrollWidth<=innerWidth")
    records = evaluate("rows.map(r=>Array.from(r.cells,c=>c.textContent))")
    schedule = json.loads((DOCS / "calendar.json").read_bytes())
    assert len(records) == len(schedule) == 30
    def display(s):
        return date.fromisoformat(s).strftime("%d/%m/%Y")
    for r, w in zip(records, schedule):
        assert r[0] == w["key"]
        assert r[2:] == [str(w["count"]), display(w["open"]) if w["open"] else "After recording",
                         display(w["close"]), display(w["earliest_certification"]) if w["earliest_certification"] else "Never"]
    for group, counts in {"all": [30, 2111, 3], "active": [4, 151, 0], "annual": [4, 341, 0],
                          "january": [4, 377, 1], "q1": [8, 241, 0], "june": [13, 618, 2],
                          "supplement": [3, 0, 3]}.items():
        result = evaluate(f"""view.focus();view.value='{group}';view.dispatchEvent(new Event('change'));
            [rows.filter(r=>!r.hidden).length,document.getElementById('totals').textContent,
             document.activeElement===view,document.documentElement.scrollWidth<=innerWidth]""")
        assert result == [counts[0], f"{counts[0]} windows · {counts[1]:,} original calls · {counts[2]} supplemental windows",
                          True, True]
    assert "Blocked for live operation" in evaluate("document.body.innerText")
    assert evaluate("performance.getEntriesByType('resource').length") == 0


def test_in_app_help_maps_the_new_custody_warning():
    en = re.search(r"<p>(The calendar shows deadlines.*?)</p>", (ROOT / "web/index.html").read_text()).group(1)
    assert "missing originals and alerts" in en
    js = (ROOT / "web/i18n.js").read_text()
    assert '"' + en + '": "לוח המועדים' in js and "סריקה מוצלחת אינה מוכיחה" in js
