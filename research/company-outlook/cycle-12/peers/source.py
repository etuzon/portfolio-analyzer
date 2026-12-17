"""Verify dated local filing copies and extract original quarter contexts offline."""
import csv
import gzip
import html
import json
from hashlib import sha256
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
RUNTIME = HERE.parents[3] / ".runtime"
PANELS = {
    '11': ('cycle-11/forward/members.csv','cycle-11/forward/forecasts.csv'),
    '10': ('cycle-10/recruit/filings.csv','cycle-10/forward.csv'),
    '10E': ('cycle-10/recruit/extension/filings.csv','cycle-10/forwardExt.csv')
}
# Groups fixed by market, independent of predictions.
CASES = {
    '11': {
        1580670:'LGI SDH CCS',1083522:'Jones Buda WVVI Equator',
        1288469:'MXL AAOI Shoals Astera',1046311:'Choice Xenia Park Travel',
        1092699:'SPS Vertex Bandwidth Appian',1445305:'Workiva Rapid7 Clear Fresh',
        1447669:'Twilio Roblox CoreWeave Palantir',1439725:'Biodesix Exagen Grail',
        2019410:'Caris Billion Guardant'},
    '10': {92380:'Southwest Frontier Delta'},
    '10E': {906163:'NVR MI Pulte',1158463:'JetBlue Global Alaska',1604821:'Natera RadNet Fortrea'}
}

def csvfile(path):
    with (BASE/path).open() as f:
        return list(csv.DictReader(f))

def roster():
    for p,groups in CASES.items():
        members = csvfile(PANELS[p][0])
        for target,aliases in groups.items():
            rows = [r for r in members if int(r['target'])==target]
            assert rows[0]['role']=='target'
            for r,code in zip(rows,aliases.split(),strict=True):
                yield code,dict(r,source_panel=p,group=aliases.split()[0])

def visible(text):
    return ' '.join(html.unescape(re.sub(r'<[^>]*>', ' ',text)).split())

def original(r):
    path= (RUNTIME/'f011-cycle11-forward/statements'/r['cik'] if r['source_panel']=='11'
        else RUNTIME/'f011-cycle10-recruit/html'/(r['cik']+'-q3'))
    body = gzip.decompress(path.with_suffix('.gz').read_bytes())
    date,url,digest=path.with_suffix('.txt').read_text().split()
    assert sha256(body).hexdigest()==digest and url==r['q3_url']
    assert r['q3_filed']<='2026-12-12' and r['q3'].replace('-','') in url
    return body.decode('utf-8',errors='replace'),dict(retrieved_utc=date,url=url,sha256=digest,accession=r['q3'],filed=r['q3_filed'])

def attributes(s):
    return {k.lower():v for k,v in re.findall(r"""([\w:-]+)=["']([^"']+)["']""",s)}

def extract(body):
    contexts={}
    usd_units={attributes(a)['id'] for a,u in re.findall(r'(?is)<xbrli:unit\b([^>]*)>(.*?)</xbrli:unit>',body) if visible(u)=='iso4217:USD'}
    for attrs,raw in re.findall(r'(?is)<xbrli:context\b([^>]*)>(.*?)</xbrli:context>',body):
        a=attributes(attrs)
        dates = re.findall(r'\d{4}-\d\d-\d\d',raw)
        if dates not in (['2026-09-30'],['2026-07-01','2026-09-30'],['2025-07-01','2025-09-30']):continue
        dims = re.findall(r'(?is)<xbrldi:explicitMember\b[^>]*>\s*([^<]+)</xbrldi:explicitMember>',raw)
        if 'xbrli:segment' in raw and not dims:continue
        contexts[a['id']]=(dates,[x.split(':')[-1] for x in dims])
    for attrs,raw in re.findall(r'(?is)<ix:nonfraction\b([^>]*)>(.*?)</ix:nonfraction>',body):
        a=attributes(attrs)
        c=a.get('contextref')
        if c not in contexts or a.get('unitref') not in usd_units or 'true' in a.values():continue
        dates,dims=contexts[c]
        val=visible(raw).replace(',','').replace(' ','')
        if not re.fullmatch(r'\d+(?:\.\d+)?',val):continue
        n=round(float(a.get('sign','')+val)*10**int(a.get('scale','0')),3)
        tag=a['name'].split(':')[-1]
        yield dict(tag=tag,context=c,dates=dates,dims=dims,usd=n)

if __name__=='__main__':
    snapshots={}
    for code,r in roster():
        raw,record=original(r)
        facts=list(extract(raw))
        print(code,len(facts))
        snapshots[code]=dict(**record,facts=facts)
    (HERE/'extract.json').write_text(json.dumps(snapshots,ensure_ascii=False,indent=1)+'\n')
