"""Browser coverage of the V5 dashboard with representative controller data."""

from threading import Thread

import pytest

from run import server
from test_ui import FixtureJournal, key, screenshot, wait_for
from test_ui import chrome as browser_fixture
from test_v3_ui import FixtureCampaign, open_v3
from test_v4_ui import choice
from test_v4_ui import result as v4_result
from v5 import Handler

chrome = browser_fixture


def result(mode, matched, coverage):
    base = v4_result(mode, matched)
    controls = base["controls"] | {
        row["model"]: row["brier"] for row in base["rankings"]
    }
    controls["compression"] = 0.241
    strongest = min(controls, key=controls.get)
    rankings = []
    for model, brier, importance in (
        ("earnings", 0.244, {"filing_age": 0.000071}),
        ("volatility", 0.245, {"vix_close": 0.000024, "vix_change": -0.000044}),
        ("joint", 0.243, {"filing_age": 0.000071, "vix_close": 0.000024, "vix_change": -0.000044}),
    ):
        comparisons = {
            control: {"gain": value - brier, "lo": value - brier - 0.004, "hi": value - brier + 0.006}
            for control, value in controls.items()
        }
        rankings.append(dict(base["rankings"][0], model=model, brier=brier, all_brier=brier + 0.003,
                             importance=importance, comparisons=comparisons, **comparisons[strongest]))
    return {
        "matched": matched, "eligible": base["eligible"], "coverage": coverage, "rankings": rankings,
        "controls": controls, "all_controls": base["all_controls"] | {"compression": 0.244},
        "best_control": strongest,
    }


@pytest.fixture
def v5_controller():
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


def test_v5_training_controls_and_missing_source_status(chrome, v5_controller):
    campaign, legacy, url = v5_controller
    command, js = open_v3(chrome, url, 1280, 900)
    assert js("document.title.startsWith('F-014 V5')")
    assert js("document.querySelector('#v3-results').hidden")
    assert js("document.querySelector('#v3-sample').disabled")

    js("document.querySelector('#v3-action').focus()")
    key(command, "Enter", "Enter", 13)
    wait_for(lambda: js("document.querySelector('#v3-action').textContent === 'Sending request…'"))
    key(command, "Enter", "Enter", 13)
    campaign.release_start.set()
    wait_for(lambda: js("document.querySelector('#v3-state').textContent === 'Running'"))
    assert campaign.calls == [("start", {"revision": 0})]
    key(command, "Enter", "Enter", 13)
    wait_for(lambda: js("document.querySelector('#v3-state').textContent === 'Stopping'"))
    campaign.pause()
    wait_for(lambda: js("document.querySelector('#v3-action').textContent === 'Resume training'"))
    key(command, "Enter", "Enter", 13)
    wait_for(lambda: js("document.querySelector('#v3-state').textContent === 'Running'"))
    assert campaign.calls == [("start", {"revision": 0}), ("stop", {"revision": 1}), ("resume", {"revision": 3})]
    assert legacy.calls == []

    campaign.value.update(state="blocked", reason="missing_sources")
    wait_for(lambda: js("document.querySelector('#v3-state').textContent === 'Blocked'"))
    assert "SEC filing or Cboe VIX data are unavailable" in js("document.querySelector('#v3-state-note').textContent")
    js("document.querySelector('#locale').click()")
    wait_for(lambda: js("document.querySelector('#v3-state').textContent === 'חסום'"))
    assert "שחזרו את קובצי המקור המאומתים" in js("document.querySelector('#v3-state-note').textContent")


def test_v5_coverage_controls_help_and_retry_in_both_languages(chrome, v5_controller, tmp_path):
    campaign, _, url = v5_controller
    campaign.finish()
    campaign.value.update(
        results={
            "standard": result("standard", 731, {"earnings": 649, "vix": 839, "both": 645}),
            "guarded": result("guarded", 690, {"earnings": 0, "vix": 816, "both": 0}),
        },
        historical_gates=dict.fromkeys(("earnings", "volatility", "joint"), False),
    )
    command, js = open_v3(chrome, url, 1360, 940)
    assert js("[...document.querySelectorAll('#v5-coverage-counts dd')].map(el => el.textContent)") == ["649", "839", "645"]
    assert "850 eligible alerts" in js("document.querySelector('#v5-coverage-note').textContent.replaceAll(/[\\u2066\\u2069]/g, '')")
    assert js("[...document.querySelectorAll('#v3-rankings-table tbody th')].map(el => el.textContent)") == [
        "Earnings filing timing and VIX", "Earnings filing timing", "Market volatility (VIX)",
    ]
    assert js("document.querySelector('#v3-rankings-table tbody tr:first-child td:nth-child(6) bdi').textContent") == "-0.0020"
    assert "Range and volatility compression" in js("document.querySelector('#v4-ranked-control').textContent")
    assert js("document.querySelector('.v3-target').textContent.includes('untouched data is unavailable')")

    js("document.querySelector('#v3-controls summary').focus()")
    key(command, "Enter", "Enter", 13)
    assert js("document.querySelector('#v3-controls').open")
    assert js("document.querySelector('#v4-control').options.length") == 34
    choice(js, "v4-control", "compression")
    assert js("document.querySelector('#v4-control').selectedOptions[0].textContent") == "V4 · Range and volatility compression"
    assert "-0.0020" in js("document.querySelector('#v4-paired-table tbody tr:first-child').textContent")
    choice(js, "v3-sample", "guarded")
    assert js("[...document.querySelectorAll('#v5-coverage-counts dd')].map(el => el.textContent)") == ["0", "816", "0"]
    assert js("document.querySelector('#v4-control').value") == "compression"
    assert "Prior VIX change over 5 sessions (points)" in js("document.querySelector('#v3-importance-table').textContent")

    for width, height in ((1360, 940), (390, 844)):
        command("Emulation.setDeviceMetricsOverride", width=width, height=height,
                deviceScaleFactor=1, mobile=width < 700)
        for lang, title, control, source, help_line in (
            ("en", "Source coverage", "V4 · Range and volatility compression", "Prior results filing", "training medians"),
            ("he", "כיסוי מקורות הנתונים", "גרסה 4 · התכווצות טווח ותנודתיות", "דיווח תוצאות קודם", "בחציון מנתוני האימון"),
        ):
            if js("document.documentElement.lang") != lang:
                js("document.querySelector('#locale').click()")
            wait_for(lambda title=title: js("document.querySelector('#v5-coverage-title').textContent") == title)
            assert js("document.documentElement.dir") == ("ltr" if lang == "en" else "rtl")
            assert js("document.documentElement.scrollWidth === document.documentElement.clientWidth")
            assert js("""[...document.querySelectorAll(`#v3-rankings-table .table-scroll, #v3-control-table .table-scroll,
               #v4-paired-table .table-scroll`)].every(el => el.scrollWidth === el.clientWidth)""")
            assert js("document.querySelector('#v4-control').selectedOptions[0].textContent") == control
            assert js("document.querySelector('#v5-coverage-counts dt').textContent") == source
            assert js("document.querySelector('#v3-sample').value") == "guarded"
            js("document.querySelector('.v5-coverage').scrollIntoView({block: 'center'})")
            screenshot(command, tmp_path / f"v5-{width}-{lang}.png")

            js("document.querySelector('#help-open').focus()")
            key(command, "Enter", "Enter", 13)
            assert js("document.querySelector('#help-dialog').open")
            help_text = js("document.querySelector('#help-dialog').innerText")
            assert help_line in help_text
            assert ("Form 8-K Item 2.02" if lang == "en" else "סעיף 2.02") in help_text
            assert "V3 calibration" not in help_text and "כיול גרסה 3" not in help_text
            key(command, "Escape", "Escape", 27)
            wait_for(lambda: js("document.activeElement.id === 'help-open'"))

    names = [entry.get("name", {}).get("value") for entry in command("Accessibility.getFullAXTree")["nodes"]]
    assert "השוואה מול" in names
    assert "מועמדים" not in names and "כיול גרסה 3" not in names
    js("document.querySelector('#v4-control').focus()")
    control_top = "document.querySelector('#v4-control').getBoundingClientRect().top"
    scroll_top = js(control_top)
    campaign.offline = True
    wait_for(lambda: js("!document.querySelector('#v3-retry').hidden"))
    assert js("document.activeElement.id") == "v4-control"
    assert js("document.querySelector('#v3-controls').open")
    assert abs(js(control_top) - scroll_top) <= 1
    assert js("[...document.querySelectorAll('#v5-coverage-counts dd')].map(el => el.textContent)") == ["0", "816", "0"]
    campaign.offline = False
    js("document.querySelector('#v3-retry').click()")
    wait_for(lambda: js("document.querySelector('#v3-retry').hidden"))
