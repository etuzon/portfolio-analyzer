"""Check the standalone chart in a disposable, offline Chromium profile."""

import base64
import json
import re
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from spec import C4 as ROOT, PHASES, TEMP, table
from statistics_check import intervals, scores

PROJECT = ROOT.parents[2]
sys.path[:0] = [str(PROJECT), str(PROJECT / "tests")]
import conftest  # noqa: F401,E402  Isolate before importing test fixtures.
from test_native_account_history_qa import chromium  # noqa: E402

INDEX = ROOT / "report/index.html"
ART = TEMP / "f011-cycle4-qa"
MODELS = ("v6", "margin_peers", "persistence", "neutral")
SELECTION = ("all", "changed_set", "unseen_group", "no_RBI_selected")
ISSUED = {}
DATA = {}
for p in PHASES:
    ISSUED[p] = len(table(p, "predictions"))
    graded = list(table(p, "comparisons").values())
    for subset in SELECTION:
        if subset == "all":
            selected = graded
        elif subset == "no_RBI_selected":
            selected = [r for r in graded if {"0001618755", "0001618756"}.isdisjoint(
                {r["cik"], *r["peers"].split(), *r["other_group"].split()})]
        else:
            selected = [r for r in graded if int(r[subset])]
        for model in MODELS:
            DATA[p, subset, model] = scores(selected, model)
            if model == "margin_peers":
                DATA[p, subset, model].update(intervals(selected, model))


def verify_display(evaluate, lang, phase, subset, width):
    current = evaluate("""(()=>{
    const el=k=>document.getElementById(k), many=s=>[...document.querySelectorAll(s)];
    return {bars:many('.bar').map(b=>[b.dataset.model,b.querySelector('.value').innerText,
       b.querySelector('i').getBoundingClientRect().width/b.querySelector('.track').getBoundingClientRect().width]),
       text:document.body.innerText, gain:el('gain').innerText,ci:el('ci').innerText,
       line:many('.ruler em,.ruler b').map(b=>[parseFloat(b.style.left),parseFloat(b.style.width)]),
       table:many('tbody tr').map(t=>[...t.querySelectorAll('td')].map(c=>c.textContent)),
       locale:[document.documentElement.lang,document.documentElement.dir],
       overflow:many('body,main,section,.bar,.impact,table,td,th,#scope').filter(n=>n.scrollWidth>n.clientWidth+1 && !n.closest('thead[hidden]') && !(n.closest('thead') && getComputedStyle(n.closest('thead')).clipPath!=='none')).map(n=>n.outerHTML.slice(0,90)),
       size:[window.innerWidth,document.documentElement.scrollWidth],
       changes:['corrected','spoiled','unchanged'].map(k=>Number(el(k).innerText)),
       selected:[el('phase').value,el('sample').value], expanded:document.querySelector('details').open,
       requests:performance.getEntriesByType('resource').map(e=>e.name)};
    })()""")
    assert current["locale"] == [lang, "rtl" if lang == "he" else "ltr"]
    assert current["selected"] == [phase, subset] and current["expanded"]
    assert current["size"][0] == width and current["size"][1] <= width and not current["overflow"], (
        lang,
        width,
        current["overflow"],
    )
    assert not current["requests"], current["requests"]
    if lang == "he":
        assert not re.search("[a-zA-Z]{2,}", current["text"].replace("English", ""))
    else:
        assert not re.search("[א-ת]", current["text"].replace("עברית", ""))
    margin = DATA[phase, subset, "margin_peers"]

    def signed(key):
        return "0.00" if not margin[key] else f"{100 * float(margin[key]):+.2f}".replace("-", "−")

    assert current["gain"] == signed("gain")
    assert all(signed(f"cik_gain_{k}") in current["ci"] for k in ("low", "high"))
    scope = evaluate("document.getElementById('scope').innerText")
    numbers = list(map(int, re.findall(r"\d+", scope)))
    denominator = ISSUED[phase] if subset == "all" else DATA[phase, "all", "v6"]["n"]
    assert numbers[:2] == [margin["n"], denominator]
    if subset == "all":
        assert numbers[2] == denominator - margin["n"]
    assert str(margin["cik_clusters"]) in evaluate("document.getElementById('confidence').innerText")
    corrected, spoiled, changed = [int(margin[k]) for k in ("corrected", "spoiled", "changed")]
    assert current["changes"] == [corrected, spoiled, changed - corrected - spoiled]
    lo, hi, gain = [(100 * float(margin[k]) + 20) * 100 / 40 for k in ("cik_gain_low", "cik_gain_high", "gain")]
    line, marker = current["line"]
    assert max(abs(line[0] - lo), abs(line[1] - (hi - lo)), abs(marker[0] - gain)) < 0.001
    assert 0 <= lo <= gain <= hi <= 100
    for key, bar, detail in zip(MODELS, current["bars"], current["table"], strict=True):
        row = DATA[phase, subset, key]
        assert bar[0] == key and f"{row['hits']} / {row['n']}" in bar[1]
        assert f"{float(row['accuracy']):.2%}" in bar[1] and abs(bar[2] - float(row["accuracy"])) < 0.0001
        misses = [f"{row[k+'_fn']} / {row[k+'_actual']}" for k in ("positive", "neutral", "negative")]
        assert detail == misses + [
            str(row["reversals"]),
            f"{float(row['balanced_accuracy']):.2%}",
            f"{float(row['macro_f1']):.2%}",
        ]


def check(command, evaluate):
    def key(name, code):
        for action in ("keyDown", "keyUp"):
            command(
                "Input.dispatchKeyEvent",
                dict(
                    type=action,
                    key=name,
                    code=name,
                    windowsVirtualKeyCode=code,
                    text="\r" if name == "Enter" and action == "keyDown" else "",
                ),
            )

    command("Network.enable")
    command(
        "Network.emulateNetworkConditions",
        dict(offline=True, latency=0, downloadThroughput=0, uploadThroughput=0),
    )
    print(command("Browser.getVersion")["product"])
    for width in (1440, 768, 390, 320):
        command(
            "Emulation.setDeviceMetricsOverride",
            dict(width=width, height=950, mobile=width < 500, deviceScaleFactor=1),
        )
        command("Page.navigate", dict(url=INDEX.as_uri()))
        end = time.monotonic() + 15
        while time.monotonic() < end and not evaluate(
            'document.readyState==="complete" && document.querySelectorAll(".bar").length===4'
        ):
            time.sleep(0.05)
        assert evaluate("document.fonts.ready.then(()=>document.fonts.status==='loaded')")
        assert evaluate("[phase.value,sample.value]") == ["final","all"]
        for expected in ("language", "phase", "sample", "details"):
            key("Tab", 9)
            assert evaluate("document.activeElement.id") == expected
        key("Enter", 13)
        assert evaluate("document.querySelector('details').open")
        for lang in ("en", "he"):
            if lang == "he":
                evaluate("document.querySelector('#language').focus()")
                key("Enter", 13)
                assert evaluate("document.activeElement.id") == "language"
                verify_display(evaluate, lang, "early", "no_RBI_selected", width)
            for phase in ("final", "early"):
                for sample in SELECTION:
                    evaluate(f"""(()=>{{ for (const [k,v] of Object.entries({json.dumps(dict(phase=phase, sample=sample))})) {{
                       let node=document.getElementById(k);node.value=v;node.dispatchEvent(new Event('change'));
                    }}window.scrollTo(0,0);}})()""")
                    verify_display(evaluate, lang, phase, sample, width)
                    if phase == "final" and sample == "all":
                        image = command(
                            "Page.captureScreenshot",
                            dict(
                                format="png",
                                captureBeyondViewport=True,
                                clip=dict(
                                    x=0,
                                    y=0,
                                    width=width,
                                    height=evaluate("document.body.scrollHeight"),
                                    scale=1,
                                ),
                            ),
                        )
                        (ART / f"chart-{lang}-{width}.png").write_bytes(base64.b64decode(image["data"]))
        print(width, "16 states verified")


if __name__ == "__main__":
    ART.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=ART) as tmp:
        with contextmanager(chromium.__wrapped__)(Path(tmp)) as browser:
            check(*browser)
        # The browser may finish an asynchronous write just after the main process exits.
        time.sleep(.5)
