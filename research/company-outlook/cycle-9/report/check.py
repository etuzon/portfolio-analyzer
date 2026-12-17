"""Exercise the standalone snapshot in a temporary, offline Chrome profile."""

import argparse
import base64
from contextlib import contextmanager
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import urllib.request

from websockets.sync.client import connect
from build import HERE, METHODS, generate, load


@contextmanager
def chrome():
    # The DevTools endpoint belongs only to this temporary test browser.
    with tempfile.TemporaryDirectory(prefix="outlook9-") as profile:
        binary = shutil.which("google-chrome") or shutil.which("chromium")
        proc = subprocess.Popen([binary, "--headless", "--disable-gpu", "--no-first-run",
            "--disable-background-networking", "--remote-debugging-port=0", "--lang=en",
            f"--user-data-dir={profile}", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            info = Path(profile) / "DevToolsActivePort"
            for _ in range(160):
                if info.exists() and len(info.read_text().splitlines()) >= 2:
                    break
                time.sleep(.04)
            port = info.read_text().splitlines()[0]
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=5) as response:
                endpoint = next(t["webSocketDebuggerUrl"] for t in json.load(response) if t["type"] == "page")
            with connect(endpoint, max_size=10_000_000) as ws:
                counter = itertools.count(1)

                def send(command, **params):
                    i = next(counter)
                    ws.send(json.dumps({"id": i, "method": command, "params": params}))
                    while True:
                        message = json.loads(ws.recv(timeout=30))
                        if message.get("id") == i:
                            assert "error" not in message, message
                            return message["result"]

                def read(expression):
                    r = send("Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=True)
                    assert "exceptionDetails" not in r, r
                    return r["result"].get("value")

                send("Network.enable")
                send("Network.emulateNetworkConditions", offline=True, latency=0,
                     downloadThroughput=0, uploadThroughput=0)
                send("Page.navigate", url=(HERE / "index.html").as_uri())
                for _ in range(100):
                    if read("document.querySelectorAll('.entry').length===3"):
                        break
                    time.sleep(.05)
                assert read("document.fonts.ready.then(()=>el('panel').value)") == "software"
                yield send, read
        finally:
            proc.terminate()
            proc.wait(timeout=10)
            time.sleep(.15)


SNAPSHOT = """(()=>{
 const all=s=>Array.from(document.querySelectorAll(s)).filter(x=>x.offsetWidth);
 const clipped=all('h1,h2,h3,p,button,input,select,summary,main,header,nav,td,th,span,div,label,a')
 .filter(x=>x.clientWidth>1&&x.scrollWidth>x.clientWidth+1).map(x=>[x.tagName,x.id,x.innerText.slice(0,35)]);
 const spare=all('select').map(x=>{
  const c=document.createElement("canvas").getContext("2d");c.font=getComputedStyle(x).font;
  return x.clientWidth-c.measureText(x.selectedOptions[0].text).width;
 });
 return {width:innerWidth,scroll:document.documentElement.scrollWidth,clipped,spare,dir:document.dir,
   lang:document.documentElement.lang,requests:performance.getEntriesByType("resource").length,
   ids:all('.entry').map(x=>x.dataset.id),rows:all('#comparison tbody tr').map(
    x=>[x.dataset.method,...Array.from(x.cells,c=>c.textContent.trim()).slice(1)]),
   bars:all('.rail').map(x=>x.firstChild.offsetWidth/x.clientWidth),
   bad:all('article a').filter(x=>!x.href.startsWith('https://www.sec.gov/')).length}
})()"""


def verify(send, read, data, args):
    failures, timings, scans = [], [], 0
    if args.axe:
        read(args.axe.read_text() + "\n;true")
    if args.screenshots:
        args.screenshots.mkdir(exist_ok=True, parents=True)

    def key(name, code):
        for kind in ("keyDown", "keyUp"):
            send("Input.dispatchKeyEvent", type=kind, key=name, code=name, windowsVirtualKeyCode=code,
                 text="\r" if name == "Enter" and kind == "keyDown" else "")

    key("Tab",9)
    assert read("document.activeElement.id") == "language"
    key("Enter",13)
    assert read("document.dir") == "rtl"
    key("Enter",13)
    for expected in ("forecastsLink","historyLink","filingsLink"):
        key("Tab",9)
        assert read("document.activeElement.id") == expected
    key("Tab",9)
    key("Enter",13)
    assert read("document.activeElement.id") == "panel"
    key("ArrowDown",40)
    assert read("el('panel').value") == "holiday"
    key("Tab",9)
    send("Input.insertText",text="missing issuer")
    assert read("!!el('empty')") is True
    key("Tab",9)
    key("Enter",13)
    assert read("el('search').value") == ""
    key("Tab",9)
    key("Tab",9)
    key("Enter",13)
    assert read("document.querySelector('.entry').open")
    read("el('language').click()")
    assert read("document.querySelector('.entry').open && el('panel').value==='holiday'")
    read("el('language').click()")

    def check(name, capture=False):
        nonlocal scans
        s = read(SNAPSHOT)
        assert s["lang"] == lang and s["dir"] == ("ltr" if lang == "en" else "rtl")
        assert not s["requests"] and not s["bad"]
        if s["clipped"] or min(s["spare"],default=35)<31 or s["scroll"]>s["width"]:
            failures.append([name,lang,width,s["clipped"],s["spare"],s["scroll"]])
        if capture and width in (1280,320,390):
            if args.screenshots:
                read("scrollTo(0,0)")
                clip = dict(x=0,y=0,width=width,height=min(1800,read("document.body.scrollHeight")),scale=1)
                result = send("Page.captureScreenshot",format="png",captureBeyondViewport=True,clip=clip)
                (args.screenshots/f"{name}-{width}-{lang}.png").write_bytes(base64.b64decode(result["data"]))
            if args.axe and width != 390:
                scans += 1
                violations = read("""axe.run(document,{runOnly:{type:'tag',
                  values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}}).then(
                  r=>r.violations.map(x=>[x.id,x.nodes.map(n=>n.target)]))""")
                if violations:
                    failures.append([name,lang,width,violations])
        return s

    states = 0
    for width in (1280,1041,931,791,720,621,420,390,320):
        send("Emulation.setDeviceMetricsOverride", width=width,height=980,deviceScaleFactor=1,mobile=False)
        for lang in ("en","he"):
            read(f"state.he={'true' if lang=='he' else 'false'};render();location.hash='forecasts';navigate()")
            for panel, calls in data["panels"].items():
                timings.append(read(f"""(()=>{{const t0=performance.now();reset('{panel}');
                   for(const d of document.querySelectorAll('.entry'))d.open=true;
                   void document.body.offsetHeight;return performance.now()-t0}})()"""))
                s = check(panel,panel in ("software","q2-screened","annual-original"))
                states += 1
                assert s["ids"] == [r if isinstance(r,str) else r["cik"] for r in calls[:7]]
                if width in (1280,320) and len(calls)>7:
                    for page_start in range(7,len(calls),7):
                        read("el('next').click();for(const d of el('list').children)d.open=true")
                        assert check(panel)["ids"] == calls[page_start:page_start+7]
                        states+=1
                    assert read("el('next').disabled")
                    read("el('prev').click()")
                    assert read("!el('next').disabled")
                    for filt, field1, field2 in (("both","both","third"),("bothV6","both","v6"),
                                                 ("third","third","nine")):
                        subset = [r for r in calls if (q:=data["issuers"][r].get("quarter"))
                                  and q[field1]!=q[field2]]
                        read(f"el('filter').value='{filt}';el('filter').dispatchEvent(new Event('change'))")
                        assert check(panel)["ids"] == subset[:7]
                        states+=1
                    read("el('reset').click()")
                    target = calls[-1]
                    read(f"el('search').value='{target}';el('search').dispatchEvent(new Event('input'))")
                    assert check(panel)["ids"] == [target]
                    states+=1
            read("location.hash='history';navigate()")
            for key, group in data["history"].items():
                h,scope=key.split("-")
                for display in ("scores","positive","neutral","negative"):
                    read(f"Object.assign(state,{{horizon:'{h}',scope:'{scope}',display:'{display}',candidate:'both'}});historyView()")
                    s=check("history",key=="q1-all" and display=="scores")
                    states+=1
                    assert len(s["rows"]) == len(METHODS)
                    for i, (m,*values) in enumerate(s["rows"]):
                        model = group["models"][m]
                        if display=="scores":
                            assert [int(values[0]),int(values[-1])] == [model["hits"],model["severe"]]
                            rate=model["hits"]/group["n"]
                            assert abs(s["bars"][i]-rate)<.015
                            assert abs(float(values[1][:-1])-100*rate)<.0051
                        else:
                            actual,fp,fn=model["errors"][display]
                            assert list(map(int,values))==[actual,actual-fn+fp,actual-fn,fp,fn]
                if width in (1280,931,320):
                    for candidate in METHODS:
                        read(f"el('candidate').value='{candidate}';el('candidate').dispatchEvent(new Event('change'))")
                        check(key+"-"+candidate)
                        states+=1
                        intervals = group["intervals"][candidate]
                        shown = read("""Array.from(document.querySelectorAll('#uncertainty tbody tr'),
                          r=>Array.from(r.cells,c=>c.textContent.trim().replaceAll('−','-')).slice(1))""")
                        for row,entry in zip(shown,intervals.values(),strict=True):
                            assert abs(float(row[0])-100*entry["gain"])<.0051
                            assert row[1] == f"{entry['won']} / {entry['lost']}"
                            for unit,text in zip(("cik","sic","year","linked"),row[2:],strict=True):
                                assert all(abs(float(v)-100*expected)<.0051 for v,expected in
                                           zip(text.split(" … "),entry[unit][1:],strict=True))
            read("location.hash='filings';navigate();for(const d of el('method').children)d.open=true")
            check("filings",True)
            states+=1
    for lang,section in (("he","history"),("en","filings"),("he","filings"),("en","history")):
        send("Page.navigate",url=(HERE/"index.html").as_uri()+f"?lang={lang}#{section}")
        time.sleep(.25)
        assert read("[document.documentElement.lang,scrollY,document.querySelector('article:not([hidden])').id]")==[lang,0,section]
        states+=1
    print(states,"layout states,",scans,"axe scans. Slowest expanded list",round(max(timings),2),"ms.")
    print(len(failures),"issues.",failures[:8])
    assert not failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--axe",type=Path)
    parser.add_argument("--screenshots",type=Path)
    args=parser.parse_args()
    generate(check=True)
    with chrome() as (send,read):
        verify(send,read,load(),args)

