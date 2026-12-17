"""Rebuild the Cycle 16 results in scratch space and compare exact bytes. No network."""
import argparse
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
from common import HERE,check

def run(archives,originals):
    with tempfile.TemporaryDirectory(prefix="outlook-c16-") as root:
        out=Path(root)/"cycle-16"
        out.mkdir()
        env={**os.environ,"REPLAY16":str(out),"PYTHONDONTWRITEBYTECODE":"1","OPENBLAS_NUM_THREADS":"1"}
        def execute(*args):
            subprocess.run([sys.executable,"-B",*args],check=True,env=env,cwd=out)
        def compare(names):
            for n in names:
                if (out/n).read_bytes()!=(HERE/n).read_bytes():
                    raise ValueError(f"Byte difference: {n}")
        def copy(n):
            (out/n).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(HERE/n,out/n)
        for name in ("protocol","calls","single","diagnostics"):
            check(name+".sha256")
        check("upstream.sha256")
        if (HERE/"checksums.sha256").exists():check("checksums.sha256")
        stage1=["sources.csv","early.csv","events.csv","inputs.csv"]
        if archives:
            for name in ("inputs","early"):execute(HERE/"archive.py",name)
        else:
            for name in stage1:copy(name)
        compare(stage1)
        execute(HERE/"model.py")
        compare(["modes.csv","signals.csv","calls.csv","projections.csv"])
        if archives:execute(HERE/"archive.py","later")
        else:copy("later.csv")
        compare(["later.csv"])
        for name in ("evaluate","study","diagnostic","challenge","explain"):
            execute(HERE/(name+".py"),*([str(originals)] if name=="diagnostic" and originals else []))
        tables=[p.name for p in HERE.glob("*.csv") if p.name not in ("originals.csv","epd.csv")]
        compare(tables+["results.json"])
        print("Primary CSV tables matched",len(tables),flush=True)
        copy("epd.csv")
        copy("../cycle-14/finance/commercial.csv")
        for n in ("annual.csv","local.csv","sources.csv"):copy("finance/"+n)
        for s in ("test_guidance","bridges","challenge","downside_review"):
            copy("finance/"+s+".py")
            execute(out/"finance"/(s+".py"))
        compare(["finance/"+s+".csv" for s in
            ("cases","backlog","comparisons","bridges","replay","counterexamples","inventory","ancillary")])
        for p in (HERE/"report").iterdir():
            if p.is_file() and p.name!="index.html":copy("report/"+p.name)
        execute(out/"report/build.py")
        compare(["report/index.html"])
        print("All eight finance outputs, full JSON and offline report matched.")
if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--archives",action="store_true",help="Also re-extract archived SEC facts and submissions")
    ap.add_argument("--originals",type=Path,help="Optional directory with named SEC HTML receipts")
    args=ap.parse_args()
    run(args.archives,args.originals.resolve() if args.originals else None)
