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
    with tempfile.TemporaryDirectory(prefix="outlook12-") as profile:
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
            read("S.h='annual';S.method='nine'")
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
            if width in (320,1280):
                route("summary")
                for h in ("annual","fourth","q1","q2"):
                    read(f"el('h-{h}').click()")
                    bars = read("[...document.querySelectorAll('.chart .track i')].map(x=>parseFloat(x.style.width))")
                    expected = read("['v6','third','nine','persistence','neutral'].map(k=>{const r=metric(S.h,k);return 100*r.hits/r.n})")
                    assert len(bars)==5 and all(abs(a-b)<.0002 for a,b in zip(bars,expected))
                route("confidence")
                for h in ("annual","fourth","q1","q2"):
                    read(f"el('h-{h}').click()")
                    for dim in ("constant","evidence","support","tier"):
                        read(f"el('dim-{dim}').click()")
                        check("calibration-"+h+"-"+dim)
                route("history")
                for h in ("annual","fourth","q1","q2"):
                    read(f"el('h-{h}').click()")
                    change("family","all")
                    check("all-"+h)
                    read("""for (const option of [...el('method').options]){
                      S.method=option.value;render();
                      if (/undefined|NaN/.test(el('content').textContent))throw Error(S.method)
                    }""")
                    change("family","main")
                change("method","seasonal")
                read("el('h-annual').click()")
                assert read("el('method').value")=="v6"
                route("audit")
                change("query-companies","not-found","input")
                assert read("document.querySelectorAll('#list-companies details').length")==0
                read("el('reset-companies').click()")
                assert read("document.activeElement.id")=="query-companies"
                send("Input.insertText",text="0001555280")
                assert read("document.querySelectorAll('#list-companies details').length")==1
                for _ in range(6):
                    key("Tab",9)
                assert read("document.activeElement.tagName")=="SUMMARY",read("document.activeElement.outerHTML.slice(0,150)")
                key("Enter",13)
                assert read("document.querySelector('#list-companies details').open")
                read("el('language').click()")
                assert read("document.querySelector('#list-companies details').open&&el('query-companies').value==='0001555280'")
                read("el('language').click();el('reset-companies').click()")
                change("query-companies","0001815566","input")
                assert read("el('list-companies').textContent.includes('57,185,933') && el('list-companies').textContent.includes('57,203,388')")
                read("document.querySelector('#list-companies details').open=true")
                check("infobird")
                read("el('reset-companies').click()")
                route("pending")
                read("document.querySelector('[data-period=Q2_2027]').click()")
                assert read("el('wave').value==='new'&&el('period').value==='Q2_2027'")
                read("el('reset-open').click()")
                change("period","guidance")
                assert read("document.querySelectorAll('#list-open details').length")==6
                assert read("Object.values(D.guidance).every(g=>[...el('list-open').querySelectorAll('a')].some(a=>a.href===g.url))")
                read("el('reset-open').click()")
                route("peers")
                for method in read("Object.keys(approachLabels())"):
                    change("approach",method)
                    for number in (1,2,3):
                        change("size",number)
                        check("peers-"+method)
                change("approach","expert")
                change("size","2")
        for name, list_name, count in [("pending","open",2111),("audit","companies",784)]:
            route(name)
            result=read(f"""(()=>{{
            const seen=new Set();let pages=0;
            do {{
              for(const node of el("list-{list_name}").querySelectorAll("details")){{
                if(seen.has(node.dataset.item)||/undefined|NaN/.test(node.innerHTML))throw Error(node.dataset.item);
                seen.add(node.dataset.item);
              }}
              const next=el("page-{list_name}-1"); if(!next||next.disabled)break; next.click();
            }}while(++pages<300);
            el("reset-{list_name}").click();return seen.size;
            }})()""")
            assert result==count,(name,lang,result)
    print('Initial load in ms',read("performance.getEntriesByType('navigation')[0].loadEventEnd"))
    print(len(timings),'section renders. Maximum ms', max(timings), 'issues', len(issues))
    for issue in issues[:25]:
        print(issue)
    assert not issues


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--axe",type=Path)
    parser.add_argument("--screenshots",type=Path)
    args = parser.parse_args()
    assert (HERE/"index.html").read_text() == generate()
    with chrome() as (send,read):
        verify(send,read,args)
