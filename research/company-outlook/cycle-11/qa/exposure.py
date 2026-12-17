"""Check older study files for possible unpadded exposures and accession overlap."""

from evidence import *

prev = P.parent
ids = {x["k"] for f in ["blind", "quarter"] for x in table(f + "/sources.csv")}
ans = collections.defaultdict(set)
adsh = {}
for d in ["blind", "quarter"]:
    for f in (P / d).glob("outcome-*.json.gz"):
        h = packed(f)
        for k, v in h.get("data", h).items():
            if v.get("acc"):
                adsh[v["acc"].replace("-", "")] = k
for f in prev.rglob("*"):
    if P in f.parents or not f.is_file() or "__pycache__" in f.parts:
        continue
    s = f.read_bytes()
    if f.suffix == ".gz":
        s = gzip.decompress(s)
    for i in re.finditer(rb"(?i)(?:edgar/data/|\bcik\W{0,12})(\d{1,10})(?!\d)", s):
        k = i[1].decode().zfill(10)
        if k in ids:
            ans[k].add(str(f.relative_to(prev)))
    for hit in re.findall(rb"(?<!\d)\d{10}-?\d{2}-?\d{6}(?!\d)", s):
        n = hit.decode().replace("-", "")
        if n in adsh:
            ans[adsh[n]].add(str(f.relative_to(prev)))
print(
    len(ids), len(adsh), len(ans), [(k, len(v), sorted(v)[:2]) for k, v in ans.items()]
)
