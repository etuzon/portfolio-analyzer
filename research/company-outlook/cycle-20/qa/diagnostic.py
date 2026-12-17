"""Recompute the post-lock diagnostics and check the offline payload."""
from collections import Counter, defaultdict
import csv
from datetime import date
from decimal import Decimal as D
from hashlib import sha256
import json
import re
from statistics import median,mean
from lineage import ROOT,rows,book,check,checks


def all_fields(row,**args):
    for k,v in args.items():check(row,k,v,str(row)[:80])


def panels():
    data = rows('ledger.csv')
    z = book(data,'sample','id','year')
    pool = defaultdict(list)
    tracks = defaultdict(list)
    observations = defaultdict(list)
    warnings = defaultdict(list)
    fields = 'wrate arload absorption stream overhead gross remaining debtgap creditgap annual q3 peer v6 v7 early logit industry tree'.split()
    for r in data:
        s=r['sample']
        pool[s].append(r)
        stages=['roster']
        if r['actual']:
            stages+=['result']
            if not r['base']:stages+=['result without both inputs']
        if r['base']:
            stages+=['base issued']
            if r['missing']=='revised':stages+=['base issued but only revision in target extract']
            if r['actual']:
                stages+=['base graded']
                if r['complete']=='1':stages+=['all three quarters known and graded']
                for pth in ('all',r['path']):
                    for pred in ('all','base warning' if r['base']=='1' else 'base silence'):
                        tracks[s,pth,pred].append(r)
                if r['base']=='1':
                    for field in fields:warnings[s,field,r[field] or 'unknown'].append(r)
        for y in ('all',r['year']):
            for stage in stages:observations[s,y,stage].append(r)
    def positive(part,field):return sum(int(v[field] or '0') for v in part)
    def distinct(part,key):return len({v[key]for v in part})
    for r in rows('attrition.csv'):
        t=observations.pop((r['sample'],r['year'],r['stage']),[])
        all_fields(r,n=len(t),issuers=distinct(t,'id'),sectors=distinct(t,'sector'),groups=distinct(t,'group'),
                   known=sum(v['actual']!='' for v in t),event=positive(t,'actual'),severe=positive(t,'severe'))
    assert not observations
    for r in rows('paths.csv'):
        t=tracks.pop((r['sample'],r['path'],r['source']))
        all_fields(r,n=len(t),declines=positive(t,'actual'),severe=positive(t,'severe'),base=positive(t,'base'),
                   cleared=sum(v['safe']!=v['base']for v in t),activity=positive(t,'memory'))
    assert not tracks
    for r in rows('warning_context.csv'):
        t=warnings.pop((r['sample'],r['warning_detail'],r['other_signal']))
        all_fields(r,n=len(t),issuers=distinct(t,'id'),event=positive(t,'actual'),false_alarms=len(t)-positive(t,'actual'),severe=positive(t,'severe'))
    for (s,k,a) in warnings:
        assert a=='unknown' and not any(v[k] for v in pool[s]), (s,k,a)
    for r in rows('missing_bounds.csv'):
        y,m=r['target'],r['method']
        a=Counter()
        for v in pool[r['sample']]:
            if v['base']=='' or v[m]=='':continue
            switch=int(v[m])-int(v['base'])
            a['paired']+=1
            if v[y]:
                a['graded']+=1
                value=switch*int(v[y])
                a['detected_gain']+=int(value>0)
                a['detected_loss']+=int(value<0)
                a['min_net_detected']+=value
                a['max_net_detected']+=value
            else:
                a['missing']+=1
                a['unknown_switch']+=abs(switch)
                a['min_net_detected']+=min(0,switch)
                a['max_net_detected']+=max(0,switch)
        for k in list(r)[3:]:check(r,k,a[k])
    def lag(a,b):
        return (date.fromisoformat(a)-date.fromisoformat(b)).days if a and b else None
    letters=book(rows('clocks.csv'),'sample','id','year')
    assert set(letters)=={key for key,v in z.items() if v['base']}
    for key,r in letters.items():
        v=z[key]
        given=min((v[f'q{i+1}_date']for i,x in enumerate(v['path']) if x=='1'),default='')
        match={k:v[k]for k in list(r)[:14]}
        all_fields(r,**match,first_earlier=given,days_before_decision=lag(v['decision'],given),q3_date=v['q3_date'],
                   last_peer=v['peer_date'],latest_peer_vs_own=lag(v['peer_date'],v['q3_date']),
                   first_target_quarter=v['first_date'],quarter_days=lag(v['first_date'],v['decision']),
                   annual_days=lag(v['published'],v['decision']) if v['actual'] else None,
                   q1=v['q1_url'],q2=v['q2_url'],q3=v['q3_url'],result=v['outcome'])
    assert {k:r for k,r in letters.items() if r['severe']=='1' and r['safe']=='0'}==book(rows('severe_review.csv'),'sample','id','year')
    for r in rows('growth_tail.csv'):
        s,m=r['sample'],r['metric']
        base='c_'+m+'_'
        t=[v for v in pool[s] if v['out_'+m] and all(v[base+method] for method in ('q3','annual','nine','median','flat'))]
        actual=[D(v['out_'+m]) for v in t]
        est=[D(v[base+'median']) for v in t]
        errors=[abs(x-y) for x,y in zip(est,actual)]
        excess=[x-abs(y) for x,y in zip(errors,actual)]
        worst=errors.index(max(errors))
        who=t[worst]['id']
        other=[x for x,v in zip(excess,t) if v['id']!=who]
        all_fields(r,id=who,year=t[worst]['year'],name=t[worst]['name'],n=len(t),actual=actual[worst],forecast=est[worst],
                   absolute_error=errors[worst],excess_mae=mean(excess),median_abs_err=median(errors),median_flat=median(map(abs,actual)),
                   better_than_flat=sum(x<0 for x in excess),same_as_flat=excess.count(0),n_without_worst_issuer=len(other),excess_omit_issuer=mean(other))
        for field in ('year','group','id'):
            cases={v[field] for v in t} if field!='id' else {who}
            for level in cases:
                take=[i for i,v in enumerate(t) if v[field]!=level]
                better=median([abs(actual[i]) for i in take])<median([errors[i] for i in take])
                assert better,(s,m,field,level)
            if field=='id':continue
            delta=[mean([x for x,v in zip(excess,t)if v[field]!=level]) for level in set(v[field]for v in t)]
            check(r,'min_omit_'+field,min(delta))
            check(r,'max_omit_'+field,max(delta))
    print('Matched diagnostics cells',sum(checks.values()))


def article():
    # Independent display checks. A one-decimal print allows half a tenth.
    lines=(ROOT/'README.md').read_text().splitlines()
    def tab(header):
        i=next(i for i,l in enumerate(lines) if l.startswith('| '+header))+2
        out=[]
        while lines[i].startswith('|'):
            out.append([x.strip().replace('−','-') for x in lines[i].split('|')[1:-1]])
            i+=1
        return out
    def close(v,x):
        if v=='Undefined':assert not x
        else:
            a=v.rstrip('%')
            precision=len(a.split('.')[1]) if '.' in a else 0
            assert abs(float(a)-float(x))<=.50000001/10**precision,(v,x)
    def interval(cell,r):
        for k,v in zip(['delta','delta_lo','delta_hi'],cell.translate(str.maketrans('','','[,]')).split(),strict=True):close(v,r[k])
    def pair(cells,r):
        for k,v in zip(('correct','tp','fp','hit_severe'),cells):
            left,right=map(int,v.split('/'))
            assert (left,right)==(int(r[k]),int(r['ref_'+k]))
    a=book(rows('pairs.csv'),'sample','method','ref')
    for header,s,order in [('US policy','US','base safe durable demand isolated rescue memory logit industry tree always never'),
                           ('Brazil on common base','BR','base safe durable demand memory logit tree')]:
        for vals,key in zip(tab(header),order.split(),strict=True):
            r=a[s,key,'base']
            for k,v in zip(('correct','accuracy','balanced','precision','recall','tp','fp','hit_severe'),vals[1:]):
                close(v.split('/')[0],r[k])
                if '/' in v:assert v.split('/')[1]==(r['severe'] if k=='hit_severe' else str(int(r['tp'])+int(r['fn'])))
            if s=='US' and key!='base':interval(vals[-1],r)
    for vals,k in zip(tab('US comparator'),'v6 v7 early stream wrate q3 nine annual peer'.split(),strict=True):
        r=a['US','safe',k]
        assert vals[1]==r['n']
        pair(vals[2:-1],r)
        close(vals[-1],r['delta'])
    b=book(rows('quality.csv'),'sample','method','ref','target')
    for vals,(s,target) in zip(tab('Matched comparison'),[('US','op_failure'),('US','fcf_failure'),('BR','op_failure')],strict=True):
        r=b[s,'persistent','last',target]
        assert vals[0].split()[-1]==r['n']+'/'+r['attempts']
        pair(vals[1:4],r)
        for k,v in zip(('accuracy','balanced','precision','recall','wilson'),vals[4:-1],strict=True):close(v,r[k])
        interval(vals[-1],r)
    c=book(rows('growth.csv'),'sample','method','metric')
    for vals,m in zip(tab('Measure '),('sales','margin','netmargin','profit','net'),strict=True):
        for s,col in [('US',1),('BR',3)]:
            for k,x in zip(['median','flat'],vals[col+1].split('/'),strict=True):
                r=c[s,k,m]
                assert r['n']==vals[col]
                close(x.strip(),r['mae'])
    lines=(ROOT/'investigations.md').read_text().splitlines()
    clocks=book(rows('paths.csv'),'sample','path','source')
    for path,left,n,right,m in tab('Q1, Q2, Q3'):
        for sample,rate,severe in [('US',left,n),('BR',right,m)]:
            x=clocks[sample,path,'all']
            assert rate==x['declines']+'/'+x['n'] and severe==x['severe']
    context=book(rows('warning_context.csv'),'sample','warning_detail','other_signal')
    for row,k in zip(tab('Evidence checked'),'wrate arload absorption overhead gross remaining debtgap creditgap'.split(),strict=True):
        for qty,level in zip(row[1:4],['1','0','unknown']):
            z=context.get(('US',k,level),{'event':'0','n':'0'})
            assert qty==z['event']+'/'+z['n']
            if level=='0':assert row[4]==z['severe']
    print('Five research-note and two investigation tables checked')


def offline():
    b=(ROOT/'report/index.html').read_bytes()
    tables=json.loads(re.search(br'<script type="application/json" id="data">(.*?)</script>',b,re.S).group(1))['tables']
    assert len(tables)==12
    for name,items in tables.items():
        with (ROOT/(name+'.csv')).open(encoding='utf-8-sig',newline='') as infile:
            assert items==list(csv.reader(infile)),name
    print('Exact tables',len(tables),'offline report',sha256(b).hexdigest())


if __name__=='__main__':
    panels()
    offline()
    article()
