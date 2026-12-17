"""Catalogue only published research and reviews. Do not enumerate protected candidate files."""
from extract import *
import re
files=[]
for n in range(1,18):
    folder=Path('..') if n==1 else Path('../cycle-'+str(n))
    names=['README.md']
    if n>=2:
        names+=['qa-review.md','finance-review.md','filing-audit.md','interest.md','protocol.md','methods.md','failures.md','data.md','history.md','scope.md','israel.md','investing.md','quality.md','diagnostics.md','forensics.md','business.md','request.md','transfer.md','guidance_design.md','reproduction.md']
        names+=['finance/'+nm+'.md' for nm in ('README','review','diagnostic','filing-audit','filings','economic','capital','guidance','dependence','identity','definitions','foreign','statements','dispositions','commercial','extension','inventories','recheck','extremes','supplement','peers')]
        names+=['qa/'+nm+'.md' for nm in ('README','oracle','direct','severity','scope','routing','reuse')]
        names+=['events/README.md','events/scope.md','events/supplement.md','peers/README.md','peers/challenge.md','interim/README.md','diagnostics/README.md']
    for path in names:
        p=folder/path
        if not p.is_file():continue
        body=p.read_text()
        files.append(dict(cycle=n,document=str(p),title=body.splitlines()[0].strip('# '),lines=len(body.splitlines()),links=len(set(re.findall(r'https?://[^)\s]+',body))),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
save('readings.csv',files)
print(len(files),sum(t['lines'] for t in files))
