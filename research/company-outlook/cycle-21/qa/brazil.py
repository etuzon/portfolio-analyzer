"""One-use historical BR outcome capture for Cycle 21. Research only.

Do not run capture without coordinator's prediction freeze and authorization.
Read-only replay checks the supplied vintages against the retained extraction.
"""
from common import HERE, STUDY, render, retain, digest, verify, rows, event, numeric, utc
from collections import Counter, defaultdict
from csv import DictReader
from decimal import Decimal
from datetime import date
from hashlib import sha1
from io import TextIOWrapper
import json
from pathlib import Path
from subprocess import run
import sys
from zipfile import ZipFile

CACHE = HERE/'.work'
BASE = 'https://raw.githubusercontent.com/leovnoliveira/get_data_cvm/cfd90d2cb86a824eaf0fd822dc6e36da0754db6c/dfp_zips/'
URL = 'https://www.rad.cvm.gov.br/ENETCONSULTA/frmDownloadDocumento.aspx?CodigoInstituicao=1&NumeroSequencialDocumento='
ACCOUNTS = {
    '3.01': ('sales','Receita de Venda de Bens e/ou Serviços'),
    '3.05': ('op','Resultado Antes do Resultado Financeiro e dos Tributos'),
    '3.11': ('net','Lucro/Prejuízo Consolidado do Período'),
    '3.03': ('gross','Resultado Bruto'),
}
PERIODS = ((2023,'fy'),(2022,'fy'),(2023,'q1'))


def files(capture):
    cache = CACHE
    if capture:
        cache.mkdir(exist_ok=True)
    input_log = dict((f,(h,t,u)) for f,h,t,u in
                     (s.split() for s in (STUDY/'input_sources.txt').read_text().splitlines()))
    tree = json.loads((STUDY/'.work/dfp.tree').read_text())
    assert tree['sha'] == BASE.split('/')[-3]
    log, sources = [], {}
    for year,period in PERIODS:
        name = f'dfp_cia_aberta_{year}.zip' if period=='fy' else 'stock.zip'
        if period=='fy':
            path = cache/name
            source = BASE + name
            if capture and not path.exists():
                tmp = path.with_suffix('.part')
                run(['curl','--fail','--location','--silent','--show-error','--retry','3','--max-time','180',
                      source,'--output',str(tmp)],check=True)
                tmp.replace(path)
            expected = next(e for e in tree['tree'] if e['path']=='dfp_zips/'+name)
            body = path.read_bytes()
            assert len(body)==expected['size']
            assert sha1(f'blob {len(body)}'.encode()+bytes([0])+body).hexdigest() == expected['sha']
            blob = expected['sha']
        else:
            path = STUDY/'.work'/name
            expected, previous, source = input_log[name]
            assert digest(path)==expected
            blob = ''
        sources[year,period] = path
        log.append(dict(path=name,sha256=digest(path),git_blob=blob,utc=utc(),bytes=path.stat().st_size,url=source))
    if capture:
        retain('sources.csv',render(log))
    else:
        for current,prior in zip(log,rows(HERE/'sources.csv'),strict=True):
            assert all(str(current[k])==v for k,v in prior.items() if k!='utc')
    return sources


def table(archive,book,year,section=''):
    root = f'{book}_cia_aberta_'
    prefix = root+str(year)+'/' if book=='itr' else ''
    member = prefix+root+section+str(year)+'.csv'
    with archive.open(member) as f:
        for line in DictReader(TextIOWrapper(f,encoding='latin1',newline=''), delimiter=';'):
            yield line


def extract(path,year,period,roster,dup,conflict):
    assert (year,period) in PERIODS
    book = 'dfp' if period=='fy' else 'itr'
    suffix = '-12-31' if period=='fy' else '-03-31'
    report_date = str(year)+suffix
    end = str(year+1)+'-06-30' if period=='fy' else str(year)+'-12-12'
    sequences = [('ÚLTIMO',year,''),('PENÚLTIMO',year-1,'prev_')]
    windows = {(which,str(y)+'-01-01',str(y)+suffix):pr for which,y,pr in sequences}
    docs,versions,amounts = defaultdict(list),defaultdict(set),defaultdict(set)
    with ZipFile(path) as packet:
        for d in table(packet,book,year):
            c = d['CNPJ_CIA']
            if d['DT_REFER']!=report_date or c not in roster or d['VERSAO']!='1':
                continue
            assert d['CATEG_DOC']==book.upper()
            docs[c].append(d)
        for line in table(packet,book,year,'DRE_con_'):
            c = line['CNPJ_CIA']
            tag = line['CD_CONTA']
            if line['DT_REFER']!=report_date or c not in roster or tag not in ACCOUNTS:
                continue
            versions[c].add(line['VERSAO'])
            if line['VERSAO']!='1' or roster[c]!=line['CD_CVM']:
                continue
            if (line['MOEDA'],line['ESCALA_MOEDA'],line['ST_CONTA_FIXA'])!=('REAL','MIL','S'):
                continue
            assert line['GRUPO_DFP'].startswith('DF Consolidado')
            field, desc = ACCOUNTS[tag]
            if line['DS_CONTA']!=desc:
                continue
            dates = (line['ORDEM_EXERC'],line['DT_INI_EXERC'],line['DT_FIM_EXERC'])
            if dates not in windows:
                continue
            value = Decimal(line['VL_CONTA']) if line['VL_CONTA'] else None
            amounts[c,windows[dates]+field].add(value if value is not None and value.is_finite() else None)
    for c,code in roster.items():
        if len(docs[c])>1:
            dup.extend(dict(id=c,year=year,period=period,doc=x['ID_DOC'],filed=x['DT_RECEB']) for x in docs[c])
        doc = docs[c][0] if len(docs[c])==1 else {}
        num,day = doc.get('ID_DOC',''),doc.get('DT_RECEB','')
        ver = versions[c]
        if not doc:
            reason = 'no_v1'
        elif code!=doc['CD_CVM']:
            reason = 'identity'
        elif not date.fromisoformat(report_date)<date.fromisoformat(day)<=date.fromisoformat(end):
            reason = 'time'
        elif not ver:
            reason = 'no_consolidated'
        elif '1' not in ver:
            reason = 'revised'
        else:
            reason = ''
        if doc:
            assert num.isdigit()
        out = dict(id=c,year=year,period=period,code=code,version=' '.join(sorted(ver)),doc=num,filed=day,
                   url=(URL+num if num else ''),problem=reason)
        for prefix in ('','prev_'):
            for met,_ in ACCOUNTS.values():
                name = prefix+met
                values = amounts[c,name]
                if len(values)>1:
                    conflict.append(dict(id=c,year=year,period=period,metric=name,values=' '.join(sorted(map(str,values)))))
                out[name] = next(iter(values)) if len(values)==1 and not reason else None
        if not reason and (out['op'] is None or out['prev_op'] is None or
                           min(out['sales'] or 0,out['prev_sales'] or 0)<=0):
            out['problem']='basis'
        yield out


def capture_outcomes(capture):
    locked = verify(STUDY/'freeze.sha256')
    assert (STUDY/'roster.csv').exists() and any('predic' in x or 'calls' in x for x in locked), locked
    verify(HERE/'before.sha256')
    verify(HERE/'capture.sha256')
    if capture:
        retain('open.utc',utc()+'\n')
    roster = {}
    for r in rows(STUDY/'roster.csv'):
        assert r['id'] not in roster and int(r['year'])==2022
        roster[r['id']] = r['code']
    assert roster
    packets = files(capture)
    dup,conflict = [],[]
    result = [r for (y,p),src in packets.items() for r in extract(src,y,p,roster,dup,conflict)]
    assert len(result)==len(roster)*len(PERIODS)
    assert len({(r['id'],r['period'],r['year']) for r in result})==len(result)
    retain('targets.csv',render(result))
    retain('duplicate_docs.csv',render(dup,'id year period doc filed'.split()))
    retain('conflicts.csv',render(conflict,'id year period metric values'.split()))
    print('Attempted periods',len(result),'ambiguous metadata rows',len(dup),'conflicts',len(conflict))
    for y,p in PERIODS:
        print(y,p,dict(Counter(r['problem'] or 'complete' for r in result if r['year']==y and r['period']==p)))
    verify(STUDY/'freeze.sha256')
    if capture:
        retain('sealed.utc',utc()+'\n')
        names = ['../freeze.sha256','../roster.csv','capture.sha256','open.utc','sources.csv','targets.csv',
                 'duplicate_docs.csv','conflicts.csv','sealed.utc']
        retain('sealed.sha256',''.join(digest(HERE/n)+'  '+n+'\n' for n in names))
    verify(HERE/'sealed.sha256')


if __name__=='__main__':
    assert sys.argv[1:] in (['capture'],['verify'])
    capture_outcomes(sys.argv[1]=='capture')
