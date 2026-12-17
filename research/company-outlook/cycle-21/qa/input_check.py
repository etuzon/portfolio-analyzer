"""Reconstruct September 2022 Brazilian membership and period amounts independently."""
from collections import defaultdict, Counter
from csv import reader
from hashlib import sha256
from io import TextIOWrapper
from zipfile import ZipFile

from common import STUDY, rows, digest, verify, numeric, event, HERE, render, retain

W = STUDY/'.work'
PREVIOUS = STUDY.parent/'cycle-20'
END = '2022-12-12'
PERIODS = {
    'q1':(2022,'01-01','03-31'),
    'q2':(2022,'04-01','06-30'),
    'q3':(2022,'07-01','09-30'),
    'nine':(2022,'01-01','09-30'),
    'fy':(2021,'01-01','12-31'),
}
ACCOUNTS = {
    '3.01': ('sales','Receita de Venda de Bens e/ou Serviços'),
    '3.03': ('gross','Resultado Bruto'),
    '3.05': ('op','Resultado Antes do Resultado Financeiro e dos Tributos'),
    '3.11': ('net','Lucro/Prejuízo Consolidado do Período'),
}


def table(form,year,part=''):
    assert (form,year) in [('fca',2021),('fca',2022),('itr',2022),('dfp',2021)]
    root=f'{form}_cia_aberta_'
    file='stock.zip' if form=='itr' else f'{root}{year}.zip'
    path=(f'{root}{year}/' if form=='itr' else '')+f'{root}{part}{year}.csv'
    with ZipFile(W/file) as archive,archive.open(path) as f:
        rr=reader(TextIOWrapper(f,encoding='latin1',newline=''),delimiter=';')
        next(rr)
        yield from rr


def roster():
    verify(STUDY/'protocol.sha256')
    for line in (STUDY/'input_sources.txt').read_text().splitlines():
        name,checksum,_,_=line.split()
        assert digest(W/name)==checksum
    sectors={r['source']:r for r in rows(PREVIOUS/'sectors.csv')}
    # Read only names of legal issuers in the previously published recruitment metadata.
    appeared={r['id'] for r in rows(PREVIOUS/'roster.csv')}
    choices=defaultdict(list)
    for y in (2021,2022):
        known={r[6]:r for r in table('fca',y) if r[5]=='FCA' and max(r[1],r[7])<=END}
        for line in table('fca',y,'geral_'):
            h=known.get(line[3])
            if h:
                assert line[:3]==h[:3]
                choices[h[0]].append((h[7],int(h[6]),h,line))
    docs=defaultdict(list)
    for line in table('itr',2022):
        if line[1]=='2022-09-30' and line[2]=='1':
            assert line[5]=='ITR'
            docs[line[0]].append(line)
    accepted={}; rejected=Counter()
    for issuer,candidates in docs.items():
        if len(candidates)!=1:
            rejected['ambiguous']+=1
            continue
        r=candidates[0]
        if not r[1]<r[7]<=END:
            rejected['late']+=1
            continue
        if issuer not in choices:
            rejected['classification']+=1
            continue
        _,_,h,f=max(choices[issuer])
        if f[22:24]!=['31','12']:
            rejected['calendar']+=1
            continue
        section=sectors.get(f[16])
        if not section:
            rejected['industry']+=1
            continue
        accepted[issuer]=dict(id=issuer,code=r[4],name=r[3],q3_date=r[7],q3_id=r[6],sector=section['key'],
                              block=section['block'],fold=int(sha256(issuer.encode()).hexdigest(),16)%3,
                              fca_id=h[6],fca_date=h[7],fca_version=h[2],new=int(issuer not in appeared))
    print('BR September candidates',len(docs),'kept',len(accepted),'excluded',dict(rejected),
          'new legal IDs',sum(r['new'] for r in accepted.values()))
    return accepted


def amounts(population):
    read={}
    for form,y in [('itr',2022),('dfp',2021)]:
        windows=[(p,a,b) for p,(yr,a,b) in PERIODS.items() if yr==y]
        dates={str(y)+'-'+b for _,a,b in windows}
        docs=defaultdict(list)
        for d in table(form,y):
            if d[0] in population and d[2]=='1' and d[1] in dates:
                assert d[5]==form.upper()
                docs[d[0],d[1]].append(d)
        vintages=defaultdict(set)
        fields=defaultdict(set)
        for d in table(form,y,'DRE_con_'):
            if d[0] not in population or d[1] not in dates or d[11] not in ACCOUNTS:
                continue
            vintages[d[0],d[1]].add(d[2])
            if d[2]!='1' or d[4]!=population[d[0]]['code'] or d[6:8]!=['REAL','MIL'] or d[14]!='S':
                continue
            metric,desc=ACCOUNTS[d[11]]
            if d[12]!=desc: continue
            assert d[5].startswith('DF Consolidado')
            fields[(d[0],d[1],d[8],d[9],d[10],metric)].add(numeric(d[13]))
        for issuer in population:
            for period,start,end in windows:
                asof=f'{y}-{end}'
                latest='2022-06-30' if form=='dfp' else END
                belong=docs[issuer,asof]
                ver=vintages[issuer,asof]
                why=''
                doc,day='',''
                if len(belong)!=1:why='no_v1'
                else:
                    d=belong[0]; doc,day=d[6:8]
                    if d[4]!=population[issuer]['code']:why='identity'
                    elif not asof<day<=latest:why='time'
                    elif not ver:why='no_consolidated'
                    elif '1' not in ver:why='revised'
                r={'doc':doc,'filed':day,'version':' '.join(sorted(ver)),'problem':why,'year':str(y),'period':period}
                for code,yr,prefix in [('ÚLTIMO',y,''),('PENÚLTIMO',y-1,'prev_')]:
                    for metric,_ in ACCOUNTS.values():
                        values=fields[issuer,asof,code,f'{yr}-{start}',f'{yr}-{end}',metric]
                        r[prefix+metric]=next(iter(values)) if len(values)==1 and not why else None
                if not why and event(r['op'],r['sales'],r['prev_op'],r['prev_sales'])[0] is None:
                    r['problem']='basis'
                read[issuer,period]=r
    assert len(read)==5*len(population)
    print('BR input periods',len(read),dict(Counter(r['problem'] or 'eligible' for r in read.values())))
    return read


if __name__=='__main__':
    expected=roster()
    facts=amounts(expected)
    screen = list(rows(STUDY/'screen.csv'))
    assert len(screen)==718 and len({r['id'] for r in screen})==718
    assert [r for r in screen if not r['exclude']]==list(rows(STUDY/'roster.csv'))
    seen=set()
    for r in rows(STUDY/'roster.csv'):
        c=r['id']
        assert c not in seen and r['year']=='2022'
        seen.add(c)
        assert all(str(v)==r[k] for k,v in expected[c].items())
    assert seen==expected.keys()
    indexed={(r['id'],r['period']):r for r in rows(STUDY/'br_new_input.csv')}
    assert facts.keys()==indexed.keys()
    count=0
    for label,r in facts.items():
        candidate=indexed[label]
        for k,v in r.items():
            recorded=candidate[k] if type(v)==str else numeric(candidate[k])
            assert v==recorded,(label,k,v,recorded)
            count+=1
        assert candidate['code']==expected[label[0]]['code']
        assert (not r['doc'] and not candidate['url']) or candidate['url'].endswith('='+r['doc'])
    print('Verified roster and',count,'input cells, plus codes and document identities.')
