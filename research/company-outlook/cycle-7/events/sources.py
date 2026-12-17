"""Point-in-time public exhibits and comparative financial statements. No portfolio access."""

import importlib.util
from pathlib import Path
import sys
from time import sleep
from unittest.mock import patch

import httpx

ROOT = Path(__file__).resolve().parent
CACHE = ROOT.parents[3] / ".runtime/f011-cycle7-events"
PRIOR = ROOT.parents[1] / "cycle-5/events"
sys.path.insert(1, str(PRIOR))
spec = importlib.util.spec_from_file_location("old_sec", PRIOR / "sources.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
read, save, words, day, TAGS = old.read, old.save, old.words, old.day, old.TAGS
CIKS = {"TXN": 97476, "ON": 1097864, "MCHP": 827054}
END, CHECK, LAST = old.END, old.CHECK, "2025-12-31"


def raw(cache, name, url):
    if not (cache / name).exists() and (ROOT / "results.sha256").exists():
        raise FileNotFoundError(f"Missing archive {name}. Replay does not fetch.")
    for attempt in range(4):
        try:
            return old.read_archive(cache, name, url)
        except httpx.TransportError:
            if attempt == 3:
                raise
            sleep(2 ** attempt)


def collect(cache, out):
    with patch.multiple(old, CIKS=CIKS, raw=raw):
        old.collect(cache, out)


def exhibits(cache, out):
    with patch.multiple(old, CIKS=CIKS, raw=raw):
        old.exhibits(cache, out)


def originals_and_facts(cache, out):
    import originals
    import inline

    assert out.name == "inputs"
    with patch.object(originals, "ROOT", out.parent), patch.object(inline, "ROOT", out.parent):
        save(out / "originals.csv", originals.inventory(cache))
        save(out / "inline.csv", inline.audit(cache))


def archive(out, complete=False):
    if complete:
        if not (ROOT / "predictions.sha256").exists():
            raise ValueError("The calls are not sealed.")
    collect(CACHE, out)
    if not complete:
        for name in ("facts", "periodic"):
            path = out / (name + ".csv")
            save(path, [r for r in read(path) if r["filed"] <= LAST])
        exhibits(CACHE, out)
    originals_and_facts(CACHE, out)


if __name__ == "__main__":
    if sys.argv[1:] != ["--prepare"] or (ROOT / "predictions.sha256").exists():
        raise SystemExit("Use study.py --sources for an archive replay.")
    archive(ROOT / "inputs")
