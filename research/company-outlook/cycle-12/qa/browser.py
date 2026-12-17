"""Local Chrome, empty profile and all network traffic blocked. No live application."""

import base64, contextlib, itertools, shutil, subprocess, tempfile, time
from urllib.request import urlopen
from websockets.sync.client import connect
from support import *

HTML = C / "report/index.html"
ROUTES = (
    "summary",
    "history",
    "confidence",
    "audit",
    "peers",
    "mistakes",
    "pending",
    "sources",
)


@contextlib.contextmanager
def browser():
    with tempfile.TemporaryDirectory(prefix="c12-qa-") as profile:
        proc = subprocess.Popen(
            [
                shutil.which("google-chrome") or shutil.which("chromium"),
                "--headless",
                "--remote-debugging-port=0",
                "--disable-background-networking",
                "--no-first-run",
                "--disable-sync",
                "--user-data-dir=" + profile,
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            ready = Path(profile) / "DevToolsActivePort"
            for _ in range(160):
                if ready.exists():
                    break
                time.sleep(0.05)
            port = ready.read_text().splitlines()[0]
            pages = json.load(urlopen(f"http://127.0.0.1:{port}/json/list", timeout=5))
            endpoint = next(
                t["webSocketDebuggerUrl"] for t in pages if t["type"] == "page"
            )
            with connect(endpoint, max_size=24 * 1024 * 1024) as client:
                counter = itertools.count(1)
                errors = []

                def cdp(method, **args):
                    idx = next(counter)
                    client.send(json.dumps(dict(id=idx, method=method, params=args)))
                    while True:
                        item = json.loads(client.recv(timeout=20))
                        name = item.get("method")
                        if name == "Runtime.exceptionThrown":
                            errors.append(item["params"]["exceptionDetails"])
                        if name == "Network.requestWillBeSent":
                            url = item["params"]["request"]["url"]
                            if not url.startswith(HTML.as_uri()):
                                errors.append(url)
                        if item.get("id") == idx:
                            assert "result" in item, item
                            return item["result"]

                def js(s):
                    z = cdp(
                        "Runtime.evaluate",
                        expression=s,
                        returnByValue=True,
                        awaitPromise=True,
                    )
                    assert "exceptionDetails" not in z, (s, z)
                    return z["result"].get("value")

                cdp("Runtime.enable")
                cdp("Network.enable")
                cdp(
                    "Network.emulateNetworkConditions",
                    offline=True,
                    latency=0,
                    downloadThroughput=-1,
                    uploadThroughput=-1,
                )
                cdp("Network.setBlockedURLs", urls=["http://*", "https://*"])
                print(cdp("Browser.getVersion")["product"])
                yield cdp, js
                assert not errors, errors[:2]
        finally:
            proc.terminate()
            proc.wait(timeout=8)
            time.sleep(0.2)


def tests():
    print("Offline report", digest(HTML.read_bytes()))
    data = read("metrics.csv")
    firms = read("coverage.csv")
    with browser() as (cdp, js):

        def wait(s):
            for _ in range(160):
                if js(s):
                    return
                time.sleep(0.025)
            raise AssertionError(s)

        def hit(sel):
            js(f"document.querySelector({json.dumps(sel)}).click();true")

        def route(name):
            hit(f'nav [href="#{name}"]')
            wait(f'document.querySelector("nav [aria-current]").hash=="#{name}"')

        def edit(id, v, kind="change"):
            js(
                f'(()=>{{const e=document.getElementById({json.dumps(id)});e.value={json.dumps(v)};e.dispatchEvent(new Event("{kind}",{{bubbles:true}}));return true}})()'
            )

        def key(k, code):
            for t in ["keyDown", "keyUp"]:
                cdp(
                    "Input.dispatchKeyEvent",
                    type=t,
                    key=k,
                    code=k,
                    windowsVirtualKeyCode=code,
                    nativeVirtualKeyCode=code,
                    text=("\r" if k == "Enter" and t == "keyDown" else ""),
                )

        def snap(tag):
            z = cdp("Page.captureScreenshot", format="png")
            Path("/tmp/c12-qa-" + tag + ".png").write_bytes(base64.b64decode(z["data"]))

        def count(id):
            return int(
                js(f'document.querySelector("#list-{id} [role=status]").innerText')
                .replace(",", "")
                .split()[-1]
            )

        def screen():
            issues = js(r"""(()=>{
                const all=q=>[...document.querySelectorAll(q)];
                const bad=all('nav,main,article,section,h1,h2,h3,summary,div,p,th,td,button,strong,label,.tags').filter(
                    t=>t.clientWidth>0&&!t.closest('thead')&&t.scrollWidth>t.clientWidth+2)
                    .map(t=>[t.tagName,t.id,t.className,t.innerText.slice(0,44)]);
                return [document.documentElement.scrollWidth>innerWidth,
                    bad.slice(0,4),document.body.innerText.match(/undefined|NaN|\[object Object\]|Infinity/),
                    all('select,input').filter(t=>!t.labels.length).length,
                    all('a,button,summary').filter(t=>!t.textContent.trim()&&!t.getAttribute('aria-label')).length,
                    all('table').filter(t=>!t.getAttribute('aria-label')||!t.querySelector('th[scope=col]')).length,
                    all('a[href^="https:"]').filter(t=>t.target!=='_blank'||!t.rel.includes('noopener')).length,
                    all('[id]').length-new Set(all('[id]').map(e=>e.id)).size,
                    all('nav [aria-current=page]').length,performance.getEntriesByType('resource').length];
            })()""")
            assert issues == [False, [], None, 0, 0, 0, 0, 0, 1, 0], (
                width,
                lang,
                target,
                issues,
            )

        for width, ht in [(1400, 940), (360, 820), (981, 950), (320, 780)]:
            cdp(
                "Emulation.setDeviceMetricsOverride",
                width=width,
                height=ht,
                deviceScaleFactor=1,
                mobile=width < 500,
            )
            for lang in ("en", "he"):
                cdp("Page.navigate", url=HTML.as_uri() + "?lang=" + lang + "#summary")
                wait(
                    f'document.readyState==="complete"&&document.documentElement.lang==="{lang}"&&document.querySelectorAll("nav a").length===8'
                )
                js("document.fonts.ready.then(()=>true)")
                assert js("document.dir") == ("ltr" if lang == "en" else "rtl")
                assert js("innerWidth") == width
                assert js('document.querySelectorAll("article").length') == 11
                js('document.getElementById("skip").focus()')
                key("Enter", 13)
                wait('document.activeElement.id==="title"')
                if width != 981:
                    snap(f"{lang}-{width}")
                for target in ROUTES:
                    route(target)
                    screen()
                    if width in (1400, 360):
                        nodes = cdp("Accessibility.getFullAXTree")["nodes"]
                        controls = [
                            n
                            for n in nodes
                            if n["role"]["value"]
                            in (
                                "button",
                                "link",
                                "combobox",
                                "searchbox",
                                "DisclosureTriangle",
                                "textbox",
                            )
                        ]
                        assert controls and all(
                            n.get("name", {}).get("value") for n in controls
                        ), (target, lang)
                    if target == "summary":
                        for h in ("annual", "q1", "q2", "fourth"):
                            hit("#h-" + h)
                            values = js(
                                '[...document.querySelectorAll(".chart-row")].map(r=>[r.querySelector("small").innerText,r.querySelector("i").style.width])'
                            )
                            assert len(values) == 5
                            for m, (pair, bar) in zip(
                                ("v6", "third", "nine", "persistence", "neutral"),
                                values,
                            ):
                                x = next(
                                    r
                                    for r in data
                                    if r["horizon"] == h and r["method"] == m
                                )
                                assert pair == x["hits"] + " / " + x["n"]
                                close(bar[:-1], 100 * float(x["accuracy"]), tol=0.0001)
                        hit("#h-annual")
                    if target == "history":
                        edit("family", "all")
                        for h in ("annual", "fourth", "q1", "q2"):
                            hit("#h-" + h)
                            expected = {
                                r["hits"] + " / " + r["n"]
                                for r in data
                                if r["horizon"] == h
                            }
                            observed = js(
                                '[...document.querySelectorAll("table")[0].tBodies[0].rows].map(v=>v.cells[3].innerText)'
                            )
                            assert set(observed) == expected and len(observed) == sum(
                                r["horizon"] == h for r in data
                            )
                        edit("method", "seasonal")
                        hit("#h-annual")
                        assert js('document.getElementById("method").value') == "v6"
                        edit("method", "debtBasis")
                        hit("#h-q1")
                        assert js('document.getElementById("method").value') == "third"
                        edit("result", "missing")
                        assert count("hist") == 106
                        hit("#reset-hist")
                        edit("method", "expert")
                        assert count("hist") == 29
                        edit("result", "hold")
                        assert count("hist") == 17
                        hit("#reset-hist")
                        edit("method", "third")
                    if target == "confidence":
                        for dim in ("constant", "tier", "evidence", "support"):
                            hit("#dim-" + dim)
                            screen()
                        hit('[data-state=alpha][value="0.0125"]')
                        assert "1,448" in js("document.body.innerText")
                        hit('[data-state=alpha][value="0.05"]')
                        assert "1,041" in js("document.body.innerText")
                    if target == "audit":
                        assert count("companies") == len(firms) == 784
                        hit("#population-deep")
                        assert count("companies") == 443
                        edit("kind", "cases")
                        assert count("companies") == 20
                        edit("kind", "debt")
                        assert count("companies") == 23
                        hit("#reset-companies")
                        hit("#population-all")
                        edit("kind", "later")
                        assert count("companies") == 19
                        edit("kind", "extra")
                        assert count("companies") == 192
                        edit("query-companies", "0001815566", "input")
                        hit("#list-companies summary")
                        infobird = js(
                            'document.querySelector("#list-companies").innerText'
                        )
                        assert "57,203,388" in infobird and "57,185,933" in infobird
                        hit("#reset-companies")
                        edit("query-companies", "no_such_firm", "input")
                        assert (
                            js(
                                'document.querySelectorAll("#list-companies details").length'
                            )
                            == 0
                        )
                        hit("#reset-companies")
                        js('document.getElementById("query-companies").focus()')
                        cdp("Input.insertText", text="Dolphin Entertainment")
                        assert count("companies") == 1
                        key("Tab", 9)
                        js('document.querySelector("#list-companies summary").focus()')
                        key("Enter", 13)
                        wait('document.querySelector("#list-companies details").open')
                        before = js(
                            'document.querySelector("#list-companies").innerText'
                        )
                        assert (
                            "230,277" in before
                            and "230,278" in before
                            and "228,281" in before
                        )
                        hit("#language")
                        assert js(
                            'document.querySelector("#list-companies details").open&&document.getElementById("query-companies").value==="Dolphin Entertainment"'
                        )
                        hit("#language")
                        hit('#list-companies [data-cik="0001282224"]')
                        wait(
                            'document.getElementById("query-open")?.value==="0001282224"'
                        )
                        assert count("open") > 0
                        hit('#list-open [data-cik="0001282224"]')
                        wait(
                            'document.getElementById("query-companies")?.value==="0001282224"'
                        )
                        assert count("companies") == 1
                        hit("#reset-companies")
                        hit("#page-companies-1")
                        assert "11" in js(
                            'document.querySelector("#list-companies [role=status]").innerText'
                        )
                        hit("#page-companies--1")
                    if target == "peers":
                        assert count("peers") == 13
                        edit("fit", "held")
                        assert count("peers") == 2
                        hit("#reset-peers")
                        edit("approach", "strict")
                        edit("size", "3")
                        edit("fit", "held")
                        assert count("peers") == 13
                        edit("approach", "expert")
                        edit("size", "2")
                        hit("#reset-peers")
                    if target == "pending":
                        hit("#reset-open")
                        assert count("open") == 2111
                        edit("wave", "old")
                        assert count("open") == 409
                        edit("period", "guidance")
                        assert count("open") == 6
                        hit("#reset-open")
                        edit("wave", "new")
                        assert count("open") == 1702
                        hit('[data-period="Q1_2027"]')
                        assert count("open") == 72
                        hit("#reset-open")
                    if target == "sources":
                        assert "25,800" in js(
                            "document.body.innerText"
                        ) and "26,460" in js("document.body.innerText")
                    js('document.querySelectorAll("details").forEach(x=>x.open=true)')
                    screen()
                print(
                    "Offline browser checked",
                    lang,
                    width,
                    "all",
                    len(ROUTES),
                    "routes.",
                )
    print(
        "Keyboard expansion, panel filters, charts, language state, resets and empty searches passed."
    )


if __name__ == "__main__":
    tests()
