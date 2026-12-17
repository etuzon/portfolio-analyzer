"""Verify all report states against annual outcomes in a disposable offline Chrome session."""
import base64
from contextlib import contextmanager
import csv
import errno
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

from websockets.sync.client import connect

HERE = Path(__file__).resolve().parent
OUTPUT = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if OUTPUT:
    OUTPUT.mkdir(parents=True, exist_ok=True)
with (HERE.parent / "annual-review.csv").open() as fp:
    records = list(csv.DictReader(fp))
from build import load
summaries = {(p,g):r for (p,g,m),r in load()[1].items() if m == "cash_persistence"}
subprocess.run([sys.executable, str(HERE / "build.py"), "--check"], check=True)


def check(command, read):
    command("Network.enable")
    command("Network.emulateNetworkConditions", dict(offline=True, latency=0, downloadThroughput=0, uploadThroughput=0))
    command("Page.navigate", {"url": (HERE / "index.html").as_uri()})
    for _ in range(100):
        if read('document.querySelectorAll(".bar").length===4'):
            break
        time.sleep(.05)
    read("document.fonts.ready.then(()=>true)")
    assert read('[phase.value,sample.value]') == ["final","all"]
    command("Input.dispatchKeyEvent", dict(type="keyDown", key="Tab", code="Tab", windowsVirtualKeyCode=9))
    assert read("document.activeElement.id") == "language"
    for key in ("keyDown","keyUp"):
        command("Input.dispatchKeyEvent", dict(type=key, key="Enter", code="Enter", text="\r" if key=="keyDown" else "", windowsVirtualKeyCode=13))
    assert read("document.documentElement.lang") == "he"
    read("byId('language').click()")
    times = []
    for width in (1280, 881, 780, 546, 390, 320):
        command("Emulation.setDeviceMetricsOverride", dict(width=width, height=1150, deviceScaleFactor=1, mobile=False))
        assert read('window.innerWidth') == width
        for lang in ("en","he"):
            if read("document.documentElement.lang") != lang:
                read("byId('language').click()")
            assert read('document.dir') == ("ltr" if lang=="en" else "rtl")
            for (period, filter_name), stats in summaries.items():
                timings = read(f"""(()=>{{
                const start=performance.now();
                phase.value='{period}'; phase.dispatchEvent(new Event('change'));
                sample.value='{filter_name}'; sample.dispatchEvent(new Event('change'));
                document.querySelector("details").open=true;
                return performance.now()-start;
                }})()""")
                times.append(timings)
                rows = [r for r in records if r["phase"]==period]
                if filter_name != "all":
                    rows = [r for r in rows if r[filter_name]=="1"]
                n = len(rows)
                assert n == int(stats["n"])
                assert read("document.documentElement.scrollWidth") <= width
                over = read("""[...document.querySelectorAll('p, .row, .panel, bdi, h2, td, button, select')].filter(
                 e=>e.scrollWidth>e.clientWidth+1 && e.clientWidth>0).map(e=>e.tagName+' '+e.innerText)""")
                assert not over, (width,lang,period,filter_name,over)
                available = read("""[phase,sample].map(e=>{
                  const context=document.createElement('canvas').getContext('2d');
                  context.font=getComputedStyle(e).font;
                  return e.clientWidth-context.measureText(e.selectedOptions[0].text).width;
                })""")
                assert min(available) >= 40, (available, width, lang, filter_name)
                assert read("byId('scope').innerText").startswith(str(n))
                signed = lambda v: "0.00" if float(v)==0 else f"{float(v)*100:+.2f}".replace("-", "−")
                assert read("byId('gain').innerText") == signed(stats["gain"])
                ci = read("byId('ci').innerText")
                assert all(signed(stats[k]) in ci for k in ("cik_gain_low","cik_gain_high"))
                assert read("[...document.querySelectorAll('.impact b')].map(e=>+e.innerText)") == [
                    int(stats["corrected"]), int(stats["spoiled"]),
                    int(stats["changed"])-int(stats["corrected"])-int(stats["spoiled"])]
                assert int(stats["corrected"]) == sum(r["cash_persistence"] == r["actual"] != r["persistence"] for r in rows)
                assert int(stats["spoiled"]) == sum(r["persistence"] == r["actual"] != r["cash_persistence"] for r in rows)
                axis = read("""(()=>{const el = document.querySelector('.ruler');
                  const ruler=el.getBoundingClientRect(), line=el.querySelector('em').getBoundingClientRect(),
                    dot=el.querySelector('b').getBoundingClientRect();
                  const bound = parseFloat(el.lastElementChild.textContent)/100;
                  const value=x=>((x-ruler.left)/ruler.width * 2-1)*bound;
                  return [value(line.left),value((dot.left+dot.right)/2),value(line.right)]})()""")
                assert all(abs(v-stats[k])<.001 for v,k in zip(axis,("cik_gain_low","gain","cik_gain_high")))
                marks = read("""[...document.querySelectorAll('.bar')].map(e=>[
                  e.dataset.model, e.querySelector('.value bdi').textContent, e.querySelector('b').textContent,
                  e.querySelector('i').getBoundingClientRect().width/e.querySelector('.track').getBoundingClientRect().width])""")
                cells = read("[...document.querySelectorAll('tbody tr')].map(r=>[...r.querySelectorAll('td')].map(c=>c.textContent))")
                assert len(marks) == len(cells) == 4
                for (model, hits, accuracy, bar), values in zip(marks, cells):
                    correct = sum(r[model]==r["actual"] for r in rows)
                    assert hits == f"{correct} / {n}" and accuracy == f"{correct/n:.2%}"
                    assert abs(bar-correct/n) < .0001
                    for index, label in enumerate(("positive","neutral","negative")):
                        actual = [r for r in rows if r["actual"]==label]
                        assert values[index] == f"{sum(r[model]!=label for r in actual)} / {len(actual)}"
                    reverse = sum({r["actual"],r[model]}=={"positive","negative"} for r in rows)
                    assert values[3] == str(reverse)
                if OUTPUT and period=="final" and filter_name=="all":
                    shot = command("Page.captureScreenshot", dict(format="png", captureBeyondViewport=True,
                        clip=dict(x=0,y=0,width=width,height=read("document.body.scrollHeight"),scale=1)))
                    (OUTPUT/f"{lang}-{width}.png").write_bytes(base64.b64decode(shot["data"]))
    print(len(times), "rendered states passed. Maximum two-control script time", round(max(times),1), "ms.")


@contextmanager
def chrome_profile():
    path = Path(tempfile.mkdtemp(prefix="f011-cycle5-chart-"))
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
                time.sleep(.1 * (attempt + 1))


with chrome_profile() as path:
    browser = subprocess.Popen([shutil.which("google-chrome") or shutil.which("chromium"), "--headless",
        "--disable-gpu", "--no-first-run", "--disable-background-networking", f"--user-data-dir={path}",
        "--remote-debugging-port=0", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        port_file = path / "DevToolsActivePort"
        for _ in range(150):
            if port_file.exists():
                break
            time.sleep(.05)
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
                result = command("Runtime.evaluate",dict(expression=expression, returnByValue=True, awaitPromise=True))
                assert not result.get("exceptionDetails"), result
                return result["result"].get("value")

            check(command, read)
    finally:
        browser.terminate()
        browser.wait(timeout=10)
