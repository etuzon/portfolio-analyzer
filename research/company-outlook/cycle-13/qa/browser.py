"""Local Chrome, empty profile and all network traffic blocked. No live application."""

import base64, contextlib, itertools, shutil, subprocess, tempfile, time
from urllib.request import urlopen
from websockets.sync.client import connect
from audit import *

HTML = here / "report/index.html"
ROUTES = (
    "summary",
    "history",
    "results",
    "finance",
    "peers",
    "forecasts",
    "pending",
    "limits",
)


@contextlib.contextmanager
def browser():
    with tempfile.TemporaryDirectory(prefix="c13-qa-") as profile:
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


# Chrome driver and document sanity checks adapted from Cycle 12 independent QA.
def tests():
    print("Report SHA-256", digest(HTML.read_bytes()))
    metrics = index("metrics.csv", "horizon", "indicator", "control")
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
            Path("/tmp/c13-qa-" + tag + ".png").write_bytes(base64.b64decode(z["data"]))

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

        cases = {
            "history": "cases",
            "finance": "notes",
            "peers": "pairs",
            "forecasts": "future",
            "pending": "open",
        }
        totals = {
            "cases": 850,
            "notes": 232,
            "pairs": 24,
            "future": 181,
            "open": 2111,
            "issuers": 192,
        }
        for width, height in [(1440, 960), (360, 800), (320, 720), (984, 900)]:
            cdp(
                "Emulation.setDeviceMetricsOverride",
                width=width,
                height=height,
                deviceScaleFactor=1,
                mobile=width < 600,
            )
            for lang in ["en", "he"]:
                target = "summary"
                cdp("Page.navigate", url=HTML.as_uri() + "?lang=" + lang + "#summary")
                wait(
                    f"document.readyState==='complete' && document.documentElement.lang==='{lang}' && !!document.querySelector('#axis')"
                )
                js("document.fonts.ready.then(()=>true)")
                assert js("[innerWidth,document.dir]") == [
                    width,
                    "rtl" if lang == "he" else "ltr",
                ]
                key("Tab", 9)
                assert js("document.activeElement.id") == "skip"
                key("Enter", 13)
                wait("document.activeElement.id==='title'")
                for target in ROUTES:
                    route(target)
                    screen()
                    assert not js(r"/\d{4}-\d{2}-\d{2}/.test(document.body.innerText)")
                    assert len(js("document.title")) > 8
                    if width in (1440, 360):
                        tree = cdp("Accessibility.getFullAXTree")["nodes"]
                        assert not [
                            x
                            for x in tree
                            if x["role"]["value"]
                            in {"button", "link", "searchbox", "combobox"}
                            and not x.get("name", {}).get("value")
                        ]
                        if target in ("summary", "finance", "forecasts", "results"):
                            snap(lang + "-" + str(width) + "-" + target)
                    if target in cases:
                        k = cases[target]
                        assert count(k) == totals[k], (k, count(k))
                        hit("#page-" + k + "-1")
                        assert js("document.activeElement.id") == "page-" + k + "-1"
                        hit("#page-" + k + "--1")
                        js(f"document.querySelector('#list-{k} summary').focus()")
                        key("Enter", 13)
                        wait(f"!!document.querySelector('#list-{k} details[open]')")
                        screen()
                        edit("query-" + k, "nomatch-test13", "input")
                        assert (
                            js(f"document.querySelectorAll('#list-{k} details').length")
                            == 0
                        )
                        hit("#reset-" + k)
                        assert (
                            count(k) == totals[k]
                            and js("document.activeElement.id") == "query-" + k
                        )
                        if k == "pairs":
                            hit("#peerSet-issuers")
                            assert count("issuers") == 192
                            screen()
                    js("document.querySelectorAll('details').forEach(t=>t.open=true)")
                    screen()
                    hit("#language")
                    assert js("document.documentElement.lang") != lang
                    screen()
                    hit("#language")
                    screen()
                route("summary")
                if width in (1440, 360):
                    for h in ("q1", "fy"):
                        hit("#horizon-" + h)
                        for c in ["season", "flat", "mode", "combined"]:
                            edit("control", c)
                            for a in ["issuer", "linked", "year", "sic", "cross"]:
                                edit("axis", a)
                                rr = js(
                                    """[...document.querySelectorAll('.comparison tbody tr')].map(r=>[r.querySelector('a').dataset.indicator,[...r.querySelectorAll('.track i')].map(el=>parseFloat(el.style.width)),r.querySelector('.effect bdi')?.textContent||'',r.querySelector('.estimate bdi')?.textContent||''])"""
                                )
                                assert len(rr) == 7
                                for i, widths, gain, bounds in rr:
                                    z = metrics[h, i, c]
                                    if int(z["graded"]):
                                        assert len(widths) == 2
                                        for k, w in zip(
                                            ["hits", "control_hits"], widths
                                        ):
                                            assert (
                                                abs(
                                                    w
                                                    - 100 * int(z[k]) / int(z["graded"])
                                                )
                                                < 0.0001
                                            )
                                        assert (
                                            abs(float(gain) - 100 * float(z["gain"]))
                                            <= 0.00501
                                        )
                                    else:
                                        assert not gain and not widths
                                    if z[a + "_low"]:
                                        x, y = json.loads(bounds)
                                        assert (
                                            abs(x - 100 * float(z[a + "_low"]))
                                            <= 0.00501
                                            and abs(y - 100 * float(z[a + "_high"]))
                                            <= 0.00501
                                        )
                                    else:
                                        assert not bounds
                    hit("a[data-horizon=fy]")
                    wait(
                        "location.hash==='#results' && !!document.querySelector('#indicator')"
                    )
                    assert js(
                        "[document.getElementById('indicator').value,document.getElementById('control').value,document.getElementById('horizon-fy').ariaPressed]"
                    ) == ["deterioration", "flat", "true"]
                    route("history")
                    hit("#horizon-q1")
                    edit("indicator", "operating")
                    edit("control", "season")
                    for k, n in [
                        ("graded", 636),
                        ("win", 167),
                        ("loss", 75),
                        ("severe", 209),
                        ("unknown", 64),
                    ]:
                        edit("result", k)
                        assert count("cases") == n
                    route("forecasts")
                    edit("indicator", "interest")
                    edit("query-future", "0001637880", "input")
                    assert count("future") == 1
                    hit("[data-item=interest13] > summary")
                    assert js(
                        "document.body.innerText.includes('-0.23980') && document.body.innerText.includes('+0.72655')"
                    )
                    hit("#list-future summary")
                    hit("#list-future [data-panel]")
                    wait(
                        "location.hash==='#pending' && !!document.querySelector('#query-open')"
                    )
                    assert count("open") == 1
                print("Browser", width, lang, "routes", len(ROUTES))


if __name__ == "__main__":
    tests()
