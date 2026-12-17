"""Offline browser replay from independently checked case rows in both languages."""

import base64
import re
import sys
import time
from contextlib import contextmanager
from decimal import ROUND_HALF_UP, Decimal
from itertools import product
from math import ceil
from pathlib import Path
from tempfile import TemporaryDirectory

from oracle import HERE, SEVEN, records, rows
from results8 import PRIMARY, paired, scope, scores

ROOT = HERE.parents[2]
WORK = ROOT / ".runtime/f012-qa"
INDEX = HERE / "report/index.html"
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
import conftest  # noqa: F401  Isolate all imports from runtime configuration.
from test_native_account_history_qa import chromium


def fmt(x, signed=False):
    n = Decimal.from_float(abs(float(x)) * 100).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
    sign = "−" if x < 0 else "+" if x > 0 else ""
    return sign + str(n) if signed else str(n) + "%"


def expected():
    data = {}
    attempts = records(SEVEN / "attempts.csv")
    for phase in ("early", "final"):
        cases = rows(phase + "-grades")
        graded = [r for r in cases if r["actual"]]
        n = sum((int(r["year"]) < 2020) == (phase == "early") for r in attempts)
        for sample, ref in product(("all", "clear"), ("v6", "third")):
            valid = scope(graded, sample)
            cells = {m: scores(valid, m) for m in PRIMARY}
            deltas = {m: paired(valid, m, ref) for m in PRIMARY if m != ref}
            counts = [n, len(cases), len(graded), len(valid), len({r["cik"] for r in valid})]
            control = sum(r["actual"] == r["flat_both"] for r in valid)
            data[phase, sample, ref] = (cells, deltas, counts, control)
    return data


SNAPSHOT = """(()=>{
 const one=s=>document.querySelector(s), all=s=>Array.from(document.querySelectorAll(s));
 const table=s=>Object.fromEntries(all(s+' tbody tr').map(r=>[r.dataset.model,Array.from(r.cells).slice(1).map(c=>c.textContent)]));
 return {
  filters:['phase','scope','base'].map(id=>one('#'+id).value),
  lang:document.documentElement.lang,dir:document.documentElement.dir,
  text:document.body.innerText, live:one('#status').textContent,
  scope:one('#scopeNote').textContent, control:one('#control').textContent,
  pending:one('#pending').innerText,warning:!one('#warning').hidden,
  open:all('details').every(n=>n.open),options:all('select').map(n=>n.selectedOptions[0].text),
  stats:table('#compare'),errors:table('#errors'),
  links:all('.links a').map(n=>n.getAttribute('href')),
  widths:[innerWidth,document.documentElement.scrollWidth],
  clips:all('main,label,select,section,details,tbody th,tbody td,p:not(.sr),summary').filter(n=>n.clientWidth>0&&n.scrollWidth>n.clientWidth+1).map(n=>n.outerHTML.slice(0,90)),
  plots:Object.fromEntries(all('.plot').map(n=>[n.closest('tr').dataset.model,
     [n.firstChild.style.left,n.firstChild.style.width,n.lastChild.style.left].map(parseFloat)])),
  axis:all('.axis span').map(n=>n.textContent),
  remote:performance.getEntriesByType('resource').map(n=>n.name)
 };
})()"""


def verify(actual, data, lang, width, phase, sample, ref):
    cells, deltas, counts, control = data[phase, sample, ref]
    assert actual["filters"] == [phase, sample, ref]
    assert (actual["lang"], actual["dir"]) == (lang, "rtl" if lang == "he" else "ltr")
    assert (
        actual["open"]
        and actual["widths"][0] == width
        and actual["widths"][1] <= width
        and not actual["remote"]
    ), (actual["open"], actual["widths"], actual["remote"])
    assert not actual["clips"], (lang, width, actual["clips"])
    assert all(s in actual["live"] for s in actual["options"])
    assert actual["links"] == [
        "../README.md",
        "../protocol.md",
        f"../{phase}-grades.csv",
        f"../{phase}-contrasts.csv",
    ]
    assert all((INDEX.parent / path).is_file() for path in actual["links"])
    assert all(str(s) in actual["pending"] for s in ("29", "31", "30/06/2027"))
    assert list(map(int, re.findall(r"\d+", actual["scope"].replace(",", "")))) == counts
    assert list(map(int, re.findall(r"\d+", actual["control"]))) == [control, cells["both"]["hits"]]
    assert actual["warning"] == (counts[3] < 30)
    if lang == "he":
        assert not re.search("[A-Za-z]{2,}", actual["text"].replace("English", ""))
    else:
        assert not re.search("[א-ת]", actual["text"].replace("עברית", ""))
    maximum = max(
        abs(r[field]) for r in deltas.values() for field in ("cik_gain_low", "cik_gain_high", "gain")
    )
    limit = max(5, 5 * ceil(maximum * 20))
    assert actual["axis"] == [f"−{limit}", "0", f"+{limit}"]
    assert set(actual["stats"]) == set(actual["errors"]) == set(PRIMARY)
    for m, r in cells.items():
        out = actual["stats"][m]
        assert out[:3] == [str(r["hits"]), fmt(r["accuracy"]), str(r["reversals"])]
        misses = [f"{r[k + '_fp']} / {r[k + '_fn']}" for k in ("positive", "neutral", "negative")]
        assert actual["errors"][m] == [*misses, fmt(r["balanced_accuracy"]), fmt(r["macro_f1"])]
        if m == ref:
            assert out[3] == ("Reference" if lang == "en" else "בסיס להשוואה")
            continue
        d = deltas[m]
        lo, hi = d["cik_gain_low"], d["cik_gain_high"]
        assert out[3] == fmt(d["gain"], True) and all(fmt(x, True) in out[4] for x in (lo, hi))
        start, size, point = actual["plots"][m]
        for x, y in zip((lo, hi, d["gain"]), (start, start + size, point)):
            assert abs(y - 50 - 5000 * x / limit) < 0.001


def run(command, evaluate):
    def key(id_, code, n):
        evaluate(f"document.getElementById('{id_}').focus()")
        for kind in ("keyDown", "keyUp"):
            command(
                "Input.dispatchKeyEvent",
                {
                    "type": kind,
                    "key": code,
                    "code": code,
                    "windowsVirtualKeyCode": n,
                    "text": "\r" if code == "Enter" and kind == "keyDown" else "",
                },
            )

    print(command("Browser.getVersion")["product"])
    command("Network.enable")
    command(
        "Network.emulateNetworkConditions",
        {"offline": True, "latency": 0, "downloadThroughput": 0, "uploadThroughput": 0},
    )
    data = expected()
    for width in (1440, 801, 768, 390, 320):
        command(
            "Emulation.setDeviceMetricsOverride",
            {"width": width, "height": 965, "mobile": width < 500, "deviceScaleFactor": 1},
        )
        command("Page.navigate", {"url": INDEX.as_uri()})
        start = time.monotonic()
        while not evaluate(
            'document.readyState==="complete" && document.querySelectorAll("#compare tbody tr").length===8'
        ):
            assert time.monotonic() - start < 15
            time.sleep(0.05)
        assert evaluate('document.fonts.ready.then(()=>document.fonts.status==="loaded")')
        assert evaluate(SNAPSHOT)["filters"] == ["final", "all", "v6"]
        for item in ("errorTitle", "methodTitle"):
            key(item, "Enter", 13)
        for lang in ("en", "he"):
            if lang == "he":
                key("language", "Enter", 13)
                assert evaluate("document.activeElement.id") == "language"
            for phase, sample, ref in product(("final", "early"), ("all", "clear"), ("v6", "third")):
                for id_, value in (("phase", phase), ("scope", sample), ("base", ref)):
                    key(id_, "Home", 36) if value in ("final", "all", "v6") else key(id_, "End", 35)
                evaluate("window.scrollTo(0,0)")
                verify(evaluate(SNAPSHOT), data, lang, width, phase, sample, ref)
                if (phase, sample, ref) == ("final", "all", "v6") and width in (1440, 390):
                    shot = command(
                        "Page.captureScreenshot",
                        {
                            "format": "png",
                            "captureBeyondViewport": True,
                            "clip": {
                                "x": 0,
                                "y": 0,
                                "width": width,
                                "height": evaluate("document.documentElement.scrollHeight"),
                                "scale": 1,
                            },
                        },
                    )
                    (WORK / f"report-{width}-{lang}.png").write_bytes(base64.b64decode(shot["data"]))
        print(width, "16 offline states verified", flush=True)


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=WORK) as tmp:
        with contextmanager(chromium.__wrapped__)(Path(tmp)) as session:
            run(*session)
        time.sleep(0.3)
