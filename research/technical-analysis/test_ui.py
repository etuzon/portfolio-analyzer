"""Exercise the local renderer and HTTP contract using synthetic cycle evidence."""

import io
import json
import shutil
import subprocess
from base64 import b64decode
from threading import Thread
from time import monotonic, sleep
from urllib.request import urlopen
from zipfile import ZipFile

import pytest
from journal import Problem, initial
from run import server


def cycle(number):
    cell = {
        "run": "standard",
        "side": "above",
        "sessions": 5,
        "starts": 15334,
        "alerts": 4098,
        "gains": 2160,
        "eligible": 1000,
        "matched": 900,
        "matched_gains": 486,
        "coverage": 0.9,
        "observed": 0.54,
        "tickers": 85,
        "blocks": 19,
        "supported": True,
        "v2_brier": 0.246,
        "v1_brier": 0.25,
        "base_brier": 0.242,
        "origin_model_brier": 0.25,
        "gain_vs_v1": 0.004,
        "gain_vs_v1_lo": -0.0012,
        "gain_vs_v1_hi": 0.0095,
        "gain_vs_base": -0.004,
        "gain_vs_base_lo": -0.013,
        "gain_vs_base_hi": 0.001,
        "gain_vs_origin_model": -0.000031,
        "gain_vs_origin_model_lo": -0.001,
        "gain_vs_origin_model_hi": 0.009,
        "v2_ece": 0.032,
        "v2_bias": -0.003,
    }
    sparse = dict(
        cell,
        run="guarded",
        side="below",
        sessions=60,
        supported=False,
        matched=0,
        observed=None,
        v2_brier=None,
        gain_vs_v1=None,
        gain_vs_base=None,
        gain_vs_origin_model=None,
    )
    return {
        "cycle": number,
        "model": "logistic" if number == 1 else "random_forest",
        "completed": "2026-12-24T17:49:00Z",
        "audit": "passed",
        "action": "redirect",
        "reason": "no_gain",
        "improved": False,
        "metrics": [cell, sparse],
        "prior": {"cycle": 1, "n": 900, "gain": -0.001, "lo": -0.0031, "hi": 0.0021} if number > 1 else None,
        "notes": {
            "research": "Synthetic research note",
            "qa": "Independent replay",
            "director": "Further testing was redirected.",
        },
        "command": "./.venv/bin/python research/technical-analysis/run.py reproduce 1",
    }


class FixtureJournal:
    def __init__(self):
        self.value = initial()
        self.calls = []
        self.offline = False

    def status(self):
        if self.offline:
            raise Problem("internal")
        state = self.value["state"]
        return dict(
            self.value,
            dataset={"name": "sample_historical_prices.csv", "available": True},
            plans=[{"cycle": 1, "model": "logistic", "hypothesis": "Synthetic hypothesis"}],
            codex_available=True,
            can_start=state == "idle",
            can_stop=state == "running",
            can_resume=state == "paused",
        )

    def change(self, action, body):
        self.calls.append((action, body))
        assert body["revision"] == self.value["revision"]
        self.value["revision"] += 1
        if action == "stop":
            self.value.update(state="stopping")
        else:
            self.value.update(
                state="running",
                stage="audit",
                active_cycle=len(self.value["cycles"]) + 1,
                auto=body["auto"],
                codex=body["codex"],
                reason=None,
            )

    def archive(self, number):
        self.calls.append(("zip", number))
        data = io.BytesIO()
        with ZipFile(data, "w") as artifact:
            artifact.writestr("report.md", "# Synthetic cycle")
        return data.getvalue()

    def pause(self, number, reason):
        self.value.update(
            state="paused",
            active_cycle=None,
            stage=None,
            reason=reason,
            revision=self.value["revision"] + 1,
            cycles=[cycle(i) for i in range(1, number + 1)],
        )


@pytest.fixture
def controller():
    journal = FixtureJournal()
    with server(journal, 0) as http:
        thread = Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            yield journal, f"http://127.0.0.1:{http.server_port}/"
        finally:
            http.shutdown()
            thread.join(timeout=5)


def wait_for(check, timeout=7):
    deadline = monotonic() + timeout
    while monotonic() < deadline:
        output = check()
        if output:
            return output
        sleep(0.06)
    pytest.fail("Browser did not reach the expected state")


@pytest.fixture
def chrome(tmp_path):
    executable = shutil.which("google-chrome") or shutil.which("chromium")
    if not executable:
        pytest.skip("Chromium is required for standalone UI checks")
    client = pytest.importorskip("websockets.sync.client")
    profile = tmp_path / "browser-profile"
    with subprocess.Popen(
        [
            executable,
            "--headless",
            "--no-sandbox",
            "--disable-gpu",
            "--disable-background-networking",
            "--no-proxy-server",
            "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
            f"--user-data-dir={profile}",
            "--remote-debugging-port=0",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ) as browser:
        try:
            marker = wait_for(
                lambda: (
                    profile.joinpath("DevToolsActivePort")
                    if profile.joinpath("DevToolsActivePort").exists()
                    else None
                )
            )
            port = marker.read_text().splitlines()[0]
            with urlopen(f"http://127.0.0.1:{port}/json/list", timeout=5) as response:
                target = next(item for item in json.load(response) if item["type"] == "page")
            with client.connect(target["webSocketDebuggerUrl"]) as socket:
                serial = 0

                def command(method, **params):
                    nonlocal serial
                    serial += 1
                    socket.send(json.dumps({"id": serial, "method": method, "params": params}))
                    while True:
                        message = json.loads(socket.recv(timeout=10))
                        if message.get("id") == serial:
                            assert "error" not in message, message
                            return message["result"]

                def evaluate(expression):
                    result = command(
                        "Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=True
                    )
                    assert "exceptionDetails" not in result, result
                    return result["result"].get("value")

                yield command, evaluate
        finally:
            browser.terminate()
            try:
                browser.wait(timeout=5)
            except subprocess.TimeoutExpired:
                browser.kill()


def key(command, name, code, virtual):
    params = {"key": name, "code": code, "windowsVirtualKeyCode": virtual}
    command(
        "Input.dispatchKeyEvent",
        type="keyDown",
        **params,
        **({"text": "\r", "unmodifiedText": "\r"} if name == "Enter" else {}),
    )
    command("Input.dispatchKeyEvent", type="keyUp", **params)


def open_dashboard(chrome, url, width, height):
    command, evaluate = chrome
    command(
        "Emulation.setDeviceMetricsOverride",
        width=width,
        height=height,
        deviceScaleFactor=1,
        mobile=width < 700,
    )
    command("Page.navigate", url=url)
    wait_for(
        lambda: evaluate("document.getElementById('connection-text')?.textContent.includes('connected')")
    )
    return command, evaluate


def screenshot(command, filename, full=False):
    capture = {"format": "png"}
    if full:
        bounds = command("Page.getLayoutMetrics")["cssContentSize"]
        capture.update(
            captureBeyondViewport=True,
            clip={
                "x": bounds["x"],
                "y": bounds["y"],
                "width": bounds["width"],
                "height": bounds["height"],
                "scale": 1,
            },
        )
    filename.write_bytes(b64decode(command("Page.captureScreenshot", **capture)["data"]))


def test_keyboard_run_stop_resume_and_retry(chrome, controller, tmp_path):
    journal, url = controller
    command, js = open_dashboard(chrome, url, 1360, 950)
    js("document.getElementById('help-open').focus()")
    key(command, "Enter", "Enter", 13)
    assert js("document.getElementById('help-dialog').open")
    key(command, "Escape", "Escape", 27)
    wait_for(lambda: js("document.activeElement.id === 'help-open'"))
    js("document.querySelector('input[value=auto]').focus()")
    key(command, "ArrowLeft", "ArrowLeft", 37)
    assert js("document.querySelector('input[name=mode]:checked').value") == "one"
    js("document.getElementById('run-action').focus()")
    key(command, "Enter", "Enter", 13)
    wait_for(lambda: js("document.querySelector('#steps [aria-current]')?.dataset.stage === 'audit'"))
    assert journal.calls[0] == ("start", {"revision": 0, "auto": False, "codex": False})
    assert js("document.activeElement.id") == "run-action"
    key(command, "Enter", "Enter", 13)
    wait_for(lambda: js("document.getElementById('run-status').textContent === 'Stopping after cycle'"))
    assert journal.calls[1] == ("stop", {"revision": 1})
    assert js("document.getElementById('run-action').getAttribute('aria-disabled')") == "true"
    journal.pause(1, "user_stop")
    wait_for(lambda: js("document.getElementById('run-action').textContent === 'Resume research'"))
    screenshot(command, tmp_path / "desktop-en.png", full=True)
    command("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(tmp_path))
    js("document.querySelector('#review .download').click()")
    wait_for(lambda: tmp_path.joinpath("f014-v2-cycle-1.zip").exists())
    with ZipFile(tmp_path / "f014-v2-cycle-1.zip") as archive:
        assert archive.read("report.md") == b"# Synthetic cycle"
    journal.offline = True
    wait_for(lambda: js("!document.getElementById('retry').hidden"))
    assert js("document.getElementById('run-action').getAttribute('aria-disabled')") == "true"
    assert js("!document.getElementById('evidence-content').hidden")
    journal.offline = False
    js("document.getElementById('retry').click()")
    wait_for(lambda: js("document.getElementById('retry').hidden"))
    js("document.querySelector('input[value=auto]').click()")
    js("document.getElementById('run-action').click()")
    wait_for(lambda: len(journal.calls) == 4)
    assert journal.calls[-1] == ("resume", {"revision": 3, "auto": True, "codex": False})


def test_mobile_hebrew_matched_comparisons_and_focus(chrome, controller, tmp_path):
    journal, url = controller
    journal.pause(2, "single_cycle")
    command, js = open_dashboard(chrome, url, 390, 844)
    js("document.getElementById('locale').click()")
    assert js("document.documentElement.dir") == "rtl"
    assert "מחקר איתותים טכניים" in js("document.title")
    assert js("document.documentElement.scrollWidth === innerWidth")
    assert js("document.querySelector('.history tbody tr td bdi').textContent") == "24/12/2026"
    assert js("document.querySelector('.history .history-button').getBoundingClientRect().x >= 0")
    assert js("document.querySelector('#comparison-table tbody tr .number').textContent") == "0.2460"
    assert "-0.0040" in js("document.querySelector('#comparison-table tbody').textContent")
    assert "-0.000031" in js("document.querySelector('#comparison-table tbody').textContent")
    assert "900" in js("document.getElementById('previous-comparison').textContent")
    assert js("document.querySelector('#interval-figure .point').getBoundingClientRect().width") > 0
    screenshot(command, tmp_path / "mobile-he.png", full=True)
    js("""for (const [id, value] of [['sample','guarded'],['side','below'],['horizon','60']]) {
      const field = document.getElementById(id);
      field.value = value;
      field.dispatchEvent(new Event('change'));
    }""")
    assert js("!document.getElementById('support-note').hidden")
    assert js("document.getElementById('previous-comparison').hidden")
    assert js("document.querySelector('#comparison-table tbody tr .number').textContent") == "—"
    js("document.querySelector('[data-view-cycle=\"1\"]').click()")
    assert js("document.getElementById('cycle-pick').value") == "1"
    assert js("document.activeElement.id") == "evidence-title"
    js("document.querySelector('#diagnostics summary').click(); document.getElementById('horizon').focus()")
    journal.pause(3, "single_cycle")
    wait_for(lambda: js("document.getElementById('cycle-count').textContent").startswith("3"))
    assert js("document.querySelector('#diagnostics').open")
    assert js("document.activeElement.id") == "horizon"
    assert js("document.getElementById('cycle-pick').value") == "1"
    names = [node.get("name", {}).get("value") for node in command("Accessibility.getFullAXTree")["nodes"]]
    assert "ימי מסחר" in names
    assert "הורדת ראיות עבור מחזור 1 (ZIP)" in names
