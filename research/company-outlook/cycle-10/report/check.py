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
from build import HERE, TESTS, BASES, generate, load


@contextmanager
def chrome(path=HERE / "index.html"):
    # The DevTools endpoint belongs only to this temporary test browser.
    with tempfile.TemporaryDirectory(prefix="outlook10-") as profile:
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
                send("Page.navigate", url=path.as_uri())
                for _ in range(100):
                    if read("document.querySelectorAll('#cases .entry').length>0"):
                        break
                    time.sleep(.05)
                assert read("document.fonts.ready.then(()=>el('sample').value)") == "final"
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
   ids:all('.entry').map(x=>x.dataset.id),rows:all('#plot tbody tr[data-model]').map(
    x=>[x.dataset.model,...Array.from(x.cells,c=>c.textContent.trim()).slice(1)]),
   bars:all('#plot .rail').map(x=>x.firstChild.offsetWidth/x.clientWidth),
   bad:all('article a').filter(x=>!x.href.startsWith('https://')&&!x.hash).length}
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

    def change(id_, value):
        return read(f"""el('{id_}').value={json.dumps(str(value))};
         el('{id_}').dispatchEvent(new Event('change'));true""")

    def check(name, capture=False):
        nonlocal scans
        s = read(SNAPSHOT)
        assert s["lang"] == lang and s["dir"] == ("ltr" if lang == "en" else "rtl")
        assert not s["requests"] and not s["bad"]
        if s["clipped"] or min(s["spare"], default=35)<31 or s["scroll"]>s["width"]:
            failures.append([name,lang,width,s["clipped"],s["spare"],s["scroll"]])
        if capture and width in (1280,320,390):
            if args.screenshots:
                read("scrollTo(0,0)")
                clip = dict(x=0,y=0,width=width,height=min(1800,read("document.body.scrollHeight")),scale=1)
                result = send("Page.captureScreenshot",format="png",captureBeyondViewport=True,clip=clip)
                (args.screenshots/f"{name}-{width}-{lang}.png").write_bytes(base64.b64decode(result["data"]))
            if args.axe and width != 390:
                scans += 1
                violations = read("""axe.run(document).then(
                  r=>r.violations.map(x=>[x.id,x.nodes.slice(0,4).map(n=>n.target)]))""")
                if violations:
                    failures.append([name,lang,width,violations])
        return s

    # Real tab stops, typing and selection. A language change retains expanded rows.
    key("Tab",9)
    assert read("document.activeElement.id")=="language"
    key("Enter",13)
    assert read("document.dir")=="rtl"
    key("Enter",13)
    key("Tab",9)
    key("Tab",9)
    assert read("document.activeElement.hash")=="#forecasts"
    key("Enter",13)
    time.sleep(.08)
    key("Tab",9)
    key("Enter",13)
    assert read("document.activeElement.id")=="panel"
    key("ArrowDown",40)
    key("Tab",9)
    assert read("document.activeElement.id")=="search"
    send("Input.insertText",text="not an issuer")
    assert not read("el('list').querySelectorAll('details').length")
    key("Tab",9)
    key("Tab",9)
    key("Enter",13)
    assert read("document.activeElement.id==='search' && !el('search').value")
    key("Tab",9)
    key("Tab",9)
    key("Tab",9)
    key("Enter",13)
    assert read("el('list').firstChild.open")
    read("el('language').click()")
    assert read("el('list').firstChild.open")
    read("el('language').click()")
    states=0
    group_names = ("final","early","q3final","q3early","known")
    panels = read("Object.keys(panels())")
    groups = {sample:[r for r in data["rows"] if r["sample"]==sample] for sample in group_names}
    for width in (1280,1061,816,768,621,390,320):
        send("Emulation.setDeviceMetricsOverride",width=width,height=980,deviceScaleFactor=1,mobile=False)
        for lang in ("en","he"):
            read("location.hash='results';state.he="+str(lang=="he").lower()+";render()")
            read("el('matrix').open=true;el('effects').open=true")
            for sample in group_names:
                change("sample",sample)
                for m in TESTS:
                    timings.append(read(f"""(()=>{{const start=performance.now();el('candidate').value='{m}';
                     el('candidate').dispatchEvent(new Event('change')); el('cases').firstChild.open=true;
                     const height=document.body.offsetHeight;return performance.now()-start}})()"""))
                    check_name=f"{sample}-{m}"
                    s=check(check_name,sample=="final" and m=="accel")
                    states+=1
                    valid=[r for r in groups[sample] if r["actual"] and r["calls"].get(m)]
                    if not valid:
                        assert not s["rows"]
                    else:
                        assert s["rows"][0][0]==m
                        for row,bar in zip(s["rows"],s["bars"],strict=True):
                            model, hits, acc, balanced, f1, rev = row
                            subset=[r for r in valid if r["calls"].get(model)]
                            n=len(subset)
                            correct=sum(r["calls"][model]==r["actual"] for r in subset)
                            rate=correct/n
                            opposite=sum({r["calls"][model],r["actual"]}=={"positive","negative"} for r in subset)
                            assert hits==f"{correct} / {n}" and int(rev.replace(",",""))==opposite
                            assert abs(float(acc[:-1])-100*rate)<.0051 and abs(bar-rate)<.015
                if sample!="known":
                    for evidence in (("clear","strict","isolated") if sample=="final" else ("clear","strict")):
                        change("evidence",evidence)
                        expected=sum("exposed" not in r["flags"] if evidence=="clear" else r[evidence] for r in groups[sample])
                        if evidence=="isolated":
                            assert expected==12
                            assert read("cohort().filter(r=>r.actual).length===7&&hits(cohort(),'third')===5&&cohort().every(r=>r.calls.accel===r.calls.third)")
                        assert read("cohort().length")==expected
                        check("scope-"+evidence)
                        states+=1
            change("sample","final")
            change("candidate","accel")
            change("year","2020")
            read("el('sic').selectedIndex=1;el('sic').dispatchEvent(new Event('change'))")
            assert read("cohort().length && cohort().every(r=>r.sic===state.sic&&+r.year===2020)")
            check("industry")
            read("el('find').value='not an issuer';el('find').dispatchEvent(new Event('input'))")
            assert not read("el('cases').querySelectorAll('details').length")
            read("el('clear').click();el('pages').lastChild.click()")
            assert read("state.index===1")
            change("kind","severe")
            assert read("el('cases').querySelectorAll('details').length>0")
            check("filtered")
            read("resetCompany();location.hash='forecasts';navigate()")
            for panel in panels:
                change("panel",panel)
                ids=read(f"selected('{panel}').map(x=>typeof x==='string'?x:x.sample?x.sample+'-'+x.year+'-'+x.cik:x.cik)")
                for i in range(0,len(ids),7):
                    if i:
                        read("el('paging').lastChild.click()")
                    read("for(const d of el('list').children)d.open=true")
                    s=check("pending-"+panel,i==0 and panel=="forward")
                    assert s["ids"]==ids[i:i+7]
                    states+=1
                if len(ids)>7:
                    assert read("el('paging').lastChild.disabled")
                if not read("el('filterBox').hidden"):
                    for filt in read("[...el('filter').options].map(o=>o.value)"):
                        change("filter",filt)
                        check(f"{panel}-{filt}")
                        states+=1
            read("location.hash='precision';navigate()")
            for sample in group_names:
                change("group",sample)
                for m in (TESTS if width in (1280,320) else ("accel","debt")):
                    change("test",m)
                    check("interval-"+sample+"-"+m,sample=="final" and m=="accel")
                    states+=1
            read("location.hash='review';navigate();for(const d of el('methods').children)d.open=true")
            for symbol in read("[...el('guide').options].map(o=>o.value)"):
                change("guide",symbol)
                read("for(const d of el('guideList').children)d.open=true")
                check("guidance-"+symbol,symbol=="MU")
                states+=1
            read("state.guide='MU';state.group='final';state.test='accel';state.reference='third'")
    for lang,section in (("he","results"),("en","forecasts"),("he","precision"),("en","review")):
        send("Page.navigate",url=(HERE/"index.html").as_uri()+f"?lang={lang}#{section}")
        for _ in range(100):
            time.sleep(.05)
            if read("document.readyState==='complete'&&document.querySelector('#cases details')!==null"):
                break
        assert read("[document.documentElement.lang,document.querySelector('article:not([hidden])').id]")==[lang,section]
        states+=1
    print(states,"offline states,",scans,"axe scans. Candidate change and open row p95",
          round(sorted(timings)[int(len(timings)*.95)],1),"ms. Max",round(max(timings),1),"ms.")
    print(len(failures),"issues.",failures[:8])
    assert not failures


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--axe",type=Path)
    parser.add_argument("--screenshots",type=Path)
    args=parser.parse_args()
    generate(check=True)
    with chrome() as (send,read):
        verify(send,read,load(),args)
