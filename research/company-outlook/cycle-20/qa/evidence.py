"""Check direct CVM XML and audit market calculations against archived feeds."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal as D
from hashlib import sha256
from statistics import mean, median
import io
import json
import re
import struct
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile, is_zipfile
import zlib
from lineage import WORK, book, check, rows

def xml_checks(extended=False):
    submitted = rows('cvm_missed_fields.csv' if extended else 'cvm_fields.csv')
    docs = rows('cvm_misses.csv' if extended else 'cvm_focus.csv')
    if extended:
        targets = {r[k].split('=')[-1]:r for r in rows('severe_review.csv') if r['sample']=='BR'
                   and r['base']=='0' for k in ('q3','result')}
        assert len(targets)==8 and set(targets)=={r['doc'] for r in docs}
        print('Unresolved supplemental originals',[r['doc'] for r in docs if r['result']!='complete_inner'])
        docs=[r for r in docs if r['result']=='complete_inner']
    refs = {r['doc']:r for name in ('br_first_input','br_second_input','br_target') for r in rows(name+'.csv') if r['doc']}
    controls = {r['url']:r for r in rows('cvm_sensitivity.csv')}
    withdrawals = {r['outcome']:r for r in rows('withdrawals.csv') if r['sample']=='BR'}
    unresolved = {k for k,r in withdrawals.items() if not r['actual']}
    assert len(unresolved)==3 and unresolved.issubset(controls)
    assert len(controls)==4
    expected = Counter()
    fields = ['document','inner','sha256','reference','cvm','cnpj','code','start','end','amount']
    fields.append('period_id')
    for record in docs:
        doc = record['doc']
        source = refs[doc]
        assert source['url']==record['url']
        file = WORK/'cvm'/(doc+'.packet')
        if is_zipfile(file):
            with ZipFile(file) as outer:
                assert outer.testzip() is None
                content = outer.read(record['filename'])
        else:
            assert extended or doc in {'89586','93831','102294'}
            b = file.read_bytes()
            assert b[:4]==b'PK\003\004'
            crc,packed,size,ln,lx = struct.unpack_from('<IIIHH',b,14)
            assert record['filename']==b[30:30+ln].decode()
            start = 30+ln+lx
            decoder = zlib.decompressobj(-15)
            content = decoder.decompress(b[start:start+packed])
            assert decoder.eof and len(content)==size and zlib.crc32(content)==crc
        digest = sha256(content).hexdigest()
        assert digest==record['inner_sha256']
        inner = ZipFile(io.BytesIO(content))
        assert inner.testzip() is None
        h = ET.fromstring(inner.read('Documento.xml'))
        assert h.findtext('.//NumeroVersaoLiteral')=='1' and h.findtext('.//CodigoEscalaMoeda')=='2'
        assert h.findtext('.//CodigoMoeda')=='1'
        cnpj = h.findtext('.//NumeroCnpjCompanhiaAberta')
        ref = h.findtext('.//DataReferenciaDocumento')[:10]
        assert cnpj==re.sub(r'\D','',source['id']) and source['code']==h.findtext('.//CodigoCvm')
        periods = {r.findtext('NumeroIdentificacaoPeriodo'):(r.findtext('DataInicioPeriodo')[:10],r.findtext('DataFimPeriodo')[:10])
                   for r in ET.fromstring(inner.read('PeriodoDemonstracaoFinanceira.xml'))}
        values = {}
        with inner.open('InformacaoFinanceiraDemonstracaoFinanceira.xml') as stream:
            for _,r in ET.iterparse(stream):
                if r.tag!='InformacaoFinanceiraDemonstracaoFinanceira':continue
                account = r.findtext('PlanoConta/NumeroConta')
                if r.findtext('PlanoConta/VersaoPlanoConta/CodigoTipoInformacaoFinanceira')=='2' and account in {'3.01','3.03','3.05','3.11','3.04.06'}:
                    for q in r.find('ColunasInformacaoFinanceiraDemonstracaoFinanceira'):
                        pid=q.findtext('PeriodoDemonstracaoFinanceira/NumeroIdentificacaoPeriodo')
                        a,b = periods[pid]
                        amount = q.findtext('ValorConta')
                        out = (doc,record['filename'],digest,ref,source['code'],cnpj,account,a,b,amount)
                        expected[out+(pid,)]+=1
                        if doc=='93831' and pid in ('2','5'):
                            assert D(amount)==0
                            continue
                        assert (a,b,account) not in values
                        values[a,b,account] = D(amount)
                r.clear()
        year = int(ref[:4])
        print(doc,record['filename'],len(values), 'complete outer' if is_zipfile(file) else 'complete first member')
        if extended:
            q3=ref.endswith('09-30')
            source_table=('br_first_input' if year<=2018 else 'br_second_input') if q3 else 'br_target'
            t=next(r for r in rows(source_table+'.csv') if r['doc']==doc and r['period']==('q3' if q3 else 'fy'))
            assert t['id']==targets[doc]['id']
            assert targets[doc]['q3' if q3 else 'result']==record['url']
            for y,prefix in [(year,''),(year-1,'prev_')]:
                for code,col in [('3.01','sales'),('3.05','op'),('3.11','net')]:
                    start = '07-01' if q3 else '01-01'
                    assert values[f'{y}-{start}',str(y)+ref[4:],code]==D(t[prefix+col])
            if not q3:
                assert D(t['op'])<0<D(t['prev_op'])
                assert D(t['op'])/D(t['sales'])-D(t['prev_op'])/D(t['prev_sales'])<D('-.005')
            continue
        if record['filename'].endswith('.itr'):
            assert doc in ('89586','93831')
            for yy,prefix in [(year,''),(year-1,'prev_')]:
                start = '01-01' if doc=='93831' else '07-01'
                t = next(r for r in rows('br_target.csv' if doc=='93831' else 'br_second_input.csv')
                         if r['doc']==doc and r['period']==('q1' if doc=='93831' else 'q3'))
                for code,col in [('3.01','sales'),('3.05','op'),('3.11','net')]:
                    assert values[f'{yy}-{start}',str(yy)+ref[4:],code]==D(t[prefix+col])
        else:
            rec = controls[source['url']]
            assert source['id']==rec['id']
            for yy,prefix in [(year,''),(year-1,'prev_')]:
                for code,col in [('3.01','sales'),('3.05','op')]:
                    assert D(rec[prefix+col])==values[f'{yy}-01-01',f'{yy}-12-31',code]
            s,b,x,a = [D(rec[k]) for k in ('sales','prev_sales','op','prev_op')]
            change = 100*(x/s-a/b)
            check(rec,'delta',change)
            check(rec,'actual',change<D('-.5'))
            check(rec,'severe',change<D('-.5') and a>0>x)
            assert rec['original_grade']==withdrawals[source['url']]['actual']
    assert expected==Counter(tuple(r[v] for v in fields) for r in submitted)
    if extended:
        print(len(submitted),'supplemental XML fields')
        return
    direct = Counter((r['actual'] or controls[u]['actual'],r['severe'] or controls[u]['severe']) for u,r in withdrawals.items())
    assert direct==Counter({('0','0'):13,('1','0'):5,('1','1'):1})
    print(len(submitted),'direct XML fields. Separate sensitivity',direct)

def direct():
    sys.path.insert(0,str(WORK/'lib'))
    import pyarrow.parquet as pq
    import pyarrow as pa
    import pyarrow.compute as pc
    bank = defaultdict(dict)
    quotes = rows('quotes.csv')
    tickers = {d['ticker'] for d in quotes}
    for r in rows('price_sources.csv'):
        p = WORK/'prices'/r['file']
        assert sha256(p.read_bytes()).hexdigest()==r['sha256']
        if p.suffix=='.json':
            assert p.stem in tickers
            for v in json.loads(p.read_bytes()).get('data',[]):
                bank[p.stem,'sa'][v['t']]=[v.get(k) for k in 'ocav']
        else:
            for b in pq.ParquetFile(p).iter_batches(batch_size=150000,columns=['symbol','date','open','close','adj_close','volume']):
                selected = b.filter(pc.is_in(b.column('symbol'),value_set=pa.array(sorted(tickers))))
                for name,dt,o,c,a,v in zip(*[s.to_pylist() for s in selected.columns]):
                    if '2020-12-14'<=dt<='2025-12-31':
                        assert bank[name,'hf'].setdefault(dt,[o,c,a,v])==[o,c,a,v]
    events = []
    for r in quotes:
        qs = bank[r['ticker'],r['source']]
        for pos in ('entry','exit'):
            values = qs.get(r[pos],[None]*4)
            for k,v in zip('ocav',values):check(r,pos+'_'+k,v,(r['ticker'],r['year']))
        selected = sorted(d for d in qs if r['entry']<=d<=r['exit'])
        check(r,'n',len(selected))
        check(r,'first',min(selected,default=''))
        check(r,'last',max(selected,default=''))
        for t0,t1 in zip(selected,selected[1:]):
            old = qs[t0][2]/qs[t0][1]
            new = qs[t1][2]/qs[t1][1]
            if abs(new/old-1)>2e-4:
                events.append((r['id'],r['year'],r['ticker'],r['source'],t1,t0))
    assert sorted(events)==sorted(tuple(r[k] for k in ('id','year','symbol','source','date','prev_date')) for r in rows('adjustments.csv'))
    print(len(quotes),'feed observations',len(events),'variation checks')
    return bank

def citrix(a,b):
    import pyarrow.parquet as pq
    f = WORK/'sp.parquet'
    archive = sha256(f.read_bytes()).hexdigest()
    selected = book(rows('ctxs.csv'),'date')
    observed = {}
    for batch in pq.ParquetFile(f).iter_batches(batch_size=100000):
        for i,ticker in enumerate(batch.column('ticker').to_pylist()):
            if ticker!='CTXS': continue
            item = batch.slice(i,1).to_pylist()[0]
            dt = item['date'].date().isoformat()
            if a<=dt<=b:
                assert dt not in observed
                observed[dt]=item
    assert len(observed)==265 and len(selected)==6
    shares = 1
    for dt in sorted(observed):
        q = observed[dt]
        assert q['volume']>0 and q['source']=='tiingo' and q['stock_splits']==1
        assert bool(q['dividends'])==(dt in ('2021-03-11','2021-06-10','2021-09-09','2021-12-06'))
        if q['dividends']:
            assert q['dividends']==.37
            shares += shares*.37/q['close']
        if dt in (a,b) or q['dividends']:
            r=selected[dt,]
            assert r['sha256']==archive
            for k in set(q.keys())-{'date','high','low'}:check(r,k,q[k])
        assert abs(q['adj_close']/q['close']-shares*observed[a]['adj_close']/observed[a]['close'])<1e-11
    print('CTXS checked',len(observed),'daily observations, terminal shares',shares)
    return observed[a]['open']/shares,observed[b]['close']

def livent(a,b):
    import csv
    file = WORK/'lthm'/'eren2222'
    assert sha256(file.read_bytes()).hexdigest()=='f72707a1925e637e347c0d1e5de8d3d6191b15efa61d7e71c7a070c9abdf8f9f'
    with ZipFile(file) as archive,archive.open('NYSE 1962-2024.csv') as feed:
        head=next(feed).decode().strip().split(',')
        altm=book([item for item in csv.DictReader((line.decode() for line in feed if b',ALTM,NYSE,' in line),fieldnames=head)
                   if a<=item['Date']<=b],'Date')
    chart={}
    html=(WORK/'nyse-lthm.html').read_text()
    for segment in html.split('<tr id="')[1:]:
        dt=segment.split('"',1)[0]
        if a<=dt<=b:
            chart[dt]=list(map(D,re.findall('<td>([0-9.]+)</td>',segment.split('</tr>')[0])[:4]))
    assert len(chart)==118 and all(len(x)==4 for x in chart.values())
    raw=book(rows('lthm.csv'),'Date')
    assert set(raw)=={(q,) for q in [*chart,a]}
    assert set(raw)<=set(altm)
    divergences=Counter()
    for (q,),r in altm.items():
        assert r['Close']==r['Adj Close'] and int(r['Volume'])>0
        if (q,) not in raw: continue
        s=raw[q,]
        assert all(s[k]==v for k,v in r.items())
        check(s,'ratio',D('2.406'))
        good=0
        for i,field in enumerate(['Open','High','Low','Close']):
            usd=round(D(r[field])*D('2.406'),2)
            check(s,'usd_'+field.lower(),usd)
            other=chart[q][i] if q in chart else None
            check(s,'chart_'+field.lower(),other)
            if other is not None:
                assert abs(other-usd)<=D('.01')
                if other!=usd:divergences[field]+=1
                else:good+=1
        check(s,'agree',good if q in chart else None)
    assert divergences==Counter({'Open':1,'High':2,'Low':7})
    print('LTHM total sessions',len(altm),'overlap',len(chart),'one-cent differences',divergences)
    return float(raw[a,]['usd_open']),float(raw[b,]['usd_close'])

def market():
    data = direct()
    trades = rows('returns.csv')
    calls = book([r for r in rows('withdrawals.csv') if r['sample']=='US'],'id','year')
    assert set(book(trades,'id','year'))==set(calls)
    groups = Counter()
    for row in trades:
        symbol = row['ticker']
        season = int(row['year'])
        r = calls[row['id'],row['year']]
        assert row['name']==r['name'] and row['actual']==r['actual'] and row['severe']==r['severe']
        assert row['filing']==r['q3_url']
        enter = date(season,12,13)
        while enter.weekday()>=5:enter+=timedelta(days=1)
        leave = date(season+1,12,31)
        while leave.weekday()>=5:leave-=timedelta(days=1)
        a,b = enter.isoformat(),leave.isoformat()
        assert (a,b)==(row['entry'],row['exit'])
        assert row['entry_ticker']=={'ARQ':'ADES','AORT':'CRY'}.get(symbol,symbol)
        assert row['exit_ticker']==('ADES' if symbol=='ARQ' else symbol)
        assert row['share']==('A' if symbol in {'IRWD','ARTNA','CHTR','SAH','FOUR','MAR'} else 'common')
        options=[]
        for src in ('sa','hf'):
            bank = data[symbol,src]
            if a in bank and b in bank:
                o,c,adj,vol = bank[a]
                assert min(o,c,adj,vol,bank[b][2],bank[b][3])>0
                wealth = bank[b][2]/adj*c/o
                options.append((o*adj/c,bank[b][2],wealth))
        groups[len(options)] += 1
        if options:
            start,end,wealth = options[0]
            for v in options[1:]:assert abs(wealth-v[2])<.001
        elif symbol=='CTXS':
            start,end=citrix(a,b)
        elif symbol=='LTHM':
            start,end=livent(a,b)
        elif symbol=='AVID':
            bank = data[symbol,'sa']
            assert max(t for t,q in bank.items() if q[3]>0)=='2023-11-06'
            assert bank[a][3]>0 and bank['2023-11-07'][3]==0
            start,end = bank[a][0],27.05
        elif symbol=='TA':
            text = (WORK/'nasdaq-ta.html').read_text()
            def read(dt):
                tr = text.split(f'<tr id="{dt}">')[1].split('</tr>')[0]
                vals = re.findall(r'<td[^>]*>([^<]*)</td>',tr)
                assert int(vals[6].replace(',',''))>0
                return vals
            start,end=float(read(a)[1]),float(read(b)[4])
            assert (start,end)==(50.38,44.78)
        else:
            raise AssertionError(('unresolved ticker',symbol))
        check(row,'adjusted_open',start)
        check(row,'adjusted_close',end)
        check(row,'gross',100*(end-start)/start)
        check(row,'net',100*((end-start)-.001*(end+start))/(1.001*start))
    for r in rows('returns_summary.csv'):
        axis = r['axis']
        sub = [q for q in trades if axis=='all' or ((q[axis.removeprefix('omit_')]==r['level']) ^ axis.startswith('omit_'))]
        keep = [d for d in sub if d['net']]
        check(r,'attempts',len(sub))
        check(r,'n',len(keep))
        check(r,'wins',sum(float(d['net'])>0 for d in keep))
        for func,field,key in [(mean,'net','mean_net'),(mean,'gross','mean_gross'),(median,'net','median_net')]:
            check(r,key,func(float(d[field]) for d in keep) if keep else None)
    print(len(trades),'investment attempts, by available complete price series',groups)

if __name__=='__main__':
    for test in sys.argv[1:] or ('xml','market'):
        {'xml':xml_checks,'other':lambda:xml_checks(True),'market':market}[test]()
