"""Recompute the exposed Cycle 27 paired diagnostic. Run python3 -B check.py here."""
import csv
import hashlib
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for line in (ROOT/"protocol.sha256").read_text().splitlines():
    expected, name = line.split()
    if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != expected:
        raise ValueError(f"Changed input {name}")

def read(name):
    with (ROOT/name).open(newline="") as handle:
        return list(csv.DictReader(handle))

def key(row):
    return row['id'], row['year']

def grade(row):
    if not all(row[x] for x in ('prev_sales', 'sales', 'op', 'prev_op')):
        return None, None
    r0,r1,o0,o1 = [int(row[k]) for k in ('prev_sales', 'sales', 'prev_op', 'op')]
    if min(r0,r1) <= 0:
        raise ValueError("Ineligible revenue")
    fall = 200*(o1*r0-o0*r1) < -r0*r1
    return int(fall), int(fall and o0>0>o1)

def counts(rows, field):
    return tuple(sum(int(r[field])==w and r["event"]==e for r in rows)
                 for w,e in ((1,1),(1,0),(0,1),(0,0)))

def summary(rows, label):
    print(label, "n =",len(rows))
    for field in ("base","pressure","candidate"):
        tp,fp,fn,tn = counts(rows,field)
        print(field, "TP/FP/FN/TN", tp,fp,fn,tn, "correct",tp+tn, "reviews", tp+fp)
    for field in ("base","pressure"):
        changed = [r for r in rows if r[field]!=r["candidate"]]
        print("Switches vs",field,len(changed),", ".join(f'{r["id"]}/{r["year"]}' for r in changed))

rows = read("controls.csv")
if len(rows)!=12 or len(set(map(key,rows)))!=12:
    raise ValueError("Incorrect membership")
for r in rows:
    r["event"],r["serious"]=grade(r)
    r["lead"]=(date.fromisoformat(r["published"])-date(int(r["year"]),12,12)).days
eligible = [r for r in rows if r['base'] and r['pressure'] and r['event'] is not None]
print("attempts",len(rows),"eligible",len(eligible),"serious",sum(r["serious"] for r in eligible))
if counts(eligible,'base')!=(2,3,3,2) or counts(eligible,'pressure')!=(4,4,1,1):
    raise ValueError('Benchmark mismatch')
if not (ROOT/'signals.csv').exists():
    raise SystemExit("Supply the reviewed signal transcription in signals.csv")
signals=read('signals.csv')
if len(signals)!=len(rows) or set(map(key,signals))!=set(map(key,rows)):
    raise ValueError('Missing or duplicate signal')
lookup={key(r):r for r in signals}
for r in rows:
    g=lookup[key(r)]["G"]
    if g not in ("0","1","?"):
        raise ValueError('Unsupported signal')
    r["G"]=g
    r["candidate"]=(g if g!="?" else r["pressure"]) if r["base"] and r["pressure"] else ""
    if r["candidate"]!=lookup[key(r)]["W"]:
        raise ValueError(f"Decision mismatch {key(r)}")
summary(eligible,"Counterfactual with fallback")
summary([r for r in eligible if r["G"]!="?"],"Supported only")
for k in ("year","id","product"):
    for v in sorted({r[k] for r in eligible}):
        summary([r for r in eligible if r[k]!=v],f"Omit {k} {v}")
