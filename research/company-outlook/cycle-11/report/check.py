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
from build import HERE, generate, load


@contextmanager
def chrome(path=HERE / "index.html"):
    # The DevTools endpoint belongs only to this temporary test browser.
    with tempfile.TemporaryDirectory(prefix="outlook11-") as profile:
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
                    if read("document.querySelectorAll('#content .summary').length>0"):
                        break
                    time.sleep(.05)
                assert read("document.fonts.ready.then(()=>active())") == "summary"
                yield send, read
        finally:
            proc.terminate()
            proc.wait(timeout=10)
            time.sleep(.15)


SNAPSHOT = r"""(()=>{
 const all=s=>Array.from(document.querySelectorAll(s)).filter(x=>x.offsetWidth);
 const clipped=all('h1,h2,h3,p,button,select,summary,main,header,nav,td,th,span,div,label,a')
 .filter(x=>x.clientWidth>1&&x.scrollWidth>x.clientWidth+1).map(x=>[x.tagName,x.id,x.innerText.slice(0,35)]);
 const spare=all('select').map(x=>{
  const c=document.createElement("canvas").getContext("2d");c.font=getComputedStyle(x).font;
  return Math.round(x.clientWidth-c.measureText(x.selectedOptions[0].text).width);
 });
 return {width:innerWidth,scroll:document.documentElement.scrollWidth,clipped,spare,dir:document.dir,
   lang:document.documentElement.lang,requests:performance.getEntriesByType("resource").length,
   ids:all('.entry').map(x=>x.dataset.key),rows:all('#content>.panel tbody tr').map(
    x=>Array.from(x.cells,c=>c.textContent.trim())),
   bars:all('#content>.panel .track').map(x=>x.firstChild.offsetWidth/x.clientWidth),
   bad:all('main a').filter(x=>!x.href.startsWith('https://')&&!x.hash).length,
   error:/undefined|NaN|\[object Object\]/.test(document.body.innerText)}
})()"""


def verify(send, read, data, args, widths=(1280,320)):
    failures, timings, scans, checks = [], [], 0, 0
    if args.axe:
        read(args.axe.read_text() + "\n;true")
    if args.screenshots:
        args.screenshots.mkdir(exist_ok=True, parents=True)

    def key(name, code):
        for kind in ("keyDown", "keyUp"):
            send("Input.dispatchKeyEvent", type=kind, key=name, code=name, windowsVirtualKeyCode=code,
                 text="\r" if name == "Enter" and kind == "keyDown" else "")

    def change(item, value, event="change"):
        return read(f"""el('{item}').value={json.dumps(str(value))};
         el('{item}').dispatchEvent(new Event('{event}'));true""")

    def route(name):
        read(f"history.replaceState(null,'','#{name}');navigate();true")
        assert read("active()") == name

    def check(name, capture=False):
        nonlocal scans, checks
        checks += 1
        s = read(SNAPSHOT)
        assert s["lang"] == lang and s["dir"] == ("ltr" if lang == "en" else "rtl")
        assert not s["requests"] and not s["bad"] and not s["error"], (name, lang, width, s)
        if s["clipped"] or min(s["spare"], default=35)<31 or s["scroll"]>s["width"]:
            failures.append([name,lang,width,s["clipped"][:3],s["spare"],s["scroll"]])
        if capture and width in (1280,320,390):
            if args.screenshots:
                read("scrollTo(0,0)")
                clip = dict(x=0,y=0,width=width,height=min(1800,read("document.body.scrollHeight")),scale=1)
                shot = send("Page.captureScreenshot",format="png",captureBeyondViewport=True,clip=clip)
                (args.screenshots/f"{name}-{width}-{lang}.png").write_bytes(base64.b64decode(shot["data"]))
            if args.axe and width != 390:
                scans += 1
                violations = read("""axe.run(document).then(
                  r=>r.violations.map(x=>[x.id,x.nodes.slice(0,4).map(n=>n.target)]))""")
                if violations:
                    failures.append([name,lang,width,violations])
        return s

    def show():
        read('document.querySelectorAll("details").forEach(x=>x.open=true)')

    def ledger(tab, prefix, expected):
        route(tab)
        read("el('reset').click()")
        seen=set()
        while True:
            show()
            if width==320:
                s=check(tab+"-all")
                ids=s["ids"]
            else:
                ids=read("[...document.querySelectorAll('.entry')].map(n=>n.dataset.key)")
            assert ids and not seen.intersection(ids)
            seen.update(ids)
            if read("el('next').disabled"):
                break
            read("el('next').click()")
        assert len(seen)==expected,(tab,len(seen),expected)
        read("el('reset').click()")
        change(prefix+"Query","no-such-company-000","input")
        assert read("!el('records').childElementCount&&el('pager').hidden")
        read("el('reset').click()")
        assert read("document.activeElement.id")==prefix+"Query"

    # Drive the first complete audit using only the keyboard.
    key("Tab",9)
    assert read("document.activeElement.id")=="language"
    key("Enter",13)
    assert read("document.dir")=="rtl"
    key("Enter",13)
    for _ in range(4):
        key("Tab",9)
    assert read("document.activeElement.hash")=="#audit"
    key("Enter",13)
    time.sleep(.06)
    key("Tab",9)
    key("Enter",13)
    assert read("document.activeElement.id==='auditFlag' && el('auditFlag').value==='comparative'")
    key("Tab",9)
    key("Enter",13)
    assert read("document.activeElement.id==='auditQuery' && !el('auditQuery').value")
    send("Input.insertText",text="0002065708")
    for _ in range(4):
        key("Tab",9)
    key("Enter",13)
    assert read("document.querySelector('.entry').open")
    read("el('language').click()")
    assert read("document.querySelector('.entry').open&&el('auditQuery').value==='0002065708'")
    read("el('language').click();el('reset').click()")
    routes=read("Object.keys(routes)")
    panels=read("[...new Set(outstanding.map(v=>v.panel))]")
    assert len(panels)==15
    for width in widths:
        send("Emulation.setDeviceMetricsOverride",width=width,height=980,deviceScaleFactor=1,mobile=False)
        for lang in ("en","he"):
            if read("document.documentElement.lang")!=lang:
                read("el('language').click()")
            for tab in routes:
                route(tab)
                if tab in ("audit","forecasts","international"):
                    read("el('reset').click()")
                    read("document.querySelector('.entry').open=true")
                if tab=="reading":
                    show()
                check(tab,True)
            route("results")
            for sample in data["sets"]:
                pos=data["sets"].index(sample)
                timings.append(read("""(()=>{const start=performance.now();
                  document.querySelectorAll('[data-set]')[%d].click();
                  const first=document.querySelector('.entry');if(first)first.open=true;
                  const end=document.body.offsetHeight;return performance.now()-start})()""" % pos))
                if read("!!el('resultFamily')"):
                    for family in ("core", "economic", "accounts", "additions", "withhold", "all"):
                        change("resultFamily", family)
                        check(family)
                show()
                s=check("results-"+sample["id"])
                assert len(s["rows"])==len(sample["metrics"])
                bars=iter(s["bars"])
                for row,metric in zip(s["rows"],sample["metrics"],strict=True):
                    assert row[1]==f'{metric["hits"]:,} / {metric["n"]:,}' and row[4]==f'{metric["issued"]:,} / {sample["attempts"]:,}'
                    if metric["n"]:
                        assert int(row[6].replace(",",""))==metric["severe"]
                        rate=metric["hits"]/metric["n"]
                        assert abs(float(row[3][:-1])-100*rate)<.0051 and abs(next(bars)-rate)<.016
                assert not list(bars)
                route("confidence")
                read("document.querySelectorAll('[data-set]')[%d].click()"%pos)
                if read("!!el('confFamily')"):
                    change("confFamily", "all")
                show()
                check("confidence-"+sample["id"])
                route("results")
            route("audit")
            for key,count in (("comparative",22),("attribution",46),("changed",1),("strict",5),("earlier",0)):
                change("auditFlag",key)
                assert read("el('status').innerText.includes(' "+str(count)+" ')") if count else not read("el('records').childElementCount")
                check("filter-"+key)
            read("el('reset').click()")
            change("auditQuery","Andersen","input")
            show()
            assert "67,968,000" in read("el('records').innerText")
            assert "-8,981,000" in read("el('records').innerText")
            check("andersen",True)
            read("el('reset').click()")
            route("forecasts")
            for group in panels:
                change("openPanel",group)
                assert read("document.querySelectorAll('.entry').length>0")
                show()
                check("forecast-"+group)
            read("el('reset').click()")
            if width in (1280,320):
                ledger("forecasts","open",409)
                ledger("international","foreign",429)
                ledger("audit","audit",77)
            if width==320:
                for tab,field in [("audit","auditFlag"),("international","foreignGrade"),("forecasts","openFilter")]:
                    route(tab)
                    for value in read("[...el('"+field+"').options].map(o=>o.value)"):
                        change(field,value)
                        check(field+"-"+value)
                    read("el('reset').click()")
    for typ in (("deuteranopia","achromatopsia") if width==320 else ()):
        send("Emulation.setEmulatedVisionDeficiency",type=typ)
        route("results")
        check(typ,True)
    send("Emulation.setEmulatedVisionDeficiency",type="none")
    print(checks,"offline states,",scans,"axe scans. Re-render p95",
          round(sorted(timings)[int(len(timings)*.95)],1),"ms. Max",round(max(timings),1),"ms.")
    print(len(failures),"issues.",failures[:14])
    assert not failures


def cases(send, read, screens):
    """Open each historical record, both input panels and the reviewed-case filters."""
    for lang,width in (("he",320),("en",841)):
        send("Emulation.setDeviceMetricsOverride",width=width,height=980,deviceScaleFactor=1,mobile=False)
        read("state.he="+str(lang=="he").lower()+";history.replaceState(null,'','#results');render()")
        for mode in ['annual','q1']:
            read("state.resultSet='"+mode+"';state.casePage=0;state.resultFamily='core';state.caseFilter='all';state.caseQuery='';render()")
            n=0
            while True:
                stats=read(r"""(()=>{
                        const rows=[...document.querySelectorAll('.entry')];
                        const hidden=rows.filter(r=>[...r.querySelectorAll('details')].length!==2);
                        const broken=rows.filter(r=>/undefined|NaN|\[object Object\]/.test(r.textContent));
                        const issuers=rows.filter(r=>!r.querySelectorAll("a[href^='https://']").length);
                        for (const x of document.querySelectorAll('details'))x.open=true;
                        const more=!el("next").disabled;
                        const clipped=[...document.querySelectorAll('.entry .panel,.entry,.entry .inside')].filter(x=>x.clientWidth&&x.scrollWidth>x.clientWidth+1).map(a=>a.innerText.slice(0,50));
                        if(more)el("next").click();
                        return [rows.length,more,hidden.length,broken.length,issuers.length,clipped];
                })()""")
                n+=stats[0]
                assert stats[2:]==[0,0,0,[]], (mode,n,stats)
                if not stats[1]:break
            assert n == 850
            print(mode,lang,n,"historical records verified")
            read('el("reset").click();el("caseFilter").value="examined";el("caseFilter").dispatchEvent(new Event("change"));document.querySelector(".entry").open=true')
            assert read('document.querySelectorAll(".entry").length')==(5 if mode=='annual' else 7)
            if lang=="he" and mode=="q1":
                assert read('document.querySelector(".entry .inside p+p bdi")?.innerText')=="-44.38"
            if screens:
                read('document.querySelector(".entry").scrollIntoView({block:"start"})')
                shot=send("Page.captureScreenshot",format="png")
                (screens/f"record-{mode}-{width}-{lang}.png").write_bytes(base64.b64decode(shot["data"]))


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases",action="store_true",help="Only run the full historical record check")
    parser.add_argument("--axe",type=Path)
    parser.add_argument("--screenshots",type=Path)
    args=parser.parse_args()
    generate(check=True)
    if args.cases:
        if args.screenshots:
            args.screenshots.mkdir(exist_ok=True, parents=True)
        with chrome() as (send,read):
            cases(send, read, args.screenshots)
        raise SystemExit(0)
    for widths in ((1061,901),(841,768),(636,390),(1280,320)):
        with chrome() as (send,read):
            verify(send,read,load(),args,widths)
