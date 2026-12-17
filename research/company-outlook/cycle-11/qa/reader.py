"""Standalone browser verification against independently rechecked CSV files, offline."""

from evidence import *
import tempfile, subprocess, urllib.request, time, shutil, base64
from websockets.sync.client import connect
from contextlib import contextmanager

T = R / "f011-cycle11-qa"
html = P / "report/index.html"


@contextmanager
def browser():
    T.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=T) as profile:
        process = subprocess.Popen(
            [
                shutil.which("google-chrome") or shutil.which("chromium"),
                "--headless",
                "--no-first-run",
                "--disable-background-networking",
                "--disable-sync",
                "--remote-debugging-port=0",
                "--user-data-dir=" + profile,
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            endpoint = Path(profile) / "DevToolsActivePort"
            for i in range(200):
                if endpoint.exists():
                    break
                time.sleep(0.05)
            port = endpoint.read_text().splitlines()[0]
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list") as fp:
                page = next(r for r in json.load(fp) if r["type"] == "page")
            with connect(page["webSocketDebuggerUrl"], max_size=12000000) as socket:
                seq = itertools.count(1)

                def do(method, **params):
                    who = next(seq)
                    socket.send(json.dumps(dict(id=who, method=method, params=params)))
                    while True:
                        r = json.loads(socket.recv(timeout=15))
                        if r.get("id") == who:
                            return r["result"]

                def js(s):
                    x = do(
                        "Runtime.evaluate",
                        expression=s,
                        returnByValue=True,
                        awaitPromise=True,
                    )
                    assert "exceptionDetails" not in x, x
                    return x["result"].get("value")

                do("Network.enable")
                do(
                    "Network.emulateNetworkConditions",
                    offline=True,
                    latency=0,
                    downloadThroughput=-1,
                    uploadThroughput=-1,
                )
                yield do, js
        finally:
            process.terminate()
            process.wait(timeout=10)
            time.sleep(0.15)


def check():
    m = collections.defaultdict(list)
    for row in table("metrics.csv"):
        m[row["dataset"]].append(row)
    revision = digest(html.read_bytes())
    print("HTML SHA-256", revision)
    common = {}
    for row in table("common.csv"):
        if "normalized" in row["set"].split():
            common[row["dataset"], row["method"]] = f"{row['hits']} / {row['n']}"
    expected = [
        [
            common[key, method]
            for method in (reference, "normalized", "peer", "combined")
        ]
        for key, reference in (("annual", "v6"), ("q1", "third"))
    ]
    bounds = {
        r["sample"]: f"{r['max_without_company_reuse']} / {r['rows']}"
        for r in table("independence.csv")
    }
    limits = [bounds[k + "-across-years"] for k in ("foreign", "standalone")]
    print("Common cases, annual then Q1", expected)
    print("Issuer reuse limits, foreign then quarterly", limits)
    q1 = [r for r in table("replay.csv") if r["mode"] == "q1" and r["actual"]]
    rates = []
    for phase in ("later", "early"):
        for tier in ("0", "1", "2"):
            sample = [
                r
                for r in q1
                if r["tier"] == tier
                and (r["year"] >= "2020" if phase == "later" else r["year"] <= "2018")
            ]
            correct = sum(r["actual"] == r["third"] for r in sample)
            if phase == "early" and tier == "1":
                assert (correct, len(sample)) == (133, 238)
            rates.append(f"{100 * correct / len(sample):.1f}%")
    print("Q1 agreement, observed then earlier", *rates)
    with browser() as (do, js):

        def ready(expr):
            for _ in range(80):
                if js(expr):
                    return
                time.sleep(0.03)
            raise AssertionError(expr)

        def change(id, value, event="change"):
            js(
                f"document.getElementById('{id}').value='{value}';document.getElementById('{id}').dispatchEvent(new Event('{event}'));true"
            )

        def snapshot():
            result = js(r"""(()=>{
    const bad=[...document.querySelectorAll('h1,h2,h3,p,button,select,summary,table,td,th,main,div,span,nav')].filter(x=>x.clientWidth>0 && x.scrollWidth>x.clientWidth+2).map(x=>[x.tagName,x.id,x.innerText.slice(0,45)]);
    return [document.documentElement.clientWidth>=document.documentElement.scrollWidth,bad,document.body.innerText.match(/undefined|NaN|\[object Object\]/),performance.getEntriesByType('resource').length]})()""")
            assert result == [True, [], None, 0], (lang, width, route, result)

        def click(selector):
            js(f"document.querySelector({json.dumps(selector)}).click();true")

        def photo(name):
            (T / (name + ".png")).write_bytes(
                base64.b64decode(do("Page.captureScreenshot", format="png")["data"])
            )

        for lang in ("he", "en"):
            do("Page.navigate", url=html.as_uri() + "?lang=" + lang)
            ready(
                f"document.documentElement?.lang==='{lang}' && document.querySelectorAll('nav a').length===7"
            )
            js("document.fonts.ready.then(()=>true)")
            for width in (1360, 901, 360):
                do(
                    "Emulation.setDeviceMetricsOverride",
                    width=width,
                    height=860,
                    deviceScaleFactor=1,
                    mobile=False,
                )
                for route in [
                    "summary",
                    "results",
                    "confidence",
                    "audit",
                    "forecasts",
                    "international",
                    "reading",
                ]:
                    click(f'nav a[href="#{route}"]')
                    ready(
                        f"document.querySelector('#content').dataset.route==='{route}'"
                    )
                    snapshot()
                    if route == "summary":
                        grid, subset, message = js(
                            """(()=>{
                                const table = document.querySelector('#content table');
                                const flag = document.querySelector('#content > p.flag');
                                const shown = el => el.getClientRects().length ? el.innerText : null;
                                return [
                                    [...table.tBodies[0].rows].map(row => [...row.querySelectorAll('td bdi')].map(shown)),
                                    [...flag.querySelectorAll('bdi')].map(shown),
                                    shown(flag)
                                ];
                            })()"""
                        )
                        assert grid == expected, (lang, width, grid)
                        assert subset == limits, (lang, width, subset)
                        assert (
                            "טרם הושג" if lang == "he" else "remains unmet"
                        ) in message
                        assert "500" in message
                        if width != 901:
                            photo(lang + str(width))
                    if route == "confidence":
                        click('[data-set="q1"]')
                        rendered = js(
                            """[...document.querySelectorAll('#content p.insight')]
                            .filter(p => p.innerText.includes("191") && p.innerText.includes("296"))
                            .map(p => [...p.querySelectorAll('bdi')].map(v => v.innerText))"""
                        )
                        assert rendered == [rates], (lang, width, rendered)
                        snapshot()
                    if route == "results":
                        for group, rows in m.items():
                            click('[data-set="' + group + '"]')
                            if len(rows) > 10:
                                change("resultFamily", "all")
                            calculated = js(
                                """[...document.querySelectorAll('#content>.panel tbody tr')].map(r=>[r.cells[1].textContent,r.cells[4].textContent,r.querySelector('.track i')?.style.width])"""
                            )
                            assert len(calculated) == len(rows), (
                                len(calculated),
                                len(rows),
                            )
                            for (a, b, bar), r in zip(calculated, rows):
                                assert re.findall("[0-9]+", a) == [r["hits"], r["n"]], (
                                    r["id"],
                                    a,
                                )
                                assert re.findall("[0-9]+", b) == [
                                    r["issued"],
                                    r["attempts"],
                                ]
                                if r["accuracy"]:
                                    assert (
                                        abs(
                                            float(bar.strip("%")) / 100
                                            - float(r["accuracy"])
                                        )
                                        < 1e-5
                                    )
                                else:
                                    assert not bar
                            snapshot()
                        click('[data-set="annual"]')
                        change("caseFilter", "examined")
                    if route == "audit":
                        for key, num in [("comparative", 22), ("attribution", 46)]:
                            change("auditFlag", key)
                            assert str(num) in js(
                                "document.querySelector('#status').textContent"
                            )
                        change("auditQuery", "2065708", "input")
                        assert (
                            "ANDERSEN"
                            in js(
                                "document.querySelector('#records').innerText"
                            ).upper()
                        )
                    if route == "forecasts":
                        click("#reset")
                        assert "409" in js(
                            "document.querySelector('#status').textContent"
                        )
                        change("openPanel", "Q1_US")
                        assert "27" in js(
                            "document.querySelector('#status').textContent"
                        )
                    if route == "international":
                        click("#reset")
                        assert "429" in js(
                            "document.querySelector('#status').textContent"
                        )
                        change("foreignQuery", "zxqnotfound", "input")
                        assert js(
                            "document.querySelectorAll('#records details').length===0"
                        )
                        click("#reset")
                    if route in ["results", "audit", "forecasts", "international"]:
                        js("document.querySelector('#records summary').focus();true")
                        for action in ["keyDown", "keyUp"]:
                            do(
                                "Input.dispatchKeyEvent",
                                type=action,
                                key="Enter",
                                code="Enter",
                                windowsVirtualKeyCode=13,
                                text="\r" if action == "keyDown" else "",
                            )
                        if js("!document.querySelector('#records details[open]')"):
                            raise AssertionError("Enter did not open detail")
                        assert js("!!document.querySelector('#records details[open]')")
                        js(
                            "document.querySelectorAll('#records details[open] details').forEach(x=>x.open=true);true"
                        )
                        snapshot()
                        if route == "audit":
                            before = js(
                                "document.querySelector('#records details[open]').dataset.key"
                            )
                            click("#language")
                            snapshot()
                            assert (
                                js(
                                    "document.querySelector('#records details[open]').dataset.key"
                                )
                                == before
                            )
                            assert (
                                js("document.querySelector('#auditQuery').value")
                                == "2065708"
                            )
                            click("#language")
                            click("#reset")
                        if route == "forecasts":
                            click("#reset")
                        if route == "results":
                            change("caseFilter", "all")
                print(
                    lang,
                    width,
                    "all 7 sections, 8 same-case counts, 2 issuer limits, 119 chart rows, 6 agreement rates and selected details",
                )
    assert digest(html.read_bytes()) == revision


if __name__ == "__main__":
    check()
