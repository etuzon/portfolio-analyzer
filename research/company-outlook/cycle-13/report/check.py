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
from build import HERE, generate


@contextmanager
def chrome(path=HERE / "index.html"):
    # The DevTools endpoint belongs only to this temporary test browser.
    with tempfile.TemporaryDirectory(prefix="outlook13-") as profile:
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
                    if read("document.querySelectorAll('#content .stats').length>0"):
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
   bad:all('main a').filter(x=>!x.href.startsWith('https://')&&!x.hash).length,
   error:/undefined|NaN|\[object Object\]/.test(document.body.innerText)}
})()"""


def verify(send, read, args):
    issues = []
    timings = []
    pages = read('Object.keys(routes)')
    if args.axe:
        read(args.axe.read_text() + "\n;true")
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)

    def route(name):
        t = read(f"""(()=>{{history.replaceState(null,'','#{name}');const start=performance.now();
        render(false);scrollTo(0,0);return performance.now()-start}})()""")
        timings.append(t)

    def key(name, code):
        for kind in ("keyDown", "keyUp"):
            send("Input.dispatchKeyEvent", type=kind, key=name, code=name, windowsVirtualKeyCode=code,
                 text="\r" if name == "Enter" and kind == "keyDown" else "")

    def change(item, value, event="change"):
        return read(f"""el('{item}').value={json.dumps(str(value))};
         el('{item}').dispatchEvent(new Event('{event}',{{bubbles:true}}));true""")

    def check(name):
        s = read(SNAPSHOT)
        assert s["lang"] == lang and s["dir"] == ("ltr" if lang == "en" else "rtl")
        assert not s["requests"] and not s["bad"] and not s["error"], (name, lang, width, s)
        if s["clipped"] or min(s["spare"],default=45) < 28 or s["scroll"]>s["width"]:
            issues.append([name,lang,width,s["clipped"][:4],s["spare"],s["scroll"]])

    for lang in ("en","he"):
        if read("document.documentElement.lang") != lang:
            read("el('language').click()")
        for width in (1280,320,390,768,981,1024):
            send("Emulation.setDeviceMetricsOverride",width=width,height=1000,deviceScaleFactor=1,mobile=False)
            read("S.horizon='q1';S.indicator='operating';S.control='season'")
            for name in pages:
                route(name)
                check(name)
                if width in (320,1280,390) and args.screenshots:
                    shot = send("Page.captureScreenshot",format="png")
                    (args.screenshots/f"{name}-{width}-{lang}.png").write_bytes(base64.b64decode(shot["data"]))
                read("document.querySelectorAll('details').forEach(x=>x.open=true)")
                check(name+"-expanded")
                if width in (320,1280) and args.axe:
                    read("document.querySelectorAll('details').forEach((x,i)=>x.open=i<3)")
                    violations = read("""axe.run(document).then(
                    r=>r.violations.map(x=>[x.id,x.nodes.slice(0,3).map(n=>n.target)]))""")
                    if violations:
                        issues.append([name,lang,width,violations])
            if width not in (320,1280):
                continue
            # Read the observed DOM encoding for every matched plot, including missing samples.
            route("summary")
            assert read("document.querySelectorAll('[data-indicator=deterioration][data-control=flat]').length") == 2
            for h in ("q1","fy"):
                read(f"el('horizon-{h}').click()")
                for control in ("season","flat","mode","combined"):
                    change("control",control)
                    check("summary-"+h+"-"+control)
                    for axis in ("issuer","year","cross","linked","sic"):
                        change("axis",axis)
                        read("""(()=>{
                            const trs = Array.from(document.querySelectorAll(".comparison tbody tr"));
                            if(trs.length!==7)throw Error("Missing row");
                            const source=trs.map(tr=>D.metrics.find(r=>r.indicator===tr.querySelector("a").dataset.indicator&&r.horizon===S.horizon&&r.control===S.control));
                            const range=plotRange(source,[S.axis]);
                            source.forEach((r,i)=>{
                              const bars=Array.from(trs[i].querySelectorAll(".hits i"),n=>parseFloat(n.style.width));
                              const expected=+r.graded?[100*r.hits/r.graded,100*r.control_hits/r.graded]:[];
                              if(bars.length!==expected.length||bars.some((a,j)=>Math.abs(a-expected[j])>.0002))throw Error(r.indicator);
                              const diamond=trs[i].querySelector(".interval b"), bounds=trs[i].querySelector(".interval i");
                              const lo=r[S.axis+"_low"],hi=r[S.axis+"_high"];
                              if(Boolean(diamond)!==Boolean(lo&&hi))throw Error("Missing bound");
                              if(diamond&&(
                                Math.abs(parseFloat(diamond.style.left)-50-5000*r.gain/range)>.0002||
                                Math.abs(parseFloat(bounds.style.left)-50-5000*lo/range)>.0002||
                                Math.abs(parseFloat(bounds.style.width)-5000*(hi-lo)/range)>.0002)) throw Error("Range");
                            });
                          })()""")
            route("results")
            for h in ("q1","fy"):
                read(f"el('horizon-{h}').click()")
                for indicator in read("Object.keys(indicators())"):
                    change("indicator",indicator)
                    for control in ("season","flat","mode","combined"):
                        change("control",control)
                        assert read("metric().indicator===el('indicator').value && metric().control===el('control').value")
                        assert read("histories().filter(isGraded).length===+metric().graded")
                        assert read("!(/undefined|NaN/.test(el('content').textContent))")
                    read("document.querySelectorAll('details').forEach(x=>x.open=true)")
                    check("results-"+indicator)
            route("history")
            change("indicator","operating")
            change("control","season")
            read("el('horizon-q1').click()")
            for result, expected in (("graded",636),("win",167),("loss",75),("severe",209)):
                change("result",result)
                assert read("histories().filter(selectedResult).length")==expected
            read("el('reset-cases').click()")
            change("query-cases","does-not-match-any-issuer","input")
            assert read("el('list-cases').querySelectorAll('details').length")==0
            read("el('reset-cases').click()")
            assert read("document.activeElement.id")=="query-cases"
            send("Input.insertText",text="0001808665")
            assert read("el('list-cases').querySelectorAll(':scope > details').length")>0
            key("Tab",9)
            key("Tab",9)
            assert read("document.activeElement.tagName")=="SUMMARY"
            key("Enter",13)
            assert read("el('list-cases').querySelector('details').open")
            read("el('language').click()")
            assert read("el('list-cases').querySelector('details').open && el('query-cases').value==='0001808665'")
            read("el('language').click();el('reset-cases').click()")
            route("forecasts")
            change("query-future","0000001800","input")
            assert read("el('list-future').querySelectorAll(':scope > details').length")==1
            assert read("""(async()=>{
                const changed=new Promise(resolve=>addEventListener("hashchange",resolve,{once:true}));
                const a=el("list-future").querySelector("[data-panel]");
                a.closest("details").open=true;a.click();await changed;
                return el("panel").value===a.dataset.panel && el("query-open").value==="0000001800" &&
                  el("list-open").querySelectorAll(":scope > details").length===1;
            })()""")
            read("el('reset-open').click()")
            check("linked panel")
            read("document.querySelector('[data-period=Q2_2027]').click()")
            assert read("el('wave').value==='new'&&el('period').value==='Q2_2027'")
            read("el('reset-open').click()")
            change("period","guidance")
            assert read("el('list-open').querySelectorAll(':scope > details').length")==6
            assert read("Object.values(D.guidance).every(g=>[...el('list-open').querySelectorAll('a')].some(a=>a.href===g.url))")
            read("el('reset-open').click()")
            route("forecasts")
            read("el('reset-future').click()")
            for h in ("q1","fy"):
                read(f"el('horizon-{h}').click()")
                for indicator in read("Object.keys(indicators())"):
                    change("indicator",indicator)
                    read("document.querySelectorAll('details').forEach(x=>x.open=true)")
                    check("forecasts-"+indicator)
            change("indicator","interest")
            change("query-future","0001637880","input")
            assert read("el('list-future').querySelectorAll(':scope > details').length") == 1
            assert read("""(()=>{
                const test=document.querySelector("details[data-item=interest13]");
                test.open=true;
                return ["+0.72655","-0.23980","132,818,000","127,327,000"].every(k=>test.innerText.includes(k)) &&
                el('list-future').querySelector('.tag.positive').textContent===classes().up;
            })()""")
            check("sensitivity")
            if args.screenshots:
                read("document.querySelector('details[data-item=interest13] h3:last-of-type').scrollIntoView({block:'center'})")
                shot=send("Page.captureScreenshot",format="png")
                (args.screenshots/f"interest-{width}-{lang}.png").write_bytes(base64.b64decode(shot["data"]))
            read("el('reset-future').click()")
            route("finance")
            for control in ("maturity","interest","cash"):
                change("basis",control)
                read("document.querySelectorAll('details').forEach(x=>x.open=true)")
                check("finance-"+control)
            read("el('reset-notes').click()")
            route("peers")
            read("el('peerSet-issuers').click()")
            read("document.querySelectorAll('details').forEach(x=>x.open=true)")
            check("issuers")
            read("el('peerSet-pairs').click()")
            route("limits")
            for effect in ("1","3","5","10"):
                read(f"el('effect-{effect}').click()")
                check("limits-"+effect)
            read("S.effect='3';S.axis='cross'")
        # Read every top-level record. Nested original amounts are details too.
        def paginate(list_name, expected):
            result=read(fr"""(()=>{{
              const seen=new Set();
              for(let i=0;i<300;i++){{
                for(const item of el("list-{list_name}").querySelectorAll(":scope > details")){{
                  if(seen.has(item.dataset.item)||/undefined|NaN|\[object Object\]/.test(item.textContent))throw Error(item.dataset.item);
                  seen.add(item.dataset.item);
                }}
                const next=el("page-{list_name}-1"); if(!next||next.disabled)break;next.click();
              }}
              el("reset-{list_name}").click();return seen.size;
            }})()""")
            assert result==expected,(lang,list_name,result)
        for section,name,count in (("pending","open",2111),("finance","notes",232),("peers","pairs",24),("peers","issuers",192)):
            route(section)
            if section=="peers":
                read(f"el('peerSet-{name}').click()")
            paginate(name,count)
        read("el('peerSet-pairs').click()")
        for section,name in (("forecasts","future"),("history","cases")):
            route(section)
            for h in ("q1","fy"):
                read(f"el('horizon-{h}').click()")
                for indicator in read("Object.keys(indicators())"):
                    change("indicator",indicator)
                    paginate(name,181 if name=="future" else 850 if h=="q1" else 781)
        print(lang,"pagination and controls passed",flush=True)
    print("Initial offline load in ms",read("performance.getEntriesByType('navigation')[0].loadEventEnd"))
    print(len(timings),"section renders, maximum ms",max(timings),"issues",len(issues))
    for item in issues[:24]:
        print(item)
    assert not issues

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--axe",type=Path)
    parser.add_argument("--screenshots",type=Path)
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Run without -O to preserve consistency checks")
    assert (HERE/"index.html").read_text() == generate()
    with chrome() as (send,read):
        verify(send,read,args)
