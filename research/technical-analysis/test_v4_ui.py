"""Chrome coverage of the V4 comparison and local training interface."""

from threading import Thread

import pytest

from run import server
from test_ui import FixtureJournal, key, screenshot, wait_for
from test_ui import chrome as browser_fixture
from test_v3_ui import FixtureCampaign, open_v3, report
from v4 import Handler

chrome = browser_fixture

V4_MODELS = (
    "regime", "relative", "breadth", "quality", "compression", "peers", "failures",
    "combined", "lightgbm", "xgboost", "catboost", "experts", "vote", "adaptive",
    "bayes", "sigmoid",
)
V3_MODELS = ("logistic", "random_forest", "gradient_boosting", "ensemble")


def result(mode, matched):
    base = report(matched)
    controls = {
        "v1": 0.249, "base": 0.248, "pooled": 0.247, "coin": 0.25,
        **{f"cycle_{i}": 0.245 - i / 1000 for i in range(1, 4)},
        **{f"origin_{i}": 0.255 - i / 1000 for i in range(1, 4)},
        **{f"v3_{name}": 0.247 + i / 1000 for i, name in enumerate(V3_MODELS)},
        **{f"raw_{name}": 0.242 + i / 1000 for i, name in enumerate(V3_MODELS)},
    }
    strongest = "raw_random_forest" if mode == "standard" else "raw_ensemble"
    controls[strongest] = 0.24
    rankings = []
    for i, name in enumerate(V4_MODELS):
        brier = 0.242 + i / 1000
        deltas = {
            control: {"gain": value - brier, "lo": value - brier - 0.004, "hi": value - brier + 0.006}
            for control, value in controls.items()
        }
        if name == "relative":
            deltas.pop("origin_2")
        rankings.append(dict(
            base["rankings"][0], model=name, brier=brier, all_brier=brier + 0.003,
            comparisons=deltas, **deltas[strongest],
            importance={"distance": 0.0, "failure_count": -0.000012, "vol_ratio": 0.00006},
        ))
    return dict(
        base, rankings=rankings, controls=controls, best_control=strongest,
        all_controls={"coin": 0.25, strongest: 0.24},
        diagnosis=[{
            "model": name, "matched": matched,
            "raw_brier": controls[f"raw_{name}"], "calibrated_brier": controls[f"v3_{name}"],
        } for name in V3_MODELS],
    )


@pytest.fixture
def v4_controller():
    legacy = FixtureJournal()
    legacy.pause(3, "single_cycle")
    campaign = FixtureCampaign()
    with server(legacy, 0) as http:
        http.RequestHandlerClass = Handler
        http.campaign = campaign
        thread = Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            yield campaign, legacy, f"http://127.0.0.1:{http.server_port}/"
        finally:
            campaign.release_start.set()
            http.shutdown()
            thread.join(timeout=5)


def choice(js, field, value):
    js(f"""(() => {{
      const field = document.getElementById('{field}');
      field.value = '{value}';
      field.dispatchEvent(new Event('change', {{bubbles: true}}));
    }})()""")


def test_v4_training_actions_use_the_v4_controller(chrome, v4_controller):
    campaign, legacy, url = v4_controller
    command, js = open_v3(chrome, url, 1280, 900)
    assert js("document.title.startsWith('F-014 V4')")
    assert js("document.getElementById('v4-candidates').disabled")
    assert js("document.getElementById('v4-diagnosis').hidden")

    js("document.getElementById('v3-action').focus()")
    key(command, "Enter", "Enter", 13)
    wait_for(lambda: js("document.getElementById('v3-action').textContent === 'Sending request…'"))
    key(command, "Enter", "Enter", 13)
    campaign.release_start.set()
    wait_for(lambda: js("document.getElementById('v3-state').textContent === 'Running'"))
    assert campaign.calls == [("start", {"revision": 0})]
    assert js("document.getElementById('v3-progress').value") == 2
    assert js("document.activeElement.id") == "v3-action"

    key(command, "Enter", "Enter", 13)
    wait_for(lambda: js("document.getElementById('v3-state').textContent === 'Stopping'"))
    campaign.pause()
    wait_for(lambda: js("document.getElementById('v3-action').textContent === 'Resume training'"))
    key(command, "Enter", "Enter", 13)
    wait_for(lambda: js("document.getElementById('v3-state').textContent === 'Running'"))
    assert campaign.calls == [("start", {"revision": 0}), ("stop", {"revision": 1}), ("resume", {"revision": 3})]
    assert legacy.calls == []


def test_v4_rankings_controls_calibration_help_and_redraw(chrome, v4_controller, tmp_path):
    campaign, _, url = v4_controller
    campaign.finish()
    campaign.value.update(
        results={"standard": result("standard", 731), "guarded": result("guarded", 690)},
        historical_gates=dict.fromkeys(V4_MODELS, False),
    )
    command, js = open_v3(chrome, url, 1360, 940)
    first = "document.querySelector('#v3-rankings-table tbody tr:first-child')"
    assert js(f"{first}.querySelector('th').textContent") == "Market regime"
    assert js(f"[...{first}.querySelectorAll('td bdi')].map(x => x.textContent)") == [
        "1", "0.2420", "0.2450", "0.0000", "+0.0050", "-0.0020", "-0.0060 … +0.0040",
    ]
    assert js("document.querySelectorAll('#v3-rankings-table tbody tr').length") == 16
    assert "V3 uncalibrated replay · Random forest" in js(
        "document.getElementById('v3-metrics').textContent"
    )
    assert "731" in js("document.getElementById('v4-diagnosis-content').textContent")
    assert "-0.0080" in js("document.getElementById('v4-diagnosis-content').textContent")
    assert "untouched data is unavailable" in js("document.querySelector('.v3-target').textContent")
    js("document.getElementById('v4-candidates').focus()")
    key(command, "ArrowDown", "ArrowDown", 40)
    wait_for(lambda: js("document.querySelectorAll('#v3-rankings-table tbody tr').length === 7"))

    js("document.querySelector('#v3-controls summary').focus()")
    key(command, "Enter", "Enter", 13)
    assert js("document.getElementById('v3-controls').open")
    assert js("document.getElementById('v4-control').value") == "raw_random_forest"
    assert js("document.getElementById('v4-control').options.length") == 18
    assert "0.2400" in js("document.querySelector('#v3-control-table tbody tr:first-child').textContent")
    assert "—" in js("document.getElementById('v3-control-table').textContent")
    choice(js, "v4-control", "origin_2")
    assert js("[...document.querySelectorAll('#v4-paired-table tbody tr:nth-child(2) td bdi')].map(x => x.textContent)") == ["—", "—"]
    choice(js, "v4-control", "v3_ensemble")
    assert "+0.0080" in js("document.querySelector('#v4-paired-table tbody tr:first-child').textContent")
    choice(js, "v3-model", "failures")
    assert "Past alerts without a gain" in js("document.getElementById('v3-importance-table').textContent")
    js("document.getElementById('help-open').focus()")
    key(command, "Enter", "Enter", 13)
    assert "Choose Standard or Guarded" in js("document.getElementById('help-dialog').textContent")
    key(command, "Escape", "Escape", 27)
    wait_for(lambda: js("document.activeElement.id === 'help-open'"))
    screenshot(command, tmp_path / "v4-desktop-en.png", full=True)

    command(
        "Emulation.setDeviceMetricsOverride", width=390, height=844,
        deviceScaleFactor=1, mobile=True,
    )
    js("document.getElementById('locale').click()")
    wait_for(lambda: js("document.documentElement.dir === 'rtl' && document.title.includes('מחקר איתותים')"))
    assert js(f"{first}.querySelector('th').textContent") == "מצב השוק"
    assert js("document.getElementById('v4-control').value") == "v3_ensemble"
    assert js("document.getElementById('v4-candidates').value") == "families"
    assert js("document.getElementById('v3-model').value") == "failures"
    choice(js, "v3-sample", "guarded")
    assert "690" in js("document.getElementById('v3-metrics').textContent")
    assert "שילוב מודלים" in js("document.getElementById('v3-metrics').textContent")
    assert js("document.documentElement.scrollWidth === innerWidth")
    assert js("""[...document.querySelectorAll(`#v3-rankings-table .table-scroll, #v3-control-table .table-scroll,
       #v4-paired-table .table-scroll, #v4-diagnosis-content .table-scroll`)].every(el => el.scrollWidth === el.clientWidth)""")
    assert "מספר האיתותים הקודמים ללא עלייה" in js("document.getElementById('v3-importance-table').textContent")
    names = [node.get("name", {}).get("value") for node in command("Accessibility.getFullAXTree")["nodes"]]
    assert "השוואה מול" in names
    assert "כיול גרסה 3" in names

    js("document.getElementById('v4-control').focus()")
    control_top = "document.getElementById('v4-control').getBoundingClientRect().top"
    scroll_top = js(control_top)
    campaign.offline = True
    wait_for(lambda: js("!document.getElementById('v3-retry').hidden"))
    assert js("document.activeElement.id") == "v4-control"
    assert js("document.getElementById('v3-controls').open")
    assert abs(js(control_top) - scroll_top) <= 1
    campaign.offline = False
    js("document.getElementById('v3-retry').click()")
    wait_for(lambda: js("document.getElementById('v3-retry').hidden"))

    js("document.getElementById('help-open').focus()")
    key(command, "Enter", "Enter", 13)
    help_text = js("document.getElementById('help-dialog').textContent")
    assert "בחרו מדגם רגיל או מסונן" in help_text
    assert "Choose Standard" not in help_text
    key(command, "Escape", "Escape", 27)
    wait_for(lambda: js("document.activeElement.id === 'help-open'"))
    js("document.querySelector('#v3-archive summary').click()")
    assert "24/12/2026" in js("document.querySelector('.history tbody').textContent")
    screenshot(command, tmp_path / "v4-mobile-he.png", full=True)
