"""Exercise the real offline comparison with a disposable Chrome profile."""

from contextlib import contextmanager
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import argparse
import base64
import errno
import json
import shutil
import subprocess
import tempfile
import time
import urllib.request

from websockets.sync.client import connect
from build import generate, load, rows, sample, PERIODS, METHODS, CLASSES

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--screenshots", type=Path)
parser.add_argument("--axe", type=Path)
args = parser.parse_args()
if args.screenshots:
    args.screenshots.mkdir(parents=True, exist_ok=True)
generate(True)
data = load()


def percentage(v):
    return str(Decimal.from_float(v * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def signed(v):
    return ("+" if v > 0 else "") + percentage(v).replace("-", "−")


def check(command, read):
    command("Network.enable")
    command(
        "Network.emulateNetworkConditions",
        dict(offline=True, latency=0, downloadThroughput=0, uploadThroughput=0),
    )
    command("Page.navigate", {"url": (HERE / "index.html").as_uri()})
    for _ in range(150):
        if read('document.querySelectorAll("#metrics tbody tr").length===5'):
            break
        time.sleep(0.05)
    read("document.fonts.ready.then(()=>true)")
    assert read("[phase.value,sample.value,selected]") == ["final", "matched", "next"]

    def key(k, v):
        for typ in ("keyDown", "keyUp"):
            command(
                "Input.dispatchKeyEvent",
                dict(
                    type=typ,
                    key=k,
                    code=k,
                    windowsVirtualKeyCode=v,
                    text="\r" if typ == "keyDown" and k == "Enter" else "",
                ),
            )

    for active in ("language", "phase", "sample", "annual", "fourth", "next", "details"):
        key("Tab", 9)
        assert (
            read(
                "document.activeElement.id||document.activeElement.dataset.outcome||document.activeElement.tagName"
            )
            == active
        ), active
        if active == "language":
            key("Enter", 13)
            assert read("document.documentElement.lang") == "he"
            key("Enter", 13)
        elif active in PERIODS:
            key("Enter", 13)
            assert read("selected") == active, active
            assert read("document.activeElement.dataset.outcome") == active, active
        elif active == "details":
            key("Enter", 13)
            assert read("document.querySelector('details').open")
    if args.axe:
        read(args.axe.read_text() + "\n;true")
    times = []
    violations = []
    scans = 0
    for width in (1280, 966, 886, 720, 686, 581, 547, 430, 390, 320):
        command(
            "Emulation.setDeviceMetricsOverride",
            dict(width=width, height=1150, deviceScaleFactor=1, mobile=False),
        )
        assert read("innerWidth") == width
        for lang in ("en", "he"):
            if read("document.documentElement.lang") != lang:
                state = read("[phase.value,sample.value,selected]")
                read("el('language').click()")
                assert state == read("[phase.value,sample.value,selected]")
            assert read("document.dir") == ("ltr" if lang == "en" else "rtl")
            for period in ("final", "early"):
                records = rows(period + "-grades.csv")
                for scope in ("matched", "full"):
                    read(f"""(()=>{{
                        phase.value='{period}'; phase.dispatchEvent(new Event('change'));
                        sample.value='{scope}'; sample.dispatchEvent(new Event('change'));
                    }})()""")
                    for part in PERIODS:
                        times.append(
                            read(f"""(()=>{{const t=performance.now();
                            document.querySelector('[data-outcome="{part}"]').click();
                            return performance.now()-t}})()""")
                        )
                        selected = data[period][scope][part]
                        cases = sample(records, scope, part)
                        assert read("document.querySelector('[aria-pressed=true]').dataset.outcome") == part
                        assert read("document.querySelector('details').open")
                        assert read("document.documentElement.scrollWidth") <= width
                        overflow = read(
                            """[...document.querySelectorAll('p,h1,h2,h3,div:not(.ruler),section,td,th,button,select,summary,.counts,.head')].filter(e=>e.clientWidth>1&&e.scrollWidth>e.clientWidth+1).map(e=>[e.tagName,e.id,e.innerText.slice(0,40)])"""
                        )
                        assert read("""[...document.querySelectorAll('.ruler span')].every(t=>{
                          const box=t.getBoundingClientRect(), parent=t.closest("section").getBoundingClientRect();
                          return box.left>=parent.left && box.right<=parent.right})""")
                        assert not overflow, (width, lang, period, scope, part, overflow)
                        space = read("""[phase,sample].map(e=>{
                           const c=document.createElement("canvas").getContext("2d");
                           c.font=getComputedStyle(e).font;
                           return e.clientWidth-c.measureText(e.selectedOptions[0].text).width})""")
                        assert min(space) >= 36, (width, lang, period, scope, space)
                        assert read("el('gain').textContent") == signed(selected["gain"])
                        assert all(
                            signed(selected[k]) in read("el('ci').textContent")
                            for k in ("cik_gain_low", "cik_gain_high")
                        )
                        coords = read(
                            """(()=>{const bar=document.querySelector(".ruler"),rect=bar.getBoundingClientRect(),dot=bar.querySelector("b").getBoundingClientRect(),line=bar.querySelector("em").getBoundingClientRect();return [line.left,(dot.left+dot.right)/2,line.right].map(x=>.6*(x-rect.left)/rect.width-.3)})()"""
                        )
                        assert all(
                            abs(x - selected[k]) < 0.001
                            for k, x in zip(("cik_gain_low", "gain", "cik_gain_high"), coords)
                        )
                        marks = read(
                            """[...document.querySelectorAll(".signal")].map(e=>[e.closest("button").dataset.outcome,e.dataset.model,...[...e.querySelectorAll("bdi")].map(b=>b.textContent),e.querySelector("i").getBoundingClientRect().width/e.querySelector(".track").getBoundingClientRect().width])"""
                        )
                        assert len(marks) == 6
                        if width >= 686:
                            for m in ("nine", "third"):
                                heights = read(
                                    f"""[...document.querySelectorAll(".signal.{m} .track")].map(b=>b.getBoundingClientRect().top)"""
                                )
                                assert max(heights) - min(heights) < 1, (width, lang, m, heights)
                        for horizon, model, hits, pct, ratio in marks:
                            d = data[period][scope][horizon]
                            m = d["models"][model]
                            assert (hits, pct) == (
                                f"{m['hits']} / {d['n']}",
                                percentage(m["accuracy"]) + "%",
                            )
                            assert abs(ratio - m["accuracy"]) < 0.0002
                        tables = read(
                            """["metrics","errors"].map(id=>[...el(id).tBodies[0].rows].map(r=>[r.dataset.model,...[...r.querySelectorAll('td')].map(c=>c.textContent)]))"""
                        )
                        assert len(tables[0]) == len(tables[1]) == 5
                        for m, a, b in zip(METHODS, *tables, strict=True):
                            ok = sum(r[part] == r[m] for r in cases)
                            flips = sum({r[part], r[m]} == {"positive", "negative"} for r in cases)
                            assert a[:3] == [m, str(ok), percentage(ok / len(cases)) + "%"] and a[4] == str(
                                flips
                            )
                            assert b[0] == m and b[4:6] == [a[4], a[3]]
                            for i, c in enumerate(CLASSES, 1):
                                actual = [r for r in cases if r[part] == c]
                                assert b[i] == f"{sum(r[m] != c for r in actual)} / {len(actual)}"
                        if (
                            args.screenshots
                            and width in (1280, 720, 390, 320)
                            and period == "final"
                            and part == "next"
                        ):
                            read("window.scrollTo(0,0)")
                            png = command(
                                "Page.captureScreenshot",
                                dict(
                                    format="png",
                                    captureBeyondViewport=True,
                                    clip=dict(
                                        x=0,
                                        y=0,
                                        width=width,
                                        height=read("document.body.scrollHeight"),
                                        scale=1,
                                    ),
                                ),
                            )
                            (args.screenshots / f"{lang}-{scope}-{width}.png").write_bytes(
                                base64.b64decode(png["data"])
                            )
                        if args.axe and width in (1280, 320) and period == "final" and part == "next":
                            result = read(
                                """axe.run(document,{runOnly:{type:"tag",values:["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa"]}}).then(r=>r.violations.map(v=>[v.id,v.nodes.map(n=>n.target)]))"""
                            )
                            if result:
                                violations.append((width, lang, scope, result))
                            scans += 1
    print(
        len(times),
        "offline states. Maximum selection script time",
        round(max(times), 1),
        "ms.",
        scans,
        "axe scans.",
    )
    assert not violations, violations


@contextmanager
def chrome_profile():
    path = Path(tempfile.mkdtemp(prefix="f011-cycle7-chart-"))
    try:
        yield path
    finally:
        # A child can finish writing the profile just after the main process exits.
        for attempt in range(6):
            try:
                shutil.rmtree(path)
                break
            except OSError as exc:
                if exc.errno != errno.ENOTEMPTY or attempt == 5:
                    raise
                time.sleep(0.1 * (attempt + 1))


with chrome_profile() as path:
    browser = subprocess.Popen(
        [
            shutil.which("google-chrome") or shutil.which("chromium"),
            "--headless",
            "--disable-gpu",
            "--no-first-run",
            "--disable-background-networking",
            f"--user-data-dir={path}",
            "--remote-debugging-port=0",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        port_file = path / "DevToolsActivePort"
        for _ in range(150):
            if port_file.exists():
                break
            time.sleep(0.05)
        port = port_file.read_text().splitlines()[0]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list") as request:
            tab = next(item for item in json.load(request) if item["type"] == "page")
        with connect(tab["webSocketDebuggerUrl"]) as ws:
            sequence = 0

            def command(method, params=None):
                global sequence
                sequence += 1
                ws.send(json.dumps(dict(id=sequence, method=method, params=params or {})))
                while True:
                    msg = json.loads(ws.recv(timeout=10))
                    if msg.get("id") == sequence:
                        assert "error" not in msg, msg
                        return msg["result"]

            def read(expression):
                result = command(
                    "Runtime.evaluate", dict(expression=expression, returnByValue=True, awaitPromise=True)
                )
                assert not result.get("exceptionDetails"), result
                return result["result"].get("value")

            check(command, read)
    finally:
        browser.terminate()
        browser.wait(timeout=10)
