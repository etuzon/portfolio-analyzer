"""Local Cycle 16 utilities. Never import the application or any prior runner."""
from pathlib import Path
import csv, json, hashlib, io, os

HERE=Path(__file__).resolve().parent
ARCH=HERE.parents[2]/".runtime"
OUT=Path(os.environ.get("REPLAY16",HERE)).resolve()
assert __debug__
def read(name):
    with (HERE/name).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
def put(name,s):
    p=OUT/name
    b=s.encode()
    if p.exists():
        if p.read_bytes()!=b: raise ValueError(f"Output changed: {name}")
    else:
        p.write_bytes(b)
def save(name,rows):
    rows=list(rows)
    f=io.StringIO(newline="")
    w=csv.DictWriter(f,list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    put(name,f.getvalue())
def digest(data): return hashlib.sha256(data).hexdigest()
def check(p):
    for s in (HERE/p).read_text().splitlines():
        h,n=s.split("  ")
        if h!=digest((HERE/n).read_bytes()):raise ValueError(n)
def roster():
    dates={(r["year"],r["cik"]):r for r in read("../cycle-14/roster.csv")}
    out=[]
    for r in read("../cycle-7/predictions.csv"):
        y=int(r['year'])
        if y in (2018,2019): continue
        prior=dates[r["year"],r["cik"]]
        assert all(prior[k]==r[k] for k in ("peers","third","v6","persistence","nine","sic"))
        out.append(r)
    assert len(out)==1479
    return out
def members(r):return [r["cik"],*r["peers"].split()]
