"""Check the local bilingual report in a fresh Chrome profile, network disabled."""

import argparse
import base64
import itertools
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request

from websockets.sync.client import connect
from build import HERE, METHODS, PHASES, REFERENCES, SCOPES, generate, load


def fixed(v, signed=False):
    number = Decimal.from_float(abs(v) * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    sign = "−" if v < 0 else "+" if v > 0 else ""
    return sign + str(number) if signed else str(number) + "%"


SNAPSHOT = """(()=>{
 const all=s=>Array.from(document.querySelectorAll(s));
 const clipped=all('button,select,summary,td,th,p,h1,h2,section,details,div,main,label,nav')
    .filter(e=>e.clientWidth>1 && e.scrollWidth>e.clientWidth+1).map(e=>[e.tagName,e.id,e.innerText.slice(0,55)]);
 const spare=all('select').map(e=>{
   const c=document.createElement('canvas').getContext('2d'); c.font=getComputedStyle(e).font;
   return e.clientWidth-c.measureText(e.selectedOptions[0].text).width;
 });
 const table=id=>Array.from(el(id).tBodies[0].rows,r=>[
   r.dataset.model,Object.fromEntries(Array.from(r.cells,c=>[c.className,c.textContent]))
 ]);
 const plots=all('.plot').filter(p=>p.clientWidth>0).map(p=>{
    const box=p.getBoundingClientRect(),line=p.querySelector('b')?.getBoundingClientRect();
    const dot=p.querySelector('i').getBoundingClientRect();
    const max=parseFloat(document.querySelector('.axis span:last-child').innerText)/100;
    return [p.closest('tr').dataset.model,...[(dot.left+dot.right)/2,line?.left,line?.right]
      .map(x=>x==null?null:(2*(x-box.left)/box.width-1)*max)];
 });
 return {dir:document.dir,lang:document.documentElement.lang,phase:phase.value,scope:scope.value,ref:base.value,
    width:innerWidth,total:document.documentElement.scrollWidth,text:document.body.innerText,
    hidden:el('compare').hidden,warn:!el('warning').hidden,more:el('more').open,method:el('method').open,
    clipped,spare,plots,metrics:table('compare'),errors:table('errors'),requests:performance.getEntriesByType('resource').length};
})()"""


def verify(s, group, width, lang, phase, scope, ref):
    assert [s[k] for k in ("lang", "dir", "phase", "scope", "ref")] == [
        lang, "rtl" if lang == "he" else "ltr", phase, scope, ref
    ]
    assert s["more"] and s["method"] and s["width"] == width and s["total"] <= width and not s["requests"]
    assert not s["clipped"] and min(s["spare"]) >= 36, (width, lang, s["clipped"], s["spare"])
    if lang == "he":
        assert not re.search("[a-zA-Z]{2,}", s["text"].replace("English", ""))
    else:
        assert not re.search("[א-ת]", s["text"].replace("עברית", ""))
    n = group["n"]
    assert s["hidden"] == (n == 0) and s["warn"] == (n < 30)
    if not n:
        return
    assert len(s["plots"]) == (len(METHODS) - 1 if width > 800 else 0)
    for m, (key, metrics), (tag, errors) in zip(METHODS, s["metrics"], s["errors"], strict=True):
        assert m == key == tag
        r = group["models"][m]
        assert metrics["hits"] == f'{r["hits"]:,}' and metrics["accuracy"] == fixed(r["hits"] / n)
        assert metrics["reversal"] == f'{r["reversals"]:,}'
        for name in ("positive", "neutral", "negative"):
            assert errors[name] == " / ".join(map(str, r[name]))
        for field, key in (("balanced_accuracy", "balanced"), ("macro_f1", "f1")):
            expected = fixed(r[field]) if r[field] is not None else ("לא זמין" if lang == "he" else "Unavailable")
            assert errors[key] == expected
        if m == ref:
            assert metrics["reference"] == ("בסיס להשוואה" if lang == "he" else "Reference")
            continue
        gain, lo, hi = r[ref]
        assert metrics["change"] == fixed(gain, True)
        if lo is None:
            assert metrics["bounds"] == ("לא זמין" if lang == "he" else "Unavailable")
        else:
            assert all(fixed(v, True) in metrics["bounds"] for v in (lo, hi))
    for m, *coords in s["plots"]:
        for x, y in zip(coords, group["models"][m][ref], strict=True):
            assert x == y or abs(x - y) < .001, (m, coords, group["models"][m][ref])


def run(send, read, index, data, args):
    send("Network.enable")
    send("Network.emulateNetworkConditions", dict(offline=True, latency=0, downloadThroughput=0, uploadThroughput=0))
    send("Page.navigate", {"url": index.as_uri()})
    for _ in range(160):
        if read("document.querySelectorAll('#compare tbody tr').length===8"):
            break
        time.sleep(.04)
    assert read("document.fonts.ready.then(()=>[phase.value,scope.value,base.value])") == ["final", "all", "v6"]

    def key(name, code):
        for kind in ("keyDown", "keyUp"):
            send("Input.dispatchKeyEvent", {"type": kind, "key": name, "code": name,
                "windowsVirtualKeyCode": code, "text": "\r" if name == "Enter" and kind == "keyDown" else ""})

    for active in ("language", "phase", "scope", "base", "errorTitle", "methodTitle", "study"):
        key("Tab", 9)
        assert read("document.activeElement.id") == active, active
        if active == "language":
            key("Enter", 13)
            assert read("document.dir") == "rtl"
        elif active in ("errorTitle", "methodTitle"):
            key("Enter", 13)
        elif active in ("phase", "scope", "base"):
            key("ArrowDown", 40)
            assert read("document.activeElement.selectedIndex") == 1, active
            key("ArrowUp", 38)
    roles = [a.get("role", {}).get("value") for a in send("Accessibility.getFullAXTree")["nodes"]]
    assert roles.count("combobox") == 3 and roles.count("table") == 2
    if args.axe:
        read(args.axe.read_text() + "\n;true")
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    times, violations, scans = [], [], 0
    for width in (1280, 951, 920, 801, 800, 691, 690, 430, 390, 320):
        send("Emulation.setDeviceMetricsOverride", dict(width=width, height=980, deviceScaleFactor=1, mobile=False))
        for lang, phase, scope, ref in itertools.product(("en", "he"), PHASES, SCOPES, REFERENCES):
            if read("document.documentElement.lang") != lang:
                state = read("[phase.value,scope.value,base.value]")
                read("el('language').click()")
                assert state == read("[phase.value,scope.value,base.value]")
            times.append(read(f"""(()=>{{const start=performance.now();
                phase.value='{phase}';scope.value='{scope}';base.value='{ref}';
                base.dispatchEvent(new Event('change'));void document.body.offsetHeight;
                return performance.now()-start}})()"""))
            snapshot = read(SNAPSHOT)
            verify(snapshot, data[phase][scope], width, lang, phase, scope, ref)
            if width in (1280, 320) and phase == "final" and ref == "v6" and args.axe:
                result = read("""axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a',
                    'wcag21aa','wcag22aa']}}).then(r=>r.violations.map(v=>[v.id,v.nodes.map(n=>n.target)]))""")
                scans += 1
                if result:
                    violations.append((width, lang, scope, result))
            if width in (1280, 801, 390, 320) and scope == "all" and phase == "final" and ref == "v6" and args.screenshots:
                read("scrollTo(0,0)")
                clip = dict(x=0, y=0, width=width, height=read("document.body.scrollHeight"), scale=1)
                png = send("Page.captureScreenshot", dict(format="png", captureBeyondViewport=True, clip=clip))
                (args.screenshots / f"{lang}-{width}.png").write_bytes(base64.b64decode(png["data"]))
    print(len(times), "offline states.", scans, "axe scans. Slowest render and layout", round(max(times), 1), "ms.")
    assert not violations, violations


def browser(index, data, args):
    with tempfile.TemporaryDirectory(prefix="f012-report-") as path:
        proc = subprocess.Popen([shutil.which("google-chrome") or shutil.which("chromium"),
            "--headless", "--disable-gpu", "--no-first-run", "--disable-background-networking",
            f"--user-data-dir={path}", "--remote-debugging-port=0", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            port_file = Path(path) / "DevToolsActivePort"
            for _ in range(200):
                if port_file.exists() and len(port_file.read_text().splitlines()) >= 2:
                    break
                time.sleep(.04)
            port = port_file.read_text().splitlines()[0]
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=5) as response:
                url = next(t["webSocketDebuggerUrl"] for t in json.load(response) if t["type"] == "page")
            with connect(url) as ws:
                ids = itertools.count(1)

                def send(method, params=None):
                    i = next(ids)
                    ws.send(json.dumps(dict(id=i, method=method, params=params or {})))
                    while True:
                        msg = json.loads(ws.recv(timeout=15))
                        if msg.get("id") == i:
                            assert "error" not in msg, msg
                            return msg["result"]

                def read(expr):
                    result = send("Runtime.evaluate", dict(expression=expr, returnByValue=True, awaitPromise=True))
                    assert "exceptionDetails" not in result, result
                    return result["result"].get("value")

                run(send, read, index, data, args)
        finally:
            proc.terminate()
            proc.wait(timeout=10)
            time.sleep(.12)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", type=Path)
    parser.add_argument("--axe", type=Path)
    args = parser.parse_args()
    generate(True)
    browser(HERE / "index.html", load(), args)
