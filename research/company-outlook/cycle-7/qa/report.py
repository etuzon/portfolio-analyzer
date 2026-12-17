"""Offline viewer QA against the independently checked case rows."""

import base64
from contextlib import contextmanager
from decimal import Decimal, ROUND_HALF_UP
from itertools import product
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import time

from contracts import HERE, MAIN, PHASES, TEMP
from cases import table, OUTCOMES

sys.path.insert(0, str(HERE / "qa"))
from decisions import select
from statistics_check import scores, intervals

ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
import conftest  # noqa: F401  Test isolation before fixture imports.
from test_native_account_history_qa import chromium

ART = TEMP / "f011-cycle7-qa"
INDEX = HERE / "report/index.html"


def fixed(rate, signed=False):
    rounded = Decimal.from_float(100 * abs(float(rate))).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
    sign = "−" if rate < 0 else "+" if rate > 0 else ""
    return sign + str(rounded) if signed else str(rounded) + "%"


def oracle():
    rows = {p: table(p + "-grades") for p in PHASES}
    data = {}
    for p, s, o in product(PHASES, ("matched", "full"), OUTCOMES):
        subset = [r for r in select(rows[p], dict(scope=s, outcome=o)) if r["actual"]]
        stats = {m: scores(subset, m) for m in MAIN}
        pairs = [dict(r, v6=r["third"]) for r in subset]
        data[p, s, o] = (stats, scores(pairs, "nine") | intervals(pairs, "nine"))
    return data


STATE = """(()=>{
 const q=s=>document.querySelector(s), all=s=>Array.from(document.querySelectorAll(s));
 const content=sel=>Object.fromEntries(all(sel+' tbody tr').map(tr=>[tr.dataset.model,Array.from(tr.querySelectorAll('td')).map(n=>n.textContent)]));
 return {
  state:[document.documentElement.lang,document.documentElement.dir,q('#phase').value,q('#sample').value,q('[aria-pressed=true]').dataset.outcome],
  text:document.body.innerText, stats:content('#metrics'), errors:content('#errors'),
  gain:q('#gain').innerText, ci:q('#ci').innerText,
  diff:q('#difference').innerText, live:q('#status').innerText,
  markers:[q('.ruler em').style.left,q('.ruler em').style.width,q('.ruler b').style.left].map(parseFloat),
  bars:all('.choice .signal').map(s=>[s.closest('.choice').dataset.outcome,s.dataset.model,
      ...Array.from(s.querySelectorAll('bdi')).map(n=>n.textContent),
      s.querySelector('i').getBoundingClientRect().width/s.querySelector('.track').getBoundingClientRect().width]),
  widths:[innerWidth,document.documentElement.scrollWidth],
  clips:all('main,.panel,.choice,select,.signal .amount,td,tbody th').filter(n=>n.scrollWidth>n.clientWidth+1).map(n=>n.outerHTML.slice(0,100)),
  requests:performance.getEntriesByType('resource').map(r=>r.name)
 };
})()"""


def verify(data, current, lang, width, phase, sample, outcome):
    assert current["state"] == [lang, "rtl" if lang == "he" else "ltr", phase, sample, outcome]
    assert not current["requests"] and current["widths"][0] == width and current["widths"][1] <= width, (
        str(current["requests"])[:80],
        current["widths"],
    )
    assert not current["clips"], (lang, width, current["clips"])
    if lang == "he":
        assert not re.search("[a-zA-Z]{2,}", current["text"].replace("English", ""))
    else:
        assert not re.search("[א-ת]", current["text"].replace("עברית", ""))
    scores_, diff = data[phase, sample, outcome]
    for m in MAIN:
        row = scores_[m]
        assert current["stats"][m] == [
            str(row["hits"]),
            fixed(row["accuracy"]),
            fixed(row["balanced_accuracy"]),
            str(row["reversals"]),
        ]
        misses = [
            f"{row[c + '_fn']} / {row[c + '_actual']}" for c in ("positive", "neutral", "negative")
        ]
        assert current["errors"][m] == [
            *misses,
            str(row["reversals"]),
            fixed(row["balanced_accuracy"]),
            fixed(row["macro_f1"]),
        ]
    for horizon, m, count, rate, size in current["bars"]:
        r = data[phase, sample, horizon][0][m]
        assert count == f"{r['hits']} / {r['n']}" and rate == fixed(r["accuracy"])
        assert abs(size - r["accuracy"]) < 0.0001
    assert len(current["bars"]) == 6
    lo, hi, point = [diff[k] for k in ("cik_gain_low", "cik_gain_high", "gain")]
    assert current["gain"] == fixed(point, True) and current["gain"] in current["live"]
    assert all(fixed(x, True) in current["ci"] for x in (lo, hi))
    left, length, marker = current["markers"]
    assert 0 <= left <= marker <= left + length <= 100
    for x, y in zip((lo, hi, point), (left, left + length, marker)):
        assert abs(x * 5000 / 30 + 50 - y) < 0.001
    changed, won, lost = [diff[k] for k in ("changed", "corrected", "spoiled")]
    assert list(map(int, re.findall(r"\d+", current["diff"]))) == [
        changed,
        won,
        lost,
        changed - won - lost,
    ]


def run(command, evaluate):
    def enter():
        for event in ("keyDown", "keyUp"):
            command(
                "Input.dispatchKeyEvent",
                dict(
                    type=event,
                    key="Enter",
                    code="Enter",
                    windowsVirtualKeyCode=13,
                    text="\r" if event == "keyDown" else "",
                ),
            )

    data = oracle()
    command("Network.enable")
    command(
        "Network.emulateNetworkConditions",
        dict(offline=True, latency=0, downloadThroughput=0, uploadThroughput=0),
    )
    print(command("Browser.getVersion")["product"])
    for width in (1440, 768, 390, 320):
        command(
            "Emulation.setDeviceMetricsOverride",
            dict(width=width, height=970, mobile=width < 500, deviceScaleFactor=1),
        )
        command("Page.navigate", dict(url=INDEX.as_uri()))
        start = time.monotonic()
        while not evaluate(
            'document.readyState==="complete" && document.querySelectorAll(".signal").length===6'
        ):
            assert time.monotonic() - start < 10
            time.sleep(0.05)
        assert evaluate("document.fonts.ready.then(()=>document.fonts.status==='loaded')")
        assert evaluate(STATE)["state"] == ["en", "ltr", "final", "matched", "next"]
        evaluate("document.querySelector('#details').focus()")
        enter()
        assert evaluate("document.querySelector('details').open")
        for lang in ("en", "he"):
            if lang == "he":
                evaluate("document.querySelector('#language').focus()")
                enter()
                assert evaluate("document.activeElement.id") == "language"
            for phase, sample, outcome in product(("final", "early"), ("matched", "full"), OUTCOMES):
                for field, value in (("phase", phase), ("sample", sample)):
                    evaluate(
                        f"(()=>{{const node=document.getElementById('{field}');node.value='{value}';node.dispatchEvent(new Event('change'));}})()"
                    )
                evaluate(f"document.querySelector('[data-outcome={outcome}]').focus()")
                enter()
                evaluate("window.scrollTo(0,0)")
                verify(data, evaluate(STATE), lang, width, phase, sample, outcome)
                if (
                    phase == "final"
                    and sample == "matched"
                    and outcome == "next"
                    and width in (1440, 390)
                ):
                    shot = command(
                        "Page.captureScreenshot",
                        dict(
                            format="png",
                            captureBeyondViewport=True,
                            clip=dict(
                                x=0,
                                y=0,
                                width=width,
                                height=evaluate("document.documentElement.scrollHeight"),
                                scale=1,
                            ),
                        ),
                    )
                    (ART / f"viewer-{width}-{lang}.png").write_bytes(base64.b64decode(shot["data"]))
        print(width, "24 states passed")


if __name__ == "__main__":
    ART.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=ART) as tmp:
        with contextmanager(chromium.__wrapped__)(Path(tmp)) as session:
            run(*session)
        time.sleep(0.4)
