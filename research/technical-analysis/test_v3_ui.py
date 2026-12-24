"""Browser coverage for the V3 controls and result presentation."""

from threading import Event, Thread

import pytest

from journal import Problem
from run import server
from test_ui import FixtureJournal, key, open_dashboard, screenshot, wait_for
from test_ui import chrome as browser_fixture
from v3 import Handler

chrome = browser_fixture


def report(matched):
    def model(name, brier, importance):
        return {
            "model": name,
            "brier": brier,
            "all_brier": brier + 0.003,
            "gain": 0.242 - brier,
            "lo": -0.018,
            "hi": 0.006,
            "importance": importance,
            "curve": [
                {
                    "year": 2021,
                    "matched": 95,
                    "train_n": 1173,
                    "train_brier": 0.229,
                    "brier": brier,
                    "control_brier": 0.245,
                },
                {
                    "year": 2022,
                    "matched": 0,
                    "train_n": 1659,
                    "train_brier": 0.236,
                    "brier": None,
                    "control_brier": None,
                },
                {
                    "year": 2024,
                    "matched": 140,
                    "train_n": 2361,
                    "train_brier": 0.241,
                    "brier": brier + 0.002,
                    "control_brier": 0.239,
                },
            ],
        }

    return {
        "matched": matched,
        "eligible": 850,
        "gains": 403,
        "best_control": "cycle_3",
        "controls": {"v1": 0.248, "cycle_3": 0.242, "coin": 0.25},
        "rankings": [
            model("logistic", 0.252, {"distance": 0.000011, "body": -0.00001}),
            model(
                "random_forest", 0.248, {"spread": 0.00006, "rsi": 0, "gap": -0.000012}
            ),
        ],
    }


class FixtureCampaign:
    def __init__(self):
        self.value = {
            "state": "idle",
            "revision": 0,
            "stage": None,
            "reason": None,
            "mode": None,
            "year": None,
            "total": 12,
            "done": 0,
            "results": None,
        }
        self.calls = []
        self.release_start = Event()
        self.stale = False
        self.offline = False

    def status(self):
        if self.offline:
            raise Problem("internal")
        return dict(
            self.value,
            can_start=self.value["state"] == "idle",
            can_resume=self.value["state"] == "paused",
            can_stop=self.value["state"] == "running",
        )

    def change(self, action, body):
        self.calls.append((action, body))
        assert body == {"revision": self.value["revision"]}
        assert action in ("start", "stop", "resume")
        if action == "start":
            assert self.release_start.wait(timeout=6)
        self.value["revision"] += 1
        if self.stale:
            self.stale = False
            raise Problem("stale")
        if action == "stop":
            self.value.update(state="stopping")
        else:
            self.value.update(state="running", stage="model", reason=None)
            self.value.update(done=2, mode="standard", year=2023)

    def pause(self):
        self.value.update(
            state="paused", reason="user_stop", revision=self.value["revision"] + 1
        )

    def finish(self):
        self.value.update(
            state="finished",
            reason="no_untouched",
            stage="director",
            done=12,
            mode=None,
            year=None,
            results={"standard": report(731), "guarded": report(690)},
            historical_gates={"logistic": False, "random_forest": False},
        )


@pytest.fixture
def v3_controller():
    legacy = FixtureJournal()
    legacy.pause(2, "single_cycle")
    campaign = FixtureCampaign()
    with server(legacy, 0) as http:
        http.RequestHandlerClass = Handler
        http.campaign = campaign
        thread = Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            yield campaign, f"http://127.0.0.1:{http.server_port}/"
        finally:
            campaign.release_start.set()
            http.shutdown()
            thread.join(timeout=5)


def open_v3(chrome, url, width, height):
    command, js = open_dashboard(chrome, url, width, height)
    wait_for(
        lambda: js(
            "document.querySelector('#v3-connection')?.dataset.tone === 'online'"
        )
    )
    return command, js


def test_training_keyboard_pending_revision_and_reconnect(chrome, v3_controller):
    campaign, url = v3_controller
    command, js = open_v3(chrome, url, 1280, 900)
    assert js("document.title.startsWith('F-014 V3')")
    assert js("document.getElementById('v3-action').textContent") == "Start training"
    js("document.getElementById('v3-action').focus()")
    key(command, "Enter", "Enter", 13)
    wait_for(
        lambda: js(
            "document.getElementById('v3-action').textContent === 'Sending request…'"
        )
    )
    key(command, "Enter", "Enter", 13)
    campaign.release_start.set()
    wait_for(
        lambda: js("document.getElementById('v3-state').textContent === 'Running'")
    )
    assert campaign.calls == [("start", {"revision": 0})]
    assert js("document.getElementById('v3-progress').value") == 2
    assert js("document.activeElement.id") == "v3-action"
    assert "2023" in js("document.getElementById('v3-stage').textContent")

    campaign.stale = True
    key(command, "Enter", "Enter", 13)
    wait_for(
        lambda: js(
            "document.getElementById('v3-notice').textContent.includes('Training status changed')"
        )
    )
    wait_for(
        lambda: js("document.querySelector('#v3-action[aria-disabled=false]') !== null")
    )
    key(command, "Enter", "Enter", 13)
    wait_for(
        lambda: js("document.getElementById('v3-state').textContent === 'Stopping'")
    )
    assert campaign.calls[-2:] == [("stop", {"revision": 1}), ("stop", {"revision": 2})]
    assert js("document.activeElement.id") == "v3-action"
    assert (
        js("document.getElementById('v3-action').getAttribute('aria-disabled')")
        == "true"
    )

    campaign.pause()
    wait_for(
        lambda: js(
            "document.getElementById('v3-action').textContent === 'Resume training'"
        )
    )
    campaign.offline = True
    wait_for(lambda: js("!document.getElementById('v3-retry').hidden"))
    assert (
        js("document.getElementById('v3-action').getAttribute('aria-disabled')")
        == "true"
    )
    assert js("document.getElementById('v3-progress').value") == 2
    campaign.offline = False
    js("document.getElementById('v3-retry').focus()")
    key(command, "Enter", "Enter", 13)
    wait_for(
        lambda: js(
            "document.getElementById('v3-retry').hidden && document.activeElement.id === 'v3-action'"
        )
    )
    key(command, "Enter", "Enter", 13)
    wait_for(
        lambda: js("document.getElementById('v3-state').textContent === 'Running'")
    )
    assert campaign.calls[-1] == ("resume", {"revision": 4})


def test_comparisons_charts_help_and_archived_v2_mobile_hebrew(
    chrome, v3_controller, tmp_path
):
    campaign, url = v3_controller
    campaign.finish()
    command, js = open_v3(chrome, url, 1360, 940)
    assert (
        js("document.querySelector('#v3-rankings-table tbody tr td').textContent")
        == "Random forest"
    )
    assert (
        js(
            "document.querySelector('#v3-rankings-table tbody tr td:nth-child(3) bdi').textContent"
        )
        == "0.2480"
    )
    assert (
        js(
            "document.querySelector('#v3-history-table tbody tr:nth-child(2) td:nth-child(3) bdi').textContent"
        )
        == "—"
    )
    assert (
        js(
            "document.querySelector('#v3-curve-table tbody tr:first-child td bdi').textContent"
        )
        == "1,173"
    )
    assert (
        js(
            "document.querySelector('#v3-importance-table [data-sign=negative]').offsetWidth"
        )
        > 0
    )
    assert js("""document.querySelectorAll('#v3-dashboard canvas').length === 2 &&
      [...document.querySelectorAll('#v3-dashboard canvas')].every(canvas => canvas.width > 300 &&
        canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data.some(x => x))""")
    assert js(
        "document.getElementById('v3-rankings-verdict').textContent.includes('No candidate')"
    )
    screenshot(command, tmp_path / "v3-desktop-en.png", full=True)

    command(
        "Emulation.setDeviceMetricsOverride",
        width=390,
        height=844,
        deviceScaleFactor=1,
        mobile=True,
    )
    js("document.getElementById('locale').click()")
    wait_for(
        lambda: js(
            "document.title.includes('מחקר איתותים') && document.documentElement.dir === 'rtl'"
        )
    )
    assert js("document.documentElement.scrollWidth === innerWidth")
    assert js("""(() => {
      const rankings = document.querySelector('#v3-rankings-table .table-scroll');
      return rankings.scrollWidth === rankings.clientWidth;
    })()""")
    assert js(
        "document.getElementById('v3-state-note').textContent.includes('היעד דורש נתונים')"
    )
    assert (
        js("document.querySelector('#v3-rankings-table tbody tr td').textContent")
        == "יער אקראי"
    )
    assert (
        js(
            "document.querySelector('#v3-history-chart canvas').getBoundingClientRect().width"
        )
        > 240
    )
    js("""for (const [id, value] of [['v3-sample','guarded'], ['v3-model','logistic']]) {
      const field = document.getElementById(id);
      field.value = value;
      field.dispatchEvent(new Event('change'));
    }
    document.querySelector('#v3-curve-table').parentElement.open = true;
    document.getElementById('v3-model').focus()""")
    assert "690" in js("document.getElementById('v3-metrics').textContent")
    assert "-0.00001" in js(
        "document.getElementById('v3-importance-table').textContent"
    )
    js("document.querySelector('#v3-curve-table').parentElement.scrollIntoView()")
    chart_top = "document.querySelector('#v3-curve-table').parentElement.getBoundingClientRect().top"
    scroll = js(chart_top)
    campaign.offline = True
    wait_for(lambda: js("!document.getElementById('v3-retry').hidden"))
    assert js("!document.getElementById('v3-results').hidden")
    assert js("document.getElementById('v3-model').value") == "logistic"
    assert js("document.activeElement.id") == "v3-model"
    assert js("document.querySelector('#v3-curve-table').parentElement.open")
    assert abs(js(chart_top) - scroll) <= 1
    assert "מוצגים ההתקדמות והתוצאות" in js(
        "document.getElementById('v3-notice').textContent"
    )
    screenshot(command, tmp_path / "v3-mobile-he.png", full=True)
    assert js("document.documentElement.scrollWidth === innerWidth")

    js("document.getElementById('help-open').focus()")
    key(command, "Enter", "Enter", 13)
    assert "התחלה, עצירה וחידוש של אימון" in js(
        "document.getElementById('help-dialog').textContent"
    )
    key(command, "Escape", "Escape", 27)
    wait_for(lambda: js("document.activeElement.id === 'help-open'"))
    js("document.querySelector('#v3-archive summary').click()")
    assert (
        js("document.querySelector('.history tbody tr td bdi').textContent")
        == "24/12/2026"
    )
    names = [
        node.get("name", {}).get("value")
        for node in command("Accessibility.getFullAXTree")["nodes"]
    ]
    assert "היסטוריית ציוני ברייר" in names
    assert "תצפיות באימון" in names
