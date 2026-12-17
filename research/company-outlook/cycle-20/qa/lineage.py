"""Read-only source and chain checks. No study modules or application imports."""
from __future__ import annotations
from collections import defaultdict, Counter
import csv
from datetime import datetime, UTC
from decimal import Decimal
import gzip
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / '.work'
PREVIOUS = ROOT.parent
US16 = PREVIOUS / 'cycle-16'
US17 = PREVIOUS / 'cycle-17'
US18 = PREVIOUS / 'cycle-18'
US19 = PREVIOUS / 'cycle-19'
checks = Counter()

def rows(name):
    with (ROOT / name).open(newline='', encoding='utf-8-sig') as handle:
        return list(csv.DictReader(handle))

def book(data, *fields):
    out = {tuple(r[k] for k in fields): r for r in data}
    assert len(out) == len(data), fields
    return out

def check(record, field, expected, context=None):
    value = record[field]
    checks[field] += 1
    if expected is None:
        ok = value == ''
    elif isinstance(expected, str):
        ok = value == expected
    elif isinstance(expected, int):
        ok = value != '' and Decimal(value) == int(expected)
    else:
        ok = value != '' and math.isclose(float(value), float(expected), rel_tol=1e-10, abs_tol=1e-9)
    if not ok:
        raise AssertionError((context, field, value, expected))

def frozen():
    for name in ['protocol', 'first', 'freeze', 'observed']:
        for line in (ROOT / (name+'.sha256')).read_text().splitlines():
            digest, fn = line.split('  ')
            assert '/' not in fn
            assert sha256((ROOT/fn).read_bytes()).hexdigest() == digest, fn
    stamps = [datetime.fromisoformat((ROOT/(k+'.utc')).read_text().strip()) for k in ('protocol','first','freeze','observed')]
    assert all(x < y for x,y in zip(stamps,stamps[1:]))
    # Restrict earlier studies to references actually in the published US frame.
    for line in (ROOT/'history.sha256').read_text().splitlines():
        digest, fn = line.split('  ')
        if fn.endswith('.csv'):
            assert sha256((ROOT/fn).read_bytes()).hexdigest() == digest, fn
    for line in (ROOT/'acquisition.txt').read_text().splitlines():
        fn, digest, when, url = line.split()
        assert url.startswith('https://') and fn.endswith('.zip')
        assert datetime.fromisoformat(when) < stamps[0]
        assert sha256((WORK/fn).read_bytes()).hexdigest() == digest
    pred = rows('predictions.csv')
    assert pred == sum((rows('calls_'+k+'.csv') for k in ['us','first','second']), [])
    assert all(k not in pred[0] for k in ['severe','actual','delta','outcome','published','op_failure','fcf_failure'])
    assert not any(k.startswith('out_') for k in pred[0])
    assert {r['year'] for r in rows('calls_first.csv')} == {'2017','2018'}
    assert {r['year'] for r in rows('calls_second.csv')} == {'2019','2020'}
    ledger = rows('ledger.csv')
    assert len(book(ledger,'sample','id','year')) == 1966
    for r, t in zip(pred,ledger,strict=True):
        assert r.items() <= t.items()
    assert [r for r in ledger if r['base'] != r['safe']] == rows('withdrawals.csv')
    print('Digests, local ordering, call append and withdrawal subset verified', [k.isoformat() for k in stamps])

def table(form, year, part=''):
    stem = f'{form}_cia_aberta'
    with zipfile.ZipFile(WORK/('stock.zip' if form=='itr' else f'{stem}_{year}.zip')) as packet:
        path, = [s for s in packet.namelist() if s.split('/')[-1] == f'{stem}_{part}{year}.csv']
        with io.TextIOWrapper(packet.open(path), encoding='iso-8859-1', newline='') as f:
            yield from csv.reader(f, delimiter=';')

def screened():
    sectors = {r['source']:r for r in rows('sectors.csv')}
    assert len(sectors) == 26
    full = book(rows('screen.csv'), 'id','year')
    have = set()
    years = (2012,2013,2014,2015,2017,2018,2019,2020)
    for year in years:
        cutoff = str(year)+'-12-12'
        ref = {r[6]:r for r in table('fca',year) if r[5]=='FCA' and max(r[7],r[1]) <= cutoff}
        known = defaultdict(list)
        for f in table('fca',year,'geral_'):
            h = ref.get(f[3])
            if h is not None:
                assert f[:3] == h[:3]
                known[f[0]].append((h,f))
        for line in table('itr', year):
            if line[1] != f'{year}-09-30' or line[2] != '1': continue
            assert line[5]=='ITR'
            c = line[0]
            h, f = max(known[c],key=lambda item:item[0][7],default=(None,None))
            industry = sectors.get(f[16],{}) if f else {}
            reason = ''
            if not line[1] < line[7] <= cutoff: reason='date'
            elif not f: reason='classification'
            elif f[22:24] != ['31','12']: reason='calendar'
            elif not industry: reason='industry'
            k = (c,str(year))
            assert k not in have
            have.add(k)
            expected = dict(code=line[4],name=line[3],q3_id=line[6],q3_date=line[7],exclude=reason,
                            sector=industry.get('key'),block=industry.get('block'),
                            fold=int.from_bytes(sha256(c.encode()).digest())%3,
                            fca_date=h and h[7], fca_id=h and h[6], fca_version=h and h[2])
            for field,value in expected.items(): check(full[k],field,value,k)
    assert have == set(full)
    eligible = [r for r in full.values() if not r['exclude']]
    assert eligible == rows('roster.csv')
    print('FCA and September ITR screen',len(full), 'kept', len(eligible), Counter(r['exclude'] for r in full.values()))
    return eligible

def br():
    population = screened()
    work = defaultdict(dict)
    for tag, years, role in [('train',range(2012,2016),'input'),('train',range(2012,2016),'target'),
                             ('first',[2017,2018],'input'),('second',[2019,2020],'input'),
                             ('',range(2017,2021),'target')]:
        fn = 'br_'+(tag+'_' if tag else '')+role+'.csv'
        expected = set()
        for r in population:
            y = int(r['year'])
            if y not in years: continue
            if role == 'input':
                cells = [(y,k) for k in ('q1','q2','q3','nine')]+[(y-1,'fy'),(y-1,'nine'),(y-2,'fy')]
            elif tag: cells = [(y+1,'fy')]
            else:
                cells = [(y+1,k) for k in ('q1','q2','q3','fy')] + [(y,'fy')]
                if y <= 2019: cells.append((y+2,'fy'))
            expected.update((r['id'],str(z),p) for z,p in cells if z>=2011)
        data = book(rows(fn),'id','year','period')
        assert expected == data.keys(), fn
        for (c,year,period), row in data.items():
            chunk = work['dfp' if period=='fy' else 'itr',int(year)]
            assert chunk.setdefault((c,period),row) == row
        print(fn, len(data))
    codes = {'3.01':('sales','Receita de Venda de Bens e/ou Serviços'),
             '3.03':('gross','Resultado Bruto'),
             '3.05':('op','Resultado Antes do Resultado Financeiro e dos Tributos'),
             '3.11':('net','Lucro/Prejuízo Consolidado do Período')}
    windows = {'q1':('01-01','03-31'),'q2':('04-01','06-30'),'q3':('07-01','09-30'),
               'fy':('01-01','12-31'),'nine':('01-01','09-30')}
    amb = []
    for (form,year), chunk in sorted(work.items()):
        docs = defaultdict(list)
        for d in table(form,year):
            if d[2]=='1':
                assert d[5]==form.upper()
                docs[d[0],d[1]].append(d)
        amb.extend(d for data in docs.values() if len(data)>1 for d in data)
        items = defaultdict(set)
        versions = defaultdict(set)
        for v in table(form,year,'DRE_con_'):
            if v[11] not in codes: continue
            versions[v[0],v[1]].add(v[2])
            if v[2]!='1' or v[6:8]!=['REAL','MIL'] or v[14]!='S': continue
            metric, desc = codes[v[11]]
            if v[12] != desc: continue
            assert v[5].startswith('DF Consolidado')
            items[v[0],v[4],v[1],v[8],v[9],v[10],metric].add(Decimal(v[13]))
        for (c,p),row in chunk.items():
            start,end = windows[p]
            dt = f'{year}-{end}'
            ref = docs[c,dt]
            v = versions[c,dt]
            deadline = f'{year+1}-06-30' if form=='dfp' else f'{year}-12-12'
            where = c,year,p
            check(row,'version',' '.join(sorted(v)),where)
            reason = ''
            if len(ref)!=1: reason='no_v1'
            else:
                d = ref[0]
                assert d[4]==row['code']
                for field,value in [('doc',d[6]),('filed',d[7]),('url',d[8].replace('http://','https://'))]:
                    check(row,field,value,where)
                if not dt < d[7] <= deadline: reason='time'
                elif not v: reason='no_consolidated'
                elif '1' not in v: reason='revised'
            for year_num,which,prefix in [(year,'ÚLTIMO',''),(year-1,'PENÚLTIMO','prev_')]:
                for metric,desc in codes.values():
                    amounts = items[c,row['code'],dt,which,f'{year_num}-{start}',f'{year_num}-{end}',metric]
                    valid = len(amounts)==1 and not reason
                    raw = row[prefix+metric]
                    assert ((Decimal(raw)==next(iter(amounts))) if valid and raw else not valid and not raw), (where,metric,amounts,raw)
            if not reason and (not all(row[k] for k in ('op','prev_op')) or min(Decimal(row[k] or 0) for k in ('sales','prev_sales'))<=0):
                reason = 'basis'
            assert row['problem']==reason, (where,row['problem'],reason)
    assert sorted(amb)==sorted(list(d.values()) for d in rows('ambiguous.csv'))
    print('Brazilian source periods',sum(map(len,work.values())),'duplicate metadata records',len(amb))

def sec():
    # Only public SEC files listed for US issuers in the disclosed historical frame.
    attempts = {(r['cik'],int(r['year'])) for r in rows(US19/'predictions.csv') if r['horizon']=='future'}
    jul = defaultdict(dict)
    for offset,section in enumerate(('input','target')):
        data = rows('us_june_'+section+'.csv')
        assert len(data)==len(attempts)==781
        assert {(r['cik'],int(r['year'])-offset) for r in data}==attempts
        for r in data:
            assert jul[r['cik']].setdefault(int(r['year']),r)==r
    refs = defaultdict(list)
    for r in rows(US16/'sources.csv'):
        if r['cik'] in jul: refs[r['cik']].append(r)
    concepts = {tag:'sales' for tag in ('RevenueFromContractWithCustomerExcludingAssessedTax','SalesRevenueNet','Revenues',
                                        'RevenueFromContractWithCustomerIncludingAssessedTax')}
    concepts.update(NetIncomeLoss='net',GrossProfit='gross',OperatingIncomeLoss='op')
    n = 0
    for c, years in jul.items():
        fil = defaultdict(list)
        source = None
        for d in refs[c]:
            assert d['url'].startswith('https://data.sec.gov/') and c in d['path']
            assert d['path'].startswith('f011-cycle') and d['path'].endswith('.gz') and '..' not in d['path']
            raw = gzip.decompress((ROOT.parents[2]/'.runtime'/d['path']).read_bytes())
            assert sha256(raw).hexdigest()==d['sha256']
            data = json.loads(raw,parse_float=Decimal)
            if 'cik' in data: assert int(data['cik'])==int(c)
            if d['kind']=='facts':
                assert source is None
                source = data['facts']['us-gaap']
                continue
            if 'filings' in data:
                for part in data['filings']['files']:
                    if not any(x['path'].endswith(part['name']+'.gz') for x in refs[c]):
                        assert not any(part['filingFrom']<=r['cut'] and part['filingTo']>r['end'] for r in years.values())
                data = data['filings']['recent']
            for i,form in enumerate(data['form']):
                if form!='10-Q': continue
                end = data['reportDate'][i]
                if not end.endswith('-06-30') or int(end[:4]) not in years: continue
                fil[end].append(tuple(data[k][i] for k in ['filingDate','acceptanceDateTime','accessionNumber','primaryDocument']))
        valid = {}
        for year,r in years.items():
            dt = f'{year}-06-30'
            assert r['cut']==f'{year}-12-12' and r['end']==dt
            candidates = [line for line in fil[dt] if dt<line[0]<=r['cut']]
            if not candidates:
                assert r['problem']=='no_original' and not any(r[k] for k in ['acc','filed','sales','prev_sales','op','prev_op'])
                continue
            filed,accepted,acc,doc = min(candidates)
            assert dt < datetime.fromisoformat(accepted).astimezone(UTC).date().isoformat() <= r['cut']
            assert r['url']==f"https://www.sec.gov/Archives/edgar/data/{int(c)}/{acc.replace('-','')}/{doc}"
            assert (filed,accepted,acc)==tuple(r[k] for k in ('filed','accepted','acc'))
            valid[acc] = year,r
        nums = defaultdict(set)
        for concept,measure in concepts.items():
            for item in source.get(concept,{}).get('units',{}).get('USD',[]):
                acc = item['accn']
                if acc not in valid or item['form']!='10-Q' or item.get('fp')!='Q2': continue
                year,r = valid[acc]
                if item['filed']!=r['filed']: continue
                for y,prefix in [(year,''),(year-1,'prev_')]:
                    if item.get('start')==f'{y}-04-01' and item['end']==f'{y}-06-30':
                        nums[acc,prefix+measure].add(Decimal(item['val']))
                        if measure=='sales' and 'Including' not in concept:
                            nums[acc,prefix+'tags'].add(concept)
        for acc,(year,r) in valid.items():
            n += 1
            for k in ('sales','net','op','gross','tags'):
                for prefix in ('','prev_'):
                    f = prefix + k
                    vals = nums[acc,f]
                    if k=='tags': assert set(r[f].split())==vals
                    elif len(vals)==1: assert Decimal(r[f])==next(iter(vals)),(acc,k,r[f],vals)
                    else: assert r[f]==('conflict' if vals else '')
    print('Public SEC archive files',sum(map(len,refs.values())),'June originals', n, 'of',sum(map(len,jul.values())))

if __name__=='__main__':
    import sys
    cases = {'frozen':frozen,'br':br,'sec':sec}
    for key in sys.argv[1:] or cases:
        cases[key]()
