"""Offline chrome navigation and evidence checks of the finished file. No app tab."""

import base64
import itertools
import json
import re
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path
from time import sleep
from urllib.request import urlopen

from preserve import ROOT, C, digest, rows
from websockets.sync.client import connect

FILE = C / "report/index.html"
TMP = ROOT / ".runtime/f011-cycle15-qa"
PAGES = ["investors", "evidence", "planning", "protocol"]


@contextmanager
def session():
    TMP.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=TMP) as profile:
        args = [
            shutil.which("google-chrome") or shutil.which("chromium"),
            "--headless",
            "--user-data-dir=" + profile,
            "--remote-debugging-port=0",
            "--no-first-run",
            "--disable-extensions",
            "--disable-background-networking",
            "--disable-sync",
            "--host-resolver-rules=MAP * ~NOTFOUND",
            "about:blank",
        ]
        proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            portfile = Path(profile) / "DevToolsActivePort"
            for _ in range(200):
                if portfile.exists() and portfile.read_text().strip():
                    break
                sleep(0.05)
            port = int(portfile.read_text().splitlines()[0])
            with urlopen(f"http://127.0.0.1:{port}/json/list", timeout=5) as f:
                page = next(item for item in json.load(f) if item["type"] == "page")
            with connect(page["webSocketDebuggerUrl"], max_size=8 * 1024 * 1024) as ws:
                seq = itertools.count(1)
                errors = []

                def send(action, **payload):
                    i = next(seq)
                    ws.send(json.dumps({"id": i, "method": action, "params": payload}))
                    while True:
                        msg = json.loads(ws.recv(timeout=12))
                        kind = msg.get("method")
                        if kind == "Runtime.exceptionThrown":
                            errors.append(msg["params"]["exceptionDetails"]["text"])
                        elif kind == "Network.requestWillBeSent":
                            url = msg["params"]["request"]["url"]
                            if not url.startswith(FILE.as_uri()):
                                errors.append("Nonlocal network dependency")
                        if msg.get("id") == i:
                            assert "result" in msg, msg
                            return msg["result"]

                def js(source):
                    result = send(
                        "Runtime.evaluate", expression=source, returnByValue=True, awaitPromise=True
                    )
                    assert "exceptionDetails" not in result, (source[:100], result)
                    return result["result"].get("value")

                send("Page.enable")
                send("Runtime.enable")
                send("Network.enable")
                send(
                    "Network.emulateNetworkConditions",
                    offline=True,
                    latency=0,
                    downloadThroughput=0,
                    uploadThroughput=0,
                )
                send("Network.setBlockedURLs", urls=["http://*", "https://*"])
                send(
                    "Emulation.setEmulatedMedia",
                    features=[{"name": "prefers-reduced-motion", "value": "reduce"}],
                )
                print(send("Browser.getVersion")["product"], "offline", digest(FILE.read_bytes()))
                yield send, js
                assert not errors, errors
        finally:
            proc.terminate()
            proc.wait(timeout=8)
            sleep(0.15)


def visit(send, js):
    def wait(condition):
        for _ in range(180):
            if js(condition):
                return
            sleep(0.018)
        raise AssertionError(
            (
                condition,
                js("[location.hash,document.documentElement.lang,document.activeElement?.id]"),
            )
        )

    def key(name):
        code = {
            "Enter": 13,
            "Tab": 9,
            "ArrowDown": 40,
            "ArrowUp": 38,
            "Home": 36,
            "End": 35,
            "Space": 32,
        }[name]
        for action in ("keyDown", "keyUp"):
            send(
                "Input.dispatchKeyEvent",
                type=action,
                key=name if name != "Space" else " ",
                code=name,
                windowsVirtualKeyCode=code,
                nativeVirtualKeyCode=code,
                text="\r" if name == "Enter" and action == "keyDown" else "",
            )

    def focus(selector):
        js(f"document.querySelector({json.dumps(selector)}).focus()")
        assert js(f"document.activeElement.matches({json.dumps(selector)})")

    def capture(name):
        image = send("Page.captureScreenshot", format="png")
        (TMP / (name + ".png")).write_bytes(base64.b64decode(image["data"]))

    def open_report(lang, width, fragment=""):
        send(
            "Emulation.setDeviceMetricsOverride",
            width=width,
            height=914,
            mobile=width < 500,
            deviceScaleFactor=1,
        )
        url = FILE.as_uri() + ("?lang=he" if lang == "he" else "") + fragment
        send("Page.navigate", url=url)
        wait(
            f"location.href==={json.dumps(url)} && document.readyState==='complete' && document.querySelector('main h1')!==null"
        )
        assert js("document.fonts.ready.then(()=>document.fonts.status)") == "loaded"
        assert js("window.innerWidth") == width and js(
            "matchMedia('(prefers-reduced-motion:reduce)').matches"
        )

    def flip(lang):
        focus("#language")
        key("Enter")
        wait(f"document.documentElement.lang==='{lang}'")
        assert js("document.activeElement.id") == "language"

    def readable(lang, view, width):
        expected = [lang, "rtl" if lang == "he" else "ltr", view, "#" + view, len(PAGES)]
        assert (
            js("""[document.documentElement.lang,document.documentElement.dir,document.querySelector('main').dataset.view,
                   document.querySelector('nav a[aria-current=page]').getAttribute('href'),document.querySelectorAll('nav a').length]""")
            == expected
        )
        text = js("document.querySelector('main').innerText")
        assert not re.search(
            r"undefined|NaN|Infinity|null|\b20\d\d-\d\d-\d\d\b|\[object Object\]", text
        )
        if lang == "en":
            assert not re.search("[א-ת]", text)
        else:
            assert re.search("[א-ת]", text)
            assert not re.search(
                r"\b(?:unknown|missing|attempts|annual|company|earnings|issuer|study|cases|sales|source|profit|gain|select|inventory|review|both)\b",
                text,
                re.IGNORECASE,
            )
        assert js(
            "document.documentElement.scrollWidth<=window.innerWidth && document.body.scrollWidth<=window.innerWidth"
        )
        bad = js("""Array.from(document.querySelectorAll('.table,td,th,summary,h1,h2,p,select,button,nav a,.refs a'))
              .filter(e => e.clientWidth && e.scrollWidth>e.clientWidth+1 && !(e.matches('.table') && getComputedStyle(e).overflowX==='auto'))
              .map(e=>[e.tagName,e.innerText.slice(0,42),e.scrollWidth,e.clientWidth])""")
        assert not bad, (lang, view, width, bad)
        assert js("""[...document.querySelectorAll('table')].every(t=>t.getAttribute('aria-label')&&
          t.closest('[role=region]')?.tabIndex===0 && t.querySelectorAll('thead th[scope=col]').length === t.tHead.rows[0].cells.length &&
          [...t.tBodies[0].rows].every(r=>r.querySelector('th[scope=row]')))""")
        ids = js("[...document.querySelectorAll('[id]')].map(v=>v.id)")
        assert len(ids) == len(set(ids))
        anchors = js(
            """[...document.links].map(a=>[a.getAttribute('href'),a.target,a.rel,a.innerText.trim()])"""
        )
        assert all(
            x[3]
            and (
                x[0] in ["#" + p for p in PAGES]
                or (
                    x[0].startswith("https://")
                    and x[1] == "_blank"
                    and {"noopener", "noreferrer"} <= set(x[2].split())
                )
            )
            for x in anchors
        )
        return text, {x[0] for x in anchors if x[0].startswith("https://")}

    def matrix(css):
        return js(
            """Array.from(document.querySelectorAll("""
            + json.dumps(css)
            + """),t=>Array.from(t.tBodies[0].rows,
                     r=>[...r.cells].slice(1).map(e=>e.innerText.trim())))"""
        )

    def expand():
        for item in js("[...document.querySelectorAll('details')].map(d=>d.id)"):
            if not js("document.getElementById(" + json.dumps(item) + ").open"):
                focus("#" + item + " > summary")
                key("Enter")
                wait("document.getElementById(" + json.dumps(item) + ").open")
        assert js("[...document.querySelectorAll('details')].every(d=>d.open)")

    investor = json.loads((C / "investors.json").read_text())
    links = {s["url"] for d in investor for s in d["sources"]}
    screen = {(r["screen"], r["stage"]): r for r in rows("screens.csv")}
    expectations = []
    for tags in (
        ["il_inc", "il_address", "il_repeat"],
        ["q3", "q3_repeat", "fy", "fy_repeat", "q3_fy"],
    ):
        expectations.append(
            [
                [
                    f"{int(screen[t, k][v]):,}"
                    for t, v in [
                        ("raw", "issuers"),
                        ("protected", "issuers"),
                        ("protected", "manufacturers"),
                        ("protected", "rows"),
                    ]
                ]
                for k in tags
            ]
        )
    figures = [
        [
            ["182.423", "187.804"],
            ["40.030", "46.159"],
            ["119", "124"],
            ["17.872", "7.767"],
            ["9.80%", "4.14%"],
            ["3.770", "6.595"],
            ["3.338", "14.713"],
        ],
        [["14.713", "11.125"], ["7.767", "7.388"]],
        [["−43.701"], ["1.508"], ["−42.193"]],
        [["40.00%", "41.90%"], ["42.50%", "32.20%"], ["40.90%", "38.70%"]],
        [["80%"], ["4"], ["5"]],
    ]
    calls = rows("power.csv")
    counts = {"sections": 0, "scenarios": 0, "disclosures": 0}
    for width, lang in itertools.product((320, 390, 810, 1440), ("en", "he")):
        open_report(lang, width)
        for page in PAGES:
            if page != "investors":
                focus(f"nav a[href='#{page}']")
                key("Enter")
                wait(
                    f"location.hash==='#{page}' && document.querySelector('main').dataset.view==='{page}'"
                )
                assert js("document.activeElement.id") == "content"
            if width in [390, 1440] and page in ["investors", "evidence", "planning"]:
                capture(f"{lang}-{width}-{page}")
            expand()
            number = js("document.querySelectorAll('details').length")
            counts["disclosures"] += number
            text, refs = readable(lang, page, width)
            counts["sections"] += 1
            if page == "investors":
                assert len(investor) == 7 and matrix("main table") == figures, matrix("main table")
                assert links == refs and "2,111" in text and "$buffett-davidi-analysis" in text
                for rec in investor:
                    for field in ("title", "finding", "limit", "test"):
                        assert rec[lang][field] in text, (lang, field, rec[lang][field])
                other = "he" if lang == "en" else "en"
                flip(other)
                assert js("document.querySelectorAll('details[open]').length") == number
                flip(lang)
                assert matrix("main table") == figures
            if page == "evidence":
                assert len(refs) == 4 and all(
                    url.startswith("https://www.sec.gov/Archives/") for url in refs
                )
                assert all(
                    tok in text
                    for tok in [
                        "2 / 15",
                        "32 / 216",
                        "40.2¢",
                        "33.8¢",
                        "46.0¢",
                        "160 − 20 = 140",
                        "4 / 5",
                        "13 / 35",
                        "112.125",
                        "480.063",
                    ]
                )
                assert matrix("main table") == [
                    [["99 / 201", "106 / 201"], ["86 / 165", "75 / 165"]]
                ]
            if page == "protocol":
                assert all(
                    t in text
                    for t in [
                        "75%",
                        "95%",
                        "30",
                        "409",
                        "1,702",
                        "01/01/2027",
                        "01/04/2027",
                        "30/06/2027",
                    ]
                )
            if page == "planning":
                assert matrix("table.screen") == expectations, matrix("table.screen")
                assert js(
                    "[...document.querySelectorAll('select')].every(x=>x.labels.length===1&&x.labels[0].firstChild.textContent.trim())"
                )
                assert js("document.getElementById('method').value") == "q1"
                assert (
                    abs(float(js("document.getElementById('spread').value")) - 8100 / 201) < 1e-10
                )
                for method in ("q1", "eps"):
                    focus("#method")
                    key("End" if method == "eps" else "Home")
                    wait(f"document.getElementById('method').value==='{method}'")
                    choices = js("Array.from(document.querySelector('#spread').options,o=>o.value)")
                    assert len(choices) == (3 if method == "eps" else 4)
                    focus("#spread")
                    for i, delta in enumerate(choices):
                        key("Home" if i == 0 else "ArrowDown")
                        wait(f"document.getElementById('spread').value==='{delta}'")
                        want = [
                            [int(r[k]) for k in ("effect", "pairs", "attempts80", "both80")]
                            for r in calls
                            if r["method"] == method and float(r["spread"]) == float(delta)
                        ]
                        got = js("""Array.from(document.querySelectorAll('table.plan tbody tr'),r=>Array.from(r.cells,
                                    e=>Number(e.innerText.replaceAll(',',''))))""")
                        assert got == want and len(got) == 3, (lang, method, delta, got, want)
                        bars = js(
                            "Array.from(document.querySelectorAll('table.plan .track i'),b=>parseFloat(b.style.width))"
                        )
                        assert len(bars) == 3
                        assert all(
                            abs(bar - 100 * r[1] / want[0][1]) < 1e-3 for bar, r in zip(bars, want)
                        )
                        counts["scenarios"] += 1
                        readable(lang, page, width)
                saved = matrix("table.plan")
                flip("he" if lang == "en" else "en")
                assert matrix("table.plan") == saved
                flip(lang)
                focus("#method")
                key("Home")
                wait("document.querySelector('#spread').value==='60'")
        focus("main .next a:last-child")
        key("Enter")
        wait("document.querySelector('main').dataset.view==='investors'")
        assert js("document.querySelectorAll('details[open]').length") >= 12
    open_report("en", 390, "#nonsense")
    assert js("document.querySelector('main').dataset.view") == "investors"
    open_report("he", 810, "#planning")
    assert js("document.querySelector('main').dataset.view") == "planning"
    print(
        "Verified",
        counts,
        "plus deep links, keyboard navigation, disclosures, preserved planner settings and bilingual data tables.",
    )


if __name__ == "__main__":
    with session() as tools:
        visit(*tools)
