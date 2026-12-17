"""Exercise the offline bilingual report using an isolated Chrome process and local axe."""

import base64
import hashlib
import itertools
import json
import math
import re
import shutil
import subprocess
import tempfile
import time
from contextlib import contextmanager
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from urllib.request import urlopen

from archives import BASE, CACHE, NEW, members, rows
from websockets.sync.client import connect

TEMP = CACHE / "f011-cycle10-qa"
REPORT = BASE / "report/index.html"
AXE = CACHE / "f011-cycle7-report/node_modules/axe-core/axe.min.js"


def embedded(path):
    return json.loads(
        path.read_text().split('<script id="data" type="application/json">')[1].split("</script>")[0]
    )


def verify():
    d = embedded(REPORT)
    old = embedded(BASE / "../cycle-9/report/index.html")
    for k in ["panels", "issuers"]:
        assert old[k] == d[k]
    calls = {
        (r["sample"], int(r["year"]), r["cik"]): r
        for file in ["early-grades", "final-grades", "known-grades", *NEW]
        for r in rows(file + ".csv")
    }
    lt = 0
    for item in d["rows"]:
        ref = calls.pop((item["sample"], item["year"], item["cik"]))
        assert item["peers"] == members(ref)[1:] and (item["actual"] or "") == ref.get("actual", "")
        assert all((a or "") == ref[k] for k, a in item["calls"].items())
        for j, (k, links) in enumerate(zip(members(ref), [item["links"]] + item["peerLinks"], strict=True)):
            for field, src in [
                ("annual", "annual"),
                ("q2", "second"),
                ("q3", "interim"),
                ("outcome", "outcome"),
            ]:
                ids = ref.get(src + "_accessions", "").split()
                if not ids or ids[j] == "-":
                    assert field not in links
                else:
                    assert links[field].startswith(
                        f"https://www.sec.gov/Archives/edgar/data/{int(k)}/{ids[j].replace('-', '')}/"
                    )
                    lt += 1
    assert not calls
    print("Linked report data", len(d["rows"]), "rows", lt, "SEC filing links. Legacy records intact.")
    return d


@contextmanager
def browser():
    TEMP.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TEMP, ignore_cleanup_errors=True) as profile:
        proc = subprocess.Popen(
            [
                shutil.which("google-chrome"),
                "--headless",
                "--disable-background-networking",
                "--disable-default-apps",
                "--no-first-run",
                "--disable-sync",
                "--no-proxy-server",
                "--disable-gpu",
                "--remote-debugging-port=0",
                "--user-data-dir=" + profile,
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            port = Path(profile) / "DevToolsActivePort"
            for _ in range(100):
                if port.exists() and port.read_text().strip():
                    break
                time.sleep(0.05)
            with urlopen("http://127.0.0.1:" + port.read_text().splitlines()[0] + "/json/list") as f:
                target = next(x for x in json.load(f) if x["type"] == "page")
            with connect(target["webSocketDebuggerUrl"], max_size=20_000_000) as ws:
                ids = itertools.count(1)

                def send(name, **kw):
                    i = next(ids)
                    ws.send(json.dumps({"id": i, "method": name, "params": kw}))
                    while True:
                        v = json.loads(ws.recv(timeout=45))
                        assert v.get("method") != "Runtime.exceptionThrown", str(v)[:450]
                        if v.get("id") == i:
                            assert "error" not in v, str(v)[:400]
                            return v["result"]

                def js(expr):
                    result = send("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True)
                    assert "exceptionDetails" not in result, str(result)[:650]
                    return result["result"].get("value")

                send("Runtime.enable")
                send("Network.enable")
                send(
                    "Network.emulateNetworkConditions",
                    offline=True,
                    latency=0,
                    downloadThroughput=0,
                    uploadThroughput=0,
                )
                print(send("Browser.getVersion")["product"])
                yield send, js
        finally:
            proc.terminate()
            proc.wait(10)


def pct(n):
    return f"{Decimal(str(100 * n)).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)}%"


def run():
    digest = hashlib.sha256(REPORT.read_bytes()).hexdigest()
    print("Page hash", digest)
    data = verify()
    with browser() as (send, js):

        def key(name, code):
            for kind in ["keyDown", "keyUp"]:
                send(
                    "Input.dispatchKeyEvent",
                    type=kind,
                    windowsVirtualKeyCode=code,
                    key=name,
                    code=name,
                    text="\r" if name == "Enter" and kind == "keyDown" else "",
                )

        def resize(width):
            send(
                "Emulation.setDeviceMetricsOverride",
                width=width,
                height=900,
                mobile=width < 600,
                deviceScaleFactor=1,
            )

        def snap(label):
            (TEMP / (label + ".png")).write_bytes(
                base64.b64decode(send("Page.captureScreenshot", format="png")["data"])
            )

        def accessible():
            issues = js(
                "axe.run(document).then(r=>r.violations.map(x=>[x.id,x.impact,x.nodes.slice(0,2).map(n=>n.target)]))"
            )
            assert not issues, issues

        def change(k, v):
            assert (
                js(
                    f"""(()=>{{const e=document.getElementById('{k}'); e.value={json.dumps(v)}; e.dispatchEvent(new Event('change',{{bubbles:true}})); return e.value}})()"""
                )
                == v
            ), (k, v)

        def navigate(section):
            js(f"document.querySelector('nav a[href=\"#{section}\"]').click()")
            for _ in range(35):
                if js('document.querySelector("article:not([hidden])").id') == section:
                    break
                time.sleep(0.03)
            assert js('document.querySelector("article:not([hidden])").id') == section

        def layout(section, lang):
            for width in [320, 390, 768, 1024, 1440]:
                resize(width)
                out = js("""(()=>{let nodes=[...document.querySelectorAll("article:not([hidden]) *")].filter(x=>x.clientWidth>1&&x.scrollWidth>x.clientWidth+2);
                return [innerWidth,document.documentElement.scrollWidth,nodes.slice(0,6).map(x=>[x.tagName,x.id,x.className,x.scrollWidth-x.clientWidth,x.innerText.slice(0,22)])]})()""")
                assert out[0] == width and out[1] <= width and not out[2], (section, lang, out)
                if width in (320, 1440):
                    snap(f"{section}-{lang}-{width}")
            visible = js('document.querySelector("article:not([hidden])").innerText')
            assert not re.search(r"undefined|NaN|\bnull\b|\d{4}-\d{2}-\d{2}", visible), (lang, section)
            if lang == "en":
                assert not re.search("[א-ת]", visible)
            else:
                assert not re.search(
                    r"\b(Yes|No|Report|Unavailable|Positive|Negative|Neutral|Accuracy|Graded|Q[123]|Pending|Forecasts?|No matches|Loading)\b",
                    visible,
                    re.IGNORECASE,
                ), (section, visible[:450])

        for lang in ["en", "he"]:
            resize(1440)
            send("Page.navigate", url=REPORT.as_uri() + f"?lang={lang}")
            for _ in range(90):
                if js(
                    "!!document.querySelector('#plot .chosen') && document.documentElement.lang==='"
                    + lang
                    + "'"
                ):
                    break
                time.sleep(0.05)
            assert js("document.fonts.ready.then(()=>document.dir)") == ("rtl" if lang == "he" else "ltr")
            js(AXE.read_text() + ";void 0")
            layout("results", lang)
            key("Tab", 9)
            assert js("document.activeElement.id") == "language"
            key("Enter", 13)
            assert js("document.documentElement.lang") != lang
            key("Enter", 13)
            assert js("document.documentElement.lang") == lang
            assert js("document.activeElement.id") == "language"
            key("Tab", 9)
            assert js("document.activeElement.hash") == "#results"
            key("Tab", 9)
            key("Enter", 13)
            time.sleep(0.1)
            assert js('document.querySelector("article:not([hidden])").id') == "forecasts"
            assert js("document.activeElement.tagName") == "H1"
            navigate("results")
            js('document.querySelector("#cases summary").focus()')
            key("Enter", 13)
            assert js('document.querySelector("#cases details").open')
            js('document.querySelector("#language").click()')
            assert js('document.querySelector("#cases details").open')
            js('document.querySelector("#language").click()')
            js(
                'document.querySelector("#matrix summary").click();document.querySelector("#effects summary").click()'
            )
            accessible()
            assert js('document.querySelector("#cases .why").innerText.length') > 60
            change("evidence", "isolated")
            assert js('document.querySelector("#plot .chosen td").textContent') == "5 / 7"
            assert js('document.querySelector("#plot tr[data-model=third] td").textContent') == "5 / 7"
            assert "12" in js('document.getElementById("status").textContent')
            assert sum(bool(x["isolated"]) for x in data["rows"]) == 12
            for field in ["clear", "strict", "all"]:
                change("evidence", field)
                subset = [
                    i
                    for i in data["rows"]
                    if i["sample"] == "final"
                    and i["actual"]
                    and (
                        field == "all" or (i["strict"] if field == "strict" else "exposed" not in i["flags"])
                    )
                ]
                assert (
                    js('document.querySelector("#plot .chosen td").textContent')
                    == f"{sum(r['actual'] == r['calls']['accel'] for r in subset)} / {len(subset)}"
                )
            change("year", "2025")
            change("sic", "2834")
            js("document.getElementById('find').focus()")
            send("Input.insertText", text="0001557746")
            assert js('document.querySelector("#cases details").dataset.id') == "final-2025-0001557746"
            send("Input.insertText", text="notthere")
            assert js('!!document.querySelector("#cases .warn")')
            js('document.getElementById("clear").click()')
            assert js("document.activeElement.id") == "find"
            count = 0
            for r in rows("metrics.csv"):
                if r["scope"] != "all" or r["model"] not in data["tests"]:
                    continue
                change("sample", r["sample"])
                change("candidate", r["model"])
                block = js("""[...document.querySelectorAll("#plot tr.chosen td")].map(td=>td.textContent)""")
                if not int(r["n"]):
                    assert not block and js("!!document.querySelector('#plot .warn')")
                    continue
                assert block[0] == f"{r['hits']} / {r['n']}" and block[-1] == r["reversals"], (lang, block, r)
                for j, keyname in enumerate(["accuracy", "balanced_accuracy", "macro_f1"], 1):
                    if not r[keyname]:
                        assert block[j] == ("Unavailable" if lang == "en" else "לא זמין")
                        continue
                    assert block[j] == pct(float(r[keyname])), (keyname, r[keyname], block[j])
                assert (
                    abs(
                        js('parseFloat(document.querySelector("#plot tr.chosen .rail i").style.width)')
                        - float(r["accuracy"]) * 100
                    )
                    < 0.0001
                )
                count += 1
            print(lang, "comparison tables", count)
            navigate("forecasts")
            assert all(
                day in js('document.getElementById("schedule").innerText')
                for day in (
                    "31/03/2027",
                    "30/04/2027",
                    "01/04/2027",
                    "30/06/2027",
                    "01/07/2027",
                    "30/09/2027",
                    "06/03/2028",
                )
            )
            layout("forecasts", lang)
            for name, n in {
                **{k: len(v) for k, v in data["panels"].items()},
                "forward": 11,
                "forwardMix": 4,
                "forwardExt": 62,
            }.items():
                change("panel", name)
                assert str(n) in js('document.getElementById("match").innerText')
                js('document.querySelector("#list summary").click()')
                assert js("!!document.querySelector(\"#list details[open] a[href^='https://www.sec.gov/']\")")
                if name == "forwardMix":
                    js('document.querySelector("#list [data-id=forwardMix-2026-0002065708] summary").click()')
                    text = js('document.getElementById("list").textContent')
                    assert all(n in text for n in ["337.318", "67.968", "8.981"])
                if name in NEW:
                    change("filter", "comparatives")
                    assert js('document.getElementById("match").innerText').startswith(
                        "18" if name == "forwardExt" else "2"
                    )
            js('document.querySelector("#list summary").click()')
            accessible()
            navigate("precision")
            layout("precision", lang)
            accessible()
            for r in rows("contrasts.csv"):
                if r["scope"] != "all" or r["model"] != "accel":
                    continue
                change("group", r["sample"])
                change("reference", r["reference"])
                cells = js(
                    """[...document.querySelectorAll("#interval tbody tr")].map(tr=>[tr.cells[1].textContent,tr.cells[3].textContent,parseFloat(tr.querySelector("i").style.left),parseFloat(tr.querySelector("i").style.width),parseFloat(tr.querySelector(".range b").style.left)])"""
                )
                assert len(cells) == 4
                values = [
                    float(r[k + "_" + label])
                    for k in ["issuer", "linked", "sic", "year"]
                    for label in ("low", "high")
                ]
                axis = 5 * max(1, math.ceil(max(map(abs, values + [float(r["gain"])])) * 20))
                for i, dim in enumerate(["issuer", "linked", "sic", "year"]):
                    n, text, left, width, dot = cells[i]
                    assert int(n.replace(",", "")) == int(r[dim + "_clusters"])
                    low, high = values[2 * i : 2 * i + 2]
                    pair = [float(s) for s in re.findall(r"[+-]?\d+\.\d+", text.replace("−", "-"))]
                    assert (
                        len(pair) == 2
                        and abs(pair[0] - 100 * low) < 0.00501
                        and abs(pair[1] - 100 * high) < 0.00501
                    )
                    assert (
                        max(
                            abs(left - (50 + 5000 * low / axis)),
                            abs(width - 5000 * (high - low) / axis),
                            abs(dot - (50 + 5000 * float(r["gain"]) / axis)),
                        )
                        < 0.00011
                    )
            navigate("review")
            layout("review", lang)
            js('document.querySelector("#guideList summary").click()')
            accessible()
            assert js('document.querySelectorAll("#guideTable tbody tr").length') == 4
            print(
                lang,
                "11 pending panels, paired intervals, keyboard, language, dates, recovery, 4 sections × 5 widths and axe",
            )
    assert digest == hashlib.sha256(REPORT.read_bytes()).hexdigest()


if __name__ == "__main__":
    run()
