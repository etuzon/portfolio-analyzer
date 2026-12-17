"""Independent Chrome checks of the local report, using the Cycle 13 QA driver."""

import base64, contextlib, itertools, shutil, subprocess, tempfile, time, re
from urllib.request import urlopen
from urllib.parse import urlsplit, unquote
from websockets.sync.client import connect
from baseline import *

HTML = C / "report/index.html"
ROUTES = "home investors inventory earnings drivers methods records stress audit history".split()


@contextlib.contextmanager
def browser():
    with tempfile.TemporaryDirectory(prefix="c14-qa-") as profile:
        proc = subprocess.Popen(
            [
                shutil.which("google-chrome") or shutil.which("chromium"),
                "--headless",
                "--remote-debugging-port=0",
                "--disable-background-networking",
                "--no-first-run",
                "--disable-sync",
                "--host-resolver-rules=MAP * ~NOTFOUND",
                "--disable-extensions",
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


class Site:
    def __init__(self, cdp, js):
        self.cdp = cdp
        self.js = js
        self.externals = set()
        self.locals = set()
        self.pages = 0
        self.ui = 0

    def wait(self, condition):
        for _ in range(150):
            if self.js(condition):
                return
            time.sleep(0.02)
        raise AssertionError(condition)

    def open(self, lang, w, section="home"):
        self.lang = lang
        self.width = w
        self.cdp(
            "Emulation.setDeviceMetricsOverride",
            mobile=w <= 420,
            width=w,
            height=900,
            deviceScaleFactor=1,
        )
        url = HTML.as_uri() + ("?lang=he" if lang == "he" else "") + "#" + section
        self.cdp("Page.navigate", url=url)
        self.wait(
            f'document.readyState==="complete" && location.href==={json.dumps(url)} && document.querySelector("main h1")!=null'
        )
        self.wait(f'document.documentElement.lang==="{lang}"')

    def click(self, selector):
        self.js("document.querySelector(" + json.dumps(selector) + ").click();true")

    def change(self, id, value, kind="change"):
        self.js(
            f"""(()=>{{const n=document.getElementById("{id}");n.value={json.dumps(str(value))};if(n.value!=={json.dumps(str(value))}) throw new Error("missing");n.dispatchEvent(new Event("{kind}",{{bubbles:true}}))}})()"""
        )
        self.ui += 1

    def values(self, id):
        return self.js(
            f'Array.from(document.getElementById("{id}").options,x=>x.value)'
        )

    def move(self, r):
        if self.width <= 810:
            self.change(self.js('document.querySelector("#mobile select").id'), r)
        else:
            self.click(f'nav a[href="#{r}"]')
        self.wait(
            f'location.hash=="#{r}" && document.querySelector("nav [aria-current]")?.hash=="#{r}"'
        )

    def screen(self, name):
        png = base64.b64decode(self.cdp("Page.captureScreenshot", format="png")["data"])
        (Q / ("review-" + name + ".png")).write_bytes(png)

    def check(self, r):
        # Examine the complete report section, including closed disclosures.
        self.js('document.querySelectorAll("details").forEach(d=>d.open=true)')
        page = self.js(r"""(()=>{const q=s=>Array.from(document.querySelectorAll(s));
             const main=document.querySelector('main');return {
               lang:document.documentElement.lang,dir:document.documentElement.dir,
               overflow:document.documentElement.scrollWidth-document.documentElement.clientWidth,
               extra:q('main p,main label,main .graph,article,main .bar,main .tools').filter(x=>x.scrollWidth>x.clientWidth+2).map(x=>x.innerText.slice(0,70)),
               headings:q('main h1').map(x=>x.innerText),
               labels:q('nav a,#mobile option,main :is(button,option,label,th,summary,h1,h2,h3)').map(x=>x.innerText),
               text:main.innerText,
               nav:q('nav a').map(a=>a.hash.slice(1)),
               current:q('nav [aria-current]').map(a=>a.hash.slice(1)),
               ids:q('[id]').map(x=>x.id),
               regions:q('main table').filter(t=>!t.getAttribute('aria-label')||!t.parentElement.getAttribute('aria-label')||t.parentElement.tabIndex!==0||[...t.rows].some(rr=>rr.cells.length!==t.rows[0].cells.length)).length,
               controls:q('input,select').filter(x=>!x.labels.length&&!x.getAttribute('aria-label')).map(x=>x.id),
               bad:q('main bdi').filter(x=>getComputedStyle(x).direction!=='ltr').map(x=>x.innerText),
               links:q('main a').map(x=>[x.getAttribute('href'),x.href,x.innerText,x.rel]),
               bars:q('main .bar :is(i,strong,.range span)').map(x=>[x.style.left,x.style.width])
             }})()""")
        result = [self.width, self.lang, r]
        assert (page["lang"], page["dir"]) == (
            self.lang,
            "rtl" if self.lang == "he" else "ltr",
        ), result
        assert page["overflow"] == 0, (
            result,
            "overflow",
            page["overflow"],
            page["extra"],
        )
        assert not page["extra"], (result, page["extra"])
        assert len(page["headings"]) == 1 and page["headings"][0].strip(), result
        assert len(set(page["ids"])) == len(page["ids"]), result
        assert (page["current"], page["nav"]) == ([r], ROUTES), (
            result,
            page["current"],
        )
        assert not page["bad"] and not page["regions"] and not page["controls"], (
            result,
            page["bad"],
            page["regions"],
            page["controls"],
        )
        assert all(x.strip() for x in page["labels"]), [
            result,
            "labels",
            page["labels"][:6],
        ]
        # Two English sentences explicitly describe undefined statistics.
        # Check every other occurrence for empty JavaScript substitutions.
        assert not re.search(
            r"\b(?:undefined|NaN|Infinity|null)\b|\[object Object\]|\b\d{4}-\d\d-\d\d\b",
            page["text"]
            .replace("accuracy is undefined.", "")
            .replace("statistics undefined.", ""),
        ), result
        if self.lang == "en":
            assert not re.search("[א-ת]", page["text"]), result
        else:
            assert re.search("[א-ת]", page["headings"][0]), result
        # Keep the control-plus-outcome set separate from the inventory intersection.
        for number in {
            "inventory": [
                "781",
                "509",
                "165",
                "86",
                "75",
                "67",
                "133",
                "71",
                "60",
                "2021",
                "13",
                "17",
                "35",
                "11.4",
            ],
            "drivers": ["193", "168", "398", "153", "205", "483"],
            "investors": [
                "156",
                "169",
                "414",
                "174",
                "71",
                "66",
                "165",
                "32.1",
                "39.3",
            ],
        }.get(r, []):
            assert number in page["text"], (result, number)
        for left, width in page["bars"]:
            assert left or width, result
            assert (
                float(left[:-1] or 0) + float(width[:-1] or 0)
            ) <= 100.00001 and float(left[:-1] or 0) >= 0, result
        for href, url, title, rel in page["links"]:
            assert href and title.strip() and "undefined" not in href, [
                result,
                href,
                title,
            ]
            if href.startswith("#"):
                assert href[1:] in ROUTES, (result, href)
            elif href.startswith("https://"):
                assert urlsplit(url).hostname and "noopener" in rel, (result, url)
                self.externals.add(url)
            else:
                fn = Path(unquote(urlsplit(url).path))
                assert (
                    url.startswith("file://")
                    and fn.exists()
                    and fn.resolve().is_relative_to(B)
                ), (result, url)
                self.locals.add(str(fn))
        if (
            "--screens" in sys.argv
            and self.width in (390, 1440)
            and r in ("home", "methods", "records")
        ):
            self.screen(f"{self.lang}-{r}-{self.width}")
        self.pages += 1
        return page["text"]

    def home(self):
        base = read("benchmarks.csv")
        revised = read("q3.csv")
        for h in self.values("period"):
            self.change("period", h)
            rows = [r for r in base if r["horizon"] == h and r["panel"] == "peer"]
            for key in self.values("measure"):
                self.change("measure", key)
                widths = self.js(
                    'Array.from(document.querySelectorAll(".bar i"),x=>[parseFloat(x.style.width),x.parentElement.parentElement.lastElementChild.innerText])'
                )
                assert len(widths) == len(rows) == 5
                for r, (w, caption) in zip(rows, widths):
                    frac = float(r[key]) / (int(r["graded"]) if key == "severe" else 1)
                    assert (
                        abs(w - 100 * frac) < 0.0001 and f"{100 * frac:.1f}%" in caption
                    ), (h, key, caption, w, frac)
                vals = self.js(
                    'Array.from(document.querySelectorAll(".range"),s=>[parseFloat(s.lastElementChild.style.left),s.parentElement.lastElementChild.innerText])'
                )
                groups = [
                    r for r in revised if r["horizon"] == h and r["sample"] == "all"
                ]
                span = (
                    max(
                        [0.1]
                        + [
                            abs(float(r[k]))
                            for r in groups
                            for k in ("cross_low", "cross_high")
                        ]
                    )
                    * 1.15
                )
                assert len(vals) == len(groups) == 4
                for row, (value, label) in zip(groups, vals):
                    gain = float(row["gain"])
                    assert abs(value - 50 - 50 * gain / span) < 0.0001
                    assert f"{100 * gain:.1f}" in label.replace("−", "-")

    def inventory(self):
        accessible = [
            n["name"]["value"]
            for n in self.cdp("Accessibility.getFullAXTree")["nodes"]
            if n.get("role", {}).get("value") == "slider"
        ]
        assert accessible == [
            "Opposite error cost" if self.lang == "en" else "עלות טעות הפוכה"
        ]
        for cost in (1, 3, 4, 5, 8):
            self.change("cost", cost, "input")
            assert (
                self.js('document.querySelector("#mult").innerText') == str(cost) + "×"
            )
            assert self.js(
                'Array.from(document.querySelectorAll("#costText bdi"),x=>+x.innerText)'
            ) == [78 + 12 * cost, 98 + 7 * cost]

    def methods(self):
        allrows = {
            (r["panel"], r["horizon"], r["method"], r["control"]): r
            for r in read("metrics.csv")
            if r["sample"] == "common"
        }
        counts = 0
        setup = dict(
            oq=("own", "q1"),
            of=("own", "fy"),
            iq=("peer", "q1"),
            iy=("peer", "year"),
            **{"if": ("peer", "future")},
        )
        for key in self.values("test"):
            self.change("test", key)
            typ, h = setup[key]
            for ctrl in self.values("comparator"):
                self.change("comparator", ctrl)
                for name in self.values("experiment"):
                    self.change("experiment", name)
                    r = allrows[typ, h, name, ctrl]
                    table = self.js(
                        'Array.from(document.querySelectorAll("main table"),t=>Array.from(t.tBodies[0].rows,x=>Array.from(x.cells,c=>c.textContent)))'
                    )
                    assert table[0][0][1].endswith("%") or table[0][0][1] == "—"
                    for i, prefix in [(0, ""), (1, "base_")]:
                        for j, v in enumerate(
                            ["accuracy", "balanced", "macro_f1", "severe"], 1
                        ):
                            cell = table[0][i][j]
                            expected = r[prefix + v]
                            assert (cell == "—" and expected == "") or (
                                cell
                                and expected
                                and abs(
                                    float(cell.strip("%"))
                                    - float(expected) * (100 if j < 4 else 1)
                                )
                                <= 0.05001
                            ), (key, name, ctrl, v, cell, expected)
                        assert [v for section in table[2 + i] for v in section[1:]] == [
                            r[prefix + a + "_" + b]
                            for a in ["down", "flat", "up"]
                            for b in ["down", "flat", "up"]
                        ]
                    assert not self.js(
                        '/\\b(NaN|undefined|Infinity|null)\\b/.test(document.querySelector("main").textContent)'
                    )
                    counts += 1
            for group in self.values("segment"):
                self.change("segment", group)
                assert self.js("document.documentElement.scrollWidth<=innerWidth")
        assert counts == 300, counts
        for h in self.values("reg"):
            self.change("reg", h)
            cells = self.js(
                'Array.from(Array.from(document.querySelectorAll("main table")).at(-1).tBodies[0].rows,r=>Array.from(r.cells,c=>c.textContent))'
            )
            rows = [r for r in read("regressions.csv") if r["horizon"] == h]
            assert len(cells) == len(rows) == 24
            for r, cols in zip(rows, cells):
                for col, k in enumerate(["slope", "mae", "naive", "r2", "balanced"], 2):
                    val = r[k]
                    printed = cols[col]
                    assert (printed == "—" and val == "") or (
                        printed
                        and val
                        and abs(
                            float(printed.replace("−", "-").strip("%"))
                            - float(val) * (100 if col == 6 else 1)
                        )
                        <= (0.05001 if col == 6 else 0.00501)
                    ), (h, k, printed, val)

    def records(self):
        for h, kind, method, control in [
            ("q1", "own", "finished", "q3"),
            ("future", "peer", "smooth", "persistence"),
        ]:
            self.change("sample", h)
            rows = [r for r in read(kind + ".csv") if r["horizon"] == h]
            matched = [
                r
                for r in rows
                if r[method]
                and r[control]
                and r["actual"]
                and (kind == "peer" or r["season"])
            ]
            expected = dict(
                common=matched,
                all=rows,
                opposite=[
                    r for r in matched if {r[method], r["actual"]} == {"down", "up"}
                ],
                wins=[r for r in matched if r[method] == r["actual"] != r[control]],
                losses=[r for r in matched if r[control] == r["actual"] != r[method]],
                missing=[r for r in rows if not r["actual"]],
            )

            def status():
                return self.js(
                    'document.querySelector("#searchResults [role=status]").innerText'
                )

            for k, group in expected.items():
                self.change("subset", k)
                n = len(group)
                assert status() == f"1–{min(10, n)} / {n}", (k, status(), n)
                assert self.js('document.querySelector("#prev").disabled')
                if n > 10:
                    self.click("#next")
                    assert status() == f"11–{min(20, n)} / {n}"
                    self.click("#prev")
                    assert status() == f"1–{min(10, n)} / {n}"
            self.change("subset", "all")
            count = 0
            while True:
                displayed = self.js(
                    'Array.from(document.querySelectorAll("#searchResults tbody tr"),tr=>[tr.cells[0].querySelector("bdi").textContent,tr.cells[1].textContent,Array.from(tr.querySelectorAll("a"),a=>a.getAttribute("href"))])'
                )
                for cik, date, urls in displayed:
                    r = rows[count]
                    assert (
                        cik == r["cik"] + " · " + r["sic"]
                        and date == "12/12/" + r["year"]
                    )
                    assert all(
                        url.startswith("https://www.sec.gov/Archives/edgar/data/")
                        for url in urls
                    )
                    self.externals.update(urls)
                    count += 1
                if self.js('document.querySelector("#next").disabled'):
                    break
                self.click("#next")
            assert len(rows) == count
            self.change("search", '"><b id=probe>', "input")
            assert status() == "0–0 / 0"
            assert self.js(
                "document.getElementById('probe')===null&&document.querySelector('#searchResults aside')!==null"
            )
            self.change("search", rows[0]["cik"], "input")
            assert int(status().split("/")[-1]) == sum(
                r["cik"] == rows[0]["cik"] for r in rows
            )
            self.change("search", "", "input")
            assert status() == f"1–10 / {len(rows)}"

    def company(self, id):
        for sym in self.values(id):
            self.change(id, sym)
            rows = self.js(
                'Array.from(document.querySelectorAll("main table")[1].tBodies[0].rows,r=>Array.from(r.cells,c=>c.textContent))'
            )
            day = lambda s: "/".join(reversed(s.split("-")))
            if id == "eps":
                obs = [
                    r
                    for r in read("earnings/evaluated.csv")
                    if r["sample"] == "main" and r["id"] == sym
                ]
                assert rows == [
                    [
                        day(r["cutoff"]),
                        r["A"],
                        r["R"],
                        r["P"],
                        r["actual"],
                        day(r["settled"]),
                    ]
                    for r in obs
                ]
            else:
                obs = [r for r in read("finance/cases.csv") if r["issuer"] == sym]
                for r, t in zip(obs, rows, strict=True):
                    assert [t[0], t[-1]] == [day(r["cutoff"]), day(r["observed"])]
                    for v, k in zip(
                        t[1:-1], ("g_guidance", "g_last_miss", "g_actual"), strict=True
                    ):
                        assert (not r[k] and v == "—") or (
                            r[k]
                            and abs(float(v.replace("−", "-")) - float(r[k])) < 0.05001
                        )

    def stress(self):
        cells = {
            (r["industry"], r["channel"], r["scenario"]): r
            for r in read("mechanisms.csv")
        }
        for business in self.values("industry"):
            self.change("industry", business)
            for driver in self.values("scenario"):
                self.change("scenario", driver)
                rows = self.js(
                    'Array.from(document.querySelectorAll("main tbody tr"),tr=>Array.from(tr.cells,c=>c.textContent))'
                )
                marks = self.js(
                    'Array.from(document.querySelectorAll("main .bar i"),x=>parseFloat(x.style.width))'
                )
                for tag, row, mark in zip(
                    ["carry", "break", "detached"], rows, marks, strict=True
                ):
                    rec = cells.pop((business, driver, tag))
                    assert row[1:] == [
                        rec[k]
                        for k in [
                            "paths",
                            "issued",
                            "opposite",
                            "increment_hits",
                            "increment_reversals",
                            "unchanged",
                        ]
                    ]
                    assert (
                        abs(mark - 100 * float(rec["hits"]) / float(rec["issued"]))
                        < 0.0001
                    )
        assert not cells

    def keyboard(self):
        self.js('document.querySelector("#language").focus()')
        for code in ["keyDown", "keyUp"]:
            self.cdp(
                "Input.dispatchKeyEvent",
                type=code,
                windowsVirtualKeyCode=13,
                nativeVirtualKeyCode=13,
                text="\r" if code == "keyDown" else "",
                key="Enter",
                code="Enter",
            )
        target = "he" if self.lang == "en" else "en"
        self.wait('document.documentElement.lang==="' + target + '"')
        self.click("#language")
        self.wait('document.documentElement.lang==="' + self.lang + '"')
        assert self.js('document.querySelector("main h1").innerText.length>1')


def tests():
    print("Report SHA-256", digest(HTML.read_bytes()))
    with browser() as (cdp, js):
        s = Site(cdp, js)
        for w in [1440, 900, 390, 320]:
            for lang in ["en", "he"]:
                s.open(lang, w)
                s.keyboard()
                for r in ROUTES:
                    s.move(r)
                    s.check(r)
                    if w == 1440:
                        if r == "home":
                            s.home()
                        if r == "methods":
                            s.methods()
                        if r == "inventory":
                            s.inventory()
                        if r == "records":
                            s.records()
                        if r == "earnings":
                            s.company("eps")
                        if r == "drivers":
                            s.company("growth")
                        if r == "stress":
                            s.stress()
                print("Verified", lang, w, "px")
        print(
            s.pages,
            "section checks.",
            s.ui,
            "control changes.",
            len(s.locals),
            "local paths resolved,",
            len(s.externals),
            "external URLs observed and kept offline.",
        )


if __name__ == "__main__":
    tests()
