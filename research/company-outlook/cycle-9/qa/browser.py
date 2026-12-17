"""Offline report acceptance with an isolated headless Chrome process on a local file."""

import base64
import json
import re
import shutil
import subprocess
import tempfile
import time
from contextlib import contextmanager
from decimal import ROUND_HALF_UP, Decimal
from itertools import product
from urllib.request import urlopen

from oracle import (
    ANNUAL,
    GUIDANCE,
    HERE,
    LABELS,
    LOCAL,
    METHODS,
    STUDY,
    by_cik,
    members,
    records,
)
from websockets.sync.client import connect

REPORT = HERE / "report/index.html"
TEMP = LOCAL / "qa"
SWEEP = (320, 390, 768, 1024, 1440)


@contextmanager
def browser():
    TEMP.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TEMP) as profile:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        proc = subprocess.Popen(
            [
                chrome,
                "--headless",
                "--no-first-run",
                "--disable-background-networking",
                "--disable-default-apps",
                "--disable-sync",
                "--no-proxy-server",
                "--disable-gpu",
                "--remote-debugging-port=0",
                f"--user-data-dir={profile}",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            portfile = TEMP / profile / "DevToolsActivePort"
            for _ in range(150):
                if portfile.is_file():
                    break
                time.sleep(0.05)
            port = portfile.read_text().splitlines()[0]
            with urlopen(f"http://127.0.0.1:{port}/json/list", timeout=10) as obj:
                page = next(r for r in json.load(obj) if r["type"] == "page")
            with connect(page["webSocketDebuggerUrl"], max_size=10**7) as ws:
                seq = 0

                def run(method, **args):
                    nonlocal seq
                    seq += 1
                    ws.send(json.dumps({"id": seq, "method": method, "params": args}))
                    while True:
                        event = json.loads(ws.recv(timeout=20))
                        assert event.get("method") != "Runtime.exceptionThrown", event
                        if event.get("id") == seq:
                            assert "error" not in event, event
                            return event["result"]

                def js(code):
                    answer = run("Runtime.evaluate", expression=code, returnByValue=True, awaitPromise=True)
                    assert "exceptionDetails" not in answer, answer
                    return answer["result"].get("value")

                run("Runtime.enable")
                run("Network.enable")
                run(
                    "Network.emulateNetworkConditions",
                    offline=True,
                    latency=0,
                    downloadThroughput=0,
                    uploadThroughput=0,
                )
                print(run("Browser.getVersion")["product"])
                yield run, js
        finally:
            proc.terminate()
            proc.wait(timeout=10)


def visit(run, js, language, width):
    run(
        "Emulation.setDeviceMetricsOverride", width=width, height=850, mobile=width < 480, deviceScaleFactor=1
    )
    run("Page.navigate", url=REPORT.as_uri() + "?lang=" + language + "&width=" + str(width))
    for _ in range(150):
        if js(
            f"location.search==='?lang={language}&width={width}' && !!document.querySelector('#list details')"
        ):
            break
        time.sleep(0.03)
    assert js("document.fonts.ready.then(()=>!navigator.onLine)")
    assert js("[innerWidth,document.documentElement.lang,document.dir]") == [
        width,
        language,
        "rtl" if language == "he" else "ltr",
    ]


def key(run, js, selector, code="Enter", num=13):
    js(f"document.querySelector({json.dumps(selector)}).focus()")
    for kind in ("keyDown", "keyUp"):
        run(
            "Input.dispatchKeyEvent",
            type=kind,
            key=code,
            code=code,
            text="\r" if code == "Enter" and kind == "keyDown" else "",
            windowsVirtualKeyCode=num,
            nativeVirtualKeyCode=num,
        )


def select(js, id_, value):
    assert (
        js(
            f"""(()=>{{let input=document.getElementById('{id_}');input.value='{value}';input.dispatchEvent(new Event("change",{{bubbles:true}}));return input.value}})()"""
        )
        == value
    )


def click(js, selector):
    js(f"document.querySelector({json.dumps(selector)}).click()")


def inspect(js, lang):
    view = js("""(()=>{
      const $$=s=>[...document.querySelectorAll(s)];
      let surface=$$('main,footer,nav,.entry,.detail,summary,.row,.issuer,.quick,tbody th,tbody td,button,label,select,p,h1,h2,.flag');
      let text=document.body.innerText;
      for(const n of $$('.name'))text=text.split(n.innerText).join('');
      return {overflow:Math.max(0,document.documentElement.scrollWidth-document.documentElement.clientWidth),
        remote:performance.getEntriesByType('resource').map(e=>e.name),
        clipped:surface.filter(n=>n.clientWidth>0&&n.scrollWidth>n.clientWidth+1).map(n=>n.outerHTML.slice(0,100)),
        text,badLinks:$$('a[target]').filter(a=>!a.href.startsWith('https://www.sec.gov/')||!a.rel.includes('noreferrer')).length,
        unlabeled:$$('table,select,input').filter(e=>!e.getAttribute('aria-label')&&!e.labels?.length).length};
    })()""")
    for k in ("overflow", "remote", "clipped", "badLinks", "unlabeled"):
        assert not view[k], (k, view[k][:3] if isinstance(view[k], list) else view[k])
    text = view["text"].replace("English", "").replace("עברית", "")
    assert not re.search(r"\d{4}-\d\d-\d\d|NaN|undefined|Infinity", text), text
    if lang == "he":
        for word in ("Vulcan Materials", "Albemarle", "Callaway"):
            text = text.replace(word, "")
        assert not re.search("[A-Za-z]{2,}", text), text
    else:
        assert not re.search("[א-ת]", text), text


def snap(run, fn):
    (TEMP / fn).write_bytes(base64.b64decode(run("Page.captureScreenshot", format="png")["data"]))


def start(run, js, lang, width):
    visit(run, js, lang, width)
    assert js("document.querySelector('.count bdi').textContent") == "0 / 271"
    assert js("[...document.querySelectorAll('#schedule tbody tr td:last-child')].map(n=>n.innerText)") == [
        "0 / 6",
        "0 / 60",
        "0 / 60",
        "0 / 145",
    ]
    inspect(js, lang)
    if width == 1440 and lang == "en":
        snap(run, "opening.png")
    key(run, js, "#list summary")
    assert js("document.querySelector('#list details').open")
    key(run, js, "#language")
    assert js("document.querySelector('#list details').open && document.documentElement.lang") != lang
    key(run, js, "#language")
    assert js("document.querySelector('#list details').open && document.documentElement.lang") == lang
    key(run, js, '[data-panel="q2-screened"]')
    assert js("document.activeElement.id==='panel'&&document.getElementById('panel').value==='q2-screened'")
    select(js, "filter", "third")
    assert js("document.querySelectorAll('#list details').length") == 4
    key(run, js, "#search", "End", 35)
    run("Input.insertText", text="META")
    assert js("[...document.querySelectorAll('#list details')].map(e=>e.dataset.id)") == ["0001326801"]
    run("Input.insertText", text="<img src=x>")
    assert js("!!document.getElementById('empty')&&!document.querySelector('#list img')")
    inspect(js, lang)
    key(run, js, "#reset")
    assert js("document.activeElement.id==='search'&&document.querySelectorAll('#list details').length===7")
    key(run, js, "#next")
    assert js("!document.getElementById('prev').disabled && document.activeElement.id==='search'")
    key(run, js, "#prev")
    assert js("document.getElementById('prev').disabled")


def panels_check(js, lang, all_pages):
    statuses = records(HERE / "status.csv")
    seen = 0
    for p in js("[...document.querySelectorAll('[data-panel]')].map(n=>n.dataset.panel)"):
        click(js, f'[data-panel="{p}"]')
        assert js("document.getElementById('panel').value") == p
        h, name = p.split("-") if "-" in p else ("guidance", p)
        source = [s for s in statuses if s["panel"] == name and s["horizon"] == h]
        if h != "guidance":
            q = by_cik(STUDY[8] / f"{h}-{name}.csv")
            ann = by_cik(ANNUAL[name])
            for f in js("[...document.querySelectorAll('#filter option')].map(o=>o.value)"):

                def selected(s, q=q, h=h, f=f):
                    row = q.get(s["cik"])
                    if f == "all":
                        return True
                    if f == "eligible":
                        return bool(row)
                    if f == "watch":
                        return any(s[x] for x in ("control_or_reporting", "asset_event", "q3_recast")) or (
                            h == "annual" and s["annual_sales_flag"]
                        )
                    a, b = {"both": ("both", "third"), "bothV6": ("both", "v6"), "third": ("third", "nine")}[
                        f
                    ]
                    return row and row[a] != row[b]

                select(js, "filter", f)
                subset = [s["cik"] for s in source if selected(s)]
                assert (
                    js("[...document.querySelectorAll('#list details')].map(n=>n.dataset.id)") == subset[:7]
                ), (p, f)
                assert list(map(int, re.findall(r"\d+", js("document.getElementById('match').innerText"))))[
                    :2
                ] == [len(subset), len(source)]
            select(js, "filter", "all")
        else:
            guidance = by_cik(GUIDANCE[name] / "forecasts.csv")
        found = []
        while True:
            rows = js("""[...document.querySelectorAll('#list details')].map(e=>{
              e.open=true;let all=s=>[...e.querySelectorAll(s)];
              return [e.dataset.id,all('.issuer small bdi:first-child').map(n=>n.innerText),
                all('.detail>div:first-child .row').map(n=>[n.querySelector('b')?.className||'',n.querySelector('bdi')?.textContent||'']),
                all('.quick bdi').map(n=>n.textContent),all('.detail a').map(n=>n.href)]
            })""")
            inspect(js, lang)
            for k, ids, cells, quick, links in rows:
                found.append(k)
                if h == "guidance":
                    r = guidance[k]
                    assert [c[0] for c in cells] == [
                        r[v + "_direction"]
                        for v in ("raw", "adjusted", "growth", "last", "year", "always_up")
                    ]
                    mid, adj = [float(r[x + "_m"]) for x in ("raw", "adjusted")]
                    assert quick == [f"{v:,.2f}" for v in (mid, adj, (mid + adj) / 2)]
                    assert r["accession"].replace("-", "") in links[0]
                else:
                    r = q.get(k, ann[k])
                    assert ids == members(r), (k, ids, members(r))
                    size = 2 if k in q else 1
                    assert len(links) == len(ids) * size
                    assert all(ann[x]["accession"] in links[i * size] for i, x in enumerate(ids))
                    labels = METHODS if k in q else ("v6", "persistence", "neutral")
                    assert [c[0] for c in cells[: len(labels)]] == [r[v] for v in labels]
                    assert float(cells[0][1]) == float(ann[k]["score"])
                    if k in q:
                        assert all(
                            r["interim_accessions"].split()[i].replace("-", "") in links[2 * i + 1]
                            for i in range(len(ids))
                        )
                        assert all(
                            float(cells[j][1]) == float(r[m + "_score"])
                            for j, m in enumerate(METHODS)
                            if m + "_score" in r
                        )
            if not all_pages or js("document.getElementById('next').disabled"):
                break
            click(js, "#next")
        assert found == [s["cik"] for s in source][: len(found)]
        if all_pages:
            assert len(found) == len(source)
        seen += len(found)
    return seen


def navigate(run, js, view):
    key(run, js, "#" + view + "Link")
    for _ in range(70):
        if js(f"document.querySelector('article:not([hidden])').id==='{view}'"):
            return
        time.sleep(0.02)
    raise AssertionError(view)


def percent(num, signed=False):
    p = 100 * float(num)
    n = Decimal(str(abs(p))).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
    if signed:
        return ("+" if p > 0 else "−" if p < 0 else "") + str(n)
    return f"{n}%"


def comparison(run, js, lang, width):
    navigate(run, js, "history")
    data = records(HERE / "historical.csv")
    contrasts = records(HERE / "historical-paired.csv")
    displayed = 0
    for h, s in product(("q1", "q2", "fy"), ("all", "matched")):
        select(js, "horizon", h)
        select(js, "scope", s)
        rows = {x["model"]: x for x in data if x["horizon"] == h and x["sample"] == s}
        n = int(rows["v6"]["n"])
        summary = js("document.querySelector('#summary').innerText")
        assert f"{n} / 850" in summary and percent(n / 850) in summary and percent(n / 17312) in summary
        for field in ("scores", *LABELS):
            select(js, "display", field)
            cells = js("""[...document.querySelectorAll("#comparison tbody tr")].map(r=>
             [r.dataset.method,[...r.querySelectorAll('td')].map(c=>c.textContent),r.className])""")
            assert len(cells) == 8
            for m, values, best in cells:
                row = rows[m]
                if field == "scores":
                    expected = [
                        row["hits"],
                        percent(row["accuracy"]),
                        percent(row["balanced_accuracy"]),
                        percent(row["macro_f1"]),
                        row["reversals"],
                    ]
                    assert (best == "best") == (m == ("nine" if h == "fy" else "third"))
                else:
                    actual, fp, fn = [int(row[field + "_" + name]) for name in ("actual", "fp", "fn")]
                    expected = list(map(str, [actual, actual - fn + fp, actual - fn, fp, fn]))
                assert values == expected, (m, h, s, field, expected, values)
            inspect(js, lang)
            displayed += 1
            if (
                h == "q1"
                and s == "all"
                and field == "scores"
                and ((lang == "he" and width == 320) or (lang == "en" and width == 1440))
            ):
                snap(run, "history-" + lang + ".png")
        refs = js(
            "Object.fromEntries(Array.from(document.querySelector('#candidate').options,o=>[o.textContent,o.value]))"
        )
        assert set(refs.values()) == set(METHODS)
        for m in METHODS:
            select(js, "candidate", m)
            paired = {
                x["reference"]: x
                for x in contrasts
                if x["horizon"] == h and x["sample"] == s and x["model"] == m
            }
            cells = js(
                """[...document.querySelectorAll('#uncertainty tbody tr')].map(r=>[...r.children].map(c=>c.textContent))"""
            )
            assert len(cells) == len(paired)
            for ref, gain, changed, *ci in cells:
                entry = paired[refs[ref]]
                assert gain == percent(entry["gain"], True)
                assert changed == entry["corrected"] + " / " + entry["spoiled"]
                for label, value in zip(("cik_gain", "sic_gain", "year_gain", "linked"), ci, strict=True):
                    expected = " … ".join(
                        percent(entry[label + "_" + side], True) for side in ("low", "high")
                    )
                    assert value == expected, (s, h, m, ref, label, value, expected)
            inspect(js, lang)
            displayed += 1
    key(run, js, "#language")
    assert js("['candidate','display','horizon','scope'].map(i=>document.getElementById(i).value)") == [
        METHODS[-1],
        LABELS[-1],
        "fy",
        "matched",
    ]
    key(run, js, "#language")
    navigate(run, js, "filings")
    js("document.querySelectorAll('#method details').forEach(d=>d.open=true)")
    inspect(js, lang)
    assert js("document.querySelectorAll('#method details[open]').length") == 6
    assert all(str(n) in js("document.getElementById('repeat').textContent") for n in [668, 22, 41, 15])
    urls = js("[...document.querySelectorAll('#examples .review:nth-child(-n+3) a')].map(n=>n.href)")
    source_urls = {
        r["url"] for f in ("statements", "q2-statements") for r in records(HERE / f"finance/{f}.csv")
    }
    assert len(urls) == 10 and set(urls) <= source_urls
    key(run, js, "#back")
    assert js("document.activeElement.id") == "filingsLink"
    navigate(run, js, "forecasts")
    return displayed


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    with browser() as (run, js):
        for width, lang in product(SWEEP, ("en", "he")):
            start(run, js, lang, width)
            count = panels_check(js, lang, True)
            displayed = comparison(run, js, lang, width)
            print(width, lang, count, "forecast rows", displayed, "history views", flush=True)
