"""Build expectations from raw signed reports. Never import study functions or read prior retired outcomes."""
import itertools, math, json
from statistics import median
from datetime import date
from source import read, write, key, D, Counter, Path, re, filehash, compact
from decimal import getcontext
getcontext().prec=54

def norm(x):
    return D(x) if x not in (None,'','conflict') else None
def equal(a,b):
    if a in (None,'') or b in (None,''):return a in (None,'') and b in (None,'')
    if isinstance(a,str) and a==b:return True
    try:return abs(D(a)-D(b))<D('1e-9')
    except ArithmeticError:return False
def order(r):
    return r['id'],int(r['year'])
def us_prior(name='ledger'):
    out={order(r):r for r in itertools.islice(read('../cycle-21/'+name+'.csv'),781)}
    assert len(out)==781 and {r['sample'] for r in out.values()}=={'US'}
    return out
metrics=['sales','margin','netmargin','profit','net']
periods=['q1','q2','q3','nine','annual']
amount_fields=[p+k for p in ('','prev_') for k in ('sales','op','net','gross','cfo','ppe')]
def comparable(r,prefix=''):
    items={}
    for name in amount_fields:
        before=name.startswith('prev_')
        src=('prev_' if before else '') + prefix + name.removeprefix('prev_')
        items[name]=norm(r.get(src))
    if not set(r.get(prefix+'tags','').split()) & set(r.get('prev_'+prefix+'tags','').split()):
        items['sales']=items['prev_sales']=None
    return items

def extract_cn(manifest,ind):
    # Independently derived values intersect the frozen availability mask for this report.
    q=ind.get(manifest.get('art'),{})
    a={}
    for k in ('sales','prev_sales','op','prev_op','net','prev_net','cost','prev_cost'):
        for tag in ('','nine_'):
            a[tag+k]=norm(q.get(tag+k)) if manifest.get(tag+k) else None
            assert equal(a[tag+k],manifest.get(tag+k)),(manifest['art'],tag+k,a[tag+k],manifest.get(tag+k))
    for k in ('receipts','prev_receipts'):
        a[k]=norm(q.get(k)) if manifest.get(k) else None
        assert equal(a[k],manifest.get(k)),(manifest['art'],k,a[k])
    return a

def chinese_inputs():
    ind={d['art']:d for d in read('qa/inputs_read.csv')}
    for y in (2015,2019):
        refs={(d['code'],d['period']):d for d in read(f'facts{y}.csv')}
        for r in read(f'products{y}.csv'):
            c=r['code']
            if r['product']:
                report=refs[c,'fy']
                assert report['filed']==r['filed'] and report['url']==r['url']
                page=Path('.work/cn/'+report['art']+'.txt').read_text().split('\f')[int(r['page'])-1]
                assert compact(r['evidence']).replace('−','-') in compact(page).replace('−','-')
            qa={}
            for p,source in zip(periods,('q1','h1','q3','q3','fy')):
                d=refs.get((c,source),{})
                if d:
                    assert d['filed']<=f'{y}-12-12'
                    assert int(d['year'])==(y-(p=='annual'))
                a=extract_cn(d,ind)
                if p=='nine':
                    a={k.removeprefix('nine_'):v for k,v in a.items() if k.startswith('nine_')}
                if p=='q2':
                    first=qa['q1']
                    a={k:x-first[k] if x!=None and first.get(k)!=None else None for k,x in a.items()}
                for base in ('','prev_'):
                    if None not in (a[base+'sales'],a[base+'cost']):a[base+'gross']=a[base+'sales']-a[base+'cost']
                qa[p]=a
            yield (c,y),qa

def us_inputs(rows):
    issuer=set(c for c,y in rows)
    fix={d['acc']:d for d in read('../cycle-17/printed_sources.csv') if d['cik'] in issuer}
    add={d['acc']:d for d in read('../cycle-17/inputs_facts.csv') if d['cik'] in issuer and d['acc']}
    reports={}
    for d in read('../cycle-16/inputs.csv'):
        if d['cik'] not in issuer:continue
        for k in ('sales','prev_sales','ytd_sales','prev_ytd_sales'):
            v=fix.get(d['acc'],{}).get(k+'_thousands')
            if v and norm(d[k])!=None:d[k]=D(v)*1000
        reports[d['cik'],int(d['year']),d['period']]=dict(d,**add.get(d['acc'],{}))
    q2={(r['cik'],int(r['year'])):r for r in read('../cycle-20/us_june_input.csv') if (r['cik'],int(r['year'])) in rows}
    for c,y in rows:
        book={}
        for p,yr,src in [('q1',y,'Q1'),('q2',y,'Q2'),('q3',y,'Q3'),('nine',y,'Q3'),('annual',y-1,'FY'),('before',y-2,'FY')]:
            d=q2[c,y] if p=='q2' else reports[c,yr,src]
            if d['filed']>f'{y}-12-12':assert d.get('problem')
            a=comparable(d,'ytd_' if p=='nine' else '')
            if p=='q2' and c in ('0000099250','0000110019'):a['sales']=a['prev_sales']=None
            book[p]=a
        yield (c,y),book

def delta(a,metric):
    s,t=a.get('sales'),a.get('prev_sales')
    if not s or not t or min(s,t)<=0:return
    if metric=='sales':return (s/t-1)*100
    k='net' if metric.startswith('net') else 'gross' if metric=='gross' else 'op'
    b,c=a.get(k),a.get('prev_'+k)
    if None in (b,c):return
    if metric in ('margin','netmargin','gross'):return (b/s-c/t)*100
    return (b-c)/t*100

def decline(x):
    if x!=None:return int(x<D('-.5'))

def signal(a):
    d=delta(a,'margin')
    if d==None:return None
    now,before=a['sales'],a['prev_sales']
    yes=int(200*a['op']*before < now*(200*a['prev_op']-before))
    assert yes==decline(d)
    return yes

def all_median(numbers):
    if len(numbers)>=2 and None not in numbers:return median(numbers)

def worse(a,b):
    if None not in (a,b):return int(a<b)

def failure(*vals):
    if None not in vals:return int(any(x<=0 for x in vals))

def cash(a):
    if a.get('cfo')!=None and a.get('ppe')!=None and a['ppe']>=0:return a['cfo']-a['ppe']

def model(v,block):
    if None in v:return {'logit':None,'industry':None,'tree':None}
    field=list(map(float,v))
    res={}
    for k,group in [('logit','all'),('industry',block)]:
        model=fits['-1'+group]
        coef=model['coef']
        res[k]=int(coef[0]+sum(beta*(math.asinh(x)-mu)/sd for beta,x,mu,sd in zip(coef[1:],field,model['center'],model['scale']))>=0)
    tree=fits['-1all']['tree']
    while 'column' in tree:tree=tree['left' if field[tree['column']]<=tree['threshold'] else 'right']
    res['tree']=int(tree['events']*2>=tree['rows'])
    return res

fits=json.loads(Path('../cycle-20/fits.json').read_text())
def industry_map():
    sectors={}
    for y in (2015,2019):
        p=Path('.work/'+str(y)+'.txt')
        sector=''
        for line in p.read_text().splitlines():
            m=re.search(r'(?<!\d)\d{6}(?!\d)',line)
            if not m:continue
            label=re.search(r'(?<!\d)(\d\d)(?!\d)',line[:m.start()])
            if label:sector=label[1]
            sectors[m[0],y]=sector
    for r in read('industry.csv'):
        assert sectors.get((r['code'],int(r['year'])),'')==r['sector']
        assert r['date']<=r['year']+'-12-12'
    return sectors

def investigate():
    us=us_prior('predictions')
    industries=industry_map()
    raw=dict(us_inputs(us))|dict(chinese_inputs())
    product={(r['code'],int(r['year'])):r['product'] for y in (2015,2019) for r in read(f'products{y}.csv')}
    roster={(r['code'],int(r['year'])):int(r['sector']) for r in read('roster.csv')}
    sector_facts={(r['target'],int(r['origin']),r['peer']):comparable(r) for r in read('../cycle-19/sector_inputs.csv') if (r['target'],int(r['origin'])) in us}
    frozen={order(r):r for r in read('predictions.csv')}
    assert len(frozen)==963 and set(frozen)==set(raw)
    issue=[]
    checked=Counter()
    grade={}
    for (c,y),book in raw.items():
        d=frozen[c,y]
        usa=(c,y) in us
        if usa:
            for k,v in us[c,y].items():assert d[k]==v,(c,y,k)
        else:
            assert d['product']==product[c,y]
            assert d['sector']==industries.get((c,y),'')
            assert d['block']==('I' if roster[c,y]==10 else 'C' if roster[c,y] in (1,7,9) else 'M')
            assert not any(d[k] for k in ('v6','v7','early','stream','wrate'))
        exp={}
        for k in metrics:
            for p in periods:
                exp['c_'+k+'_'+p]=delta(book[p],k)
            exp['c_'+k+'_median']=all_median([delta(book[p],k) for p in periods[:3]])
            x,z=delta(book['annual'],k),delta(book['q3'],k)
            exp['c_'+k+'_shared']=None if None in (x,z) else median([x,z,D(0)])
            exp['c_'+k+'_flat']=0
        for p in periods:
            a=book[p]
            exp[p+'_pp']=delta(a,'margin')
            exp[p+'_sales']=delta(a,'sales')
            exp[p+'_margin']=100*a['op']/a['sales'] if a.get('op')!=None and (a.get('sales') or 0)>0 else None
        q3=book['q3']
        def signature(a):
            return tuple(a.get(k) for k in ('sales','prev_sales','op','prev_op'))
        for attr in ['product','sector']:
            if usa and attr=='sector':
                peers={other:sector_facts[c,y,other] for other in us[c,y]['peer_ids'].split()}
            else:
                unique={signature(q3)}
                peers={}
                for (other,year),row in frozen.items():
                    if other==c or y!=year or not d[attr] or d[attr]!=row[attr]:continue
                    peer=raw[other,y]['q3']
                    if signal(peer)==None or signature(peer) in unique:continue
                    peers[other]=peer
                    unique.add(signature(peer))
            assert set(d['product_ids' if attr=='product' else 'peer_ids'].split())==set(peers),(c,y,attr)
            for k in (metrics if attr=='product' else ['sales','margin']):
                m=all_median([delta(a,k) for a in peers.values()])
                if attr=='sector' and k=='sales' and any(signal(a)==None for a in peers.values()):m=None
                exp['c_'+k+'_'+attr]=m
            if attr=='sector':
                values=[delta(a,'margin') for a in peers.values()]
                high=max(values) if exp['c_margin_sector']!=None else None
        gp=delta(q3,'gross')
        exp['gross_pp']=gp
        exp['gp_down']=worse(q3.get('gross'),q3.get('prev_gross'))
        exp['receipts_down']=worse(q3.get('receipts'),q3.get('prev_receipts'))
        exp['op_check']=failure(book['annual']['op'],book['nine']['op'])
        exp['op_last']=failure(book['annual']['op'])
        if usa:
            exp['fcf_check']=failure(cash(book['annual']),cash(book['nine']))
            exp['fcf_last']=failure(cash(book['annual']))
        exp['q3']=signal(q3)
        exp['annual']=signal(book['annual'])
        exp['nine']=signal(book['nine'])
        if usa:
            for k in ('q3','annual','nine'):
                if not us[c,y][k]:exp[k]=None
        exp['peer']=decline(exp['c_margin_sector'])
        exp['product_signal']=decline(exp['c_margin_product'])
        exp['both_peers']=int(None not in (exp['peer'],exp['product_signal']))
        exp['consensus']=decline(exp['c_margin_shared'])
        exp['central']=decline(exp['c_margin_median'])
        anchor=norm(us[c,y]['v6']) if usa else exp['annual']
        earlier=any(signal(book[p])==1 for p in ['q1','q2'])
        cond=(exp['q3_sales'] or 0)<0 or (gp or 0)<0
        exp['base']=None
        if None not in (anchor,exp['q3']):
            own=bool(anchor or exp['q3'])
            base=own or exp['peer']==1
            press=base or (earlier and cond)
            exp.update(base=int(base),pressure=int(press),isolated=int(own),memory=int(base or earlier),
                       product_rule=int(own or exp['product_signal']==1 or earlier and cond) if exp['both_peers'] else int(press),
                       no_q2=int(base or signal(book['q1'])==1 and cond),
                       earned=int(press) if exp['gp_down']==None else int(base or earlier and exp['gp_down']),
                       collected=None if usa else int(press) if exp['receipts_down']==None else int(base or earlier and exp['receipts_down']))
            prio=None if None in (exp['gp_down'],exp['receipts_down']) else int(press and (q3['op']<0 or exp['q3']) and exp['gp_down'] and exp['receipts_down'])
            exp.update(priority=prio,light='R' if prio else 'Y' if press else 'G')
            oldred=base and (q3['op']<0 or exp['q3']==exp['nine']==1) and (exp['q3_sales']<0 or (exp['c_sales_sector'] or 0)<0)
            exp.update(red=int(oldred),color='R' if oldred else 'Y' if base else 'G')
            nine=book['nine']
            possible=all(exp['nine_'+sub]!=None and exp['nine_'+sub]>=0 for sub in ['sales','pp']) and (nine['op'] or 0)>0
            split=base and not (not own and possible and high>D('.5'))
            exp.update(split=int(split),exchange=int(split or (earlier and cond)),breadth=int(own or base and high<D('-.5')))
        else:
            for k in ('pressure','product_rule','no_q2','earned','collected','priority','light','color'):exp[k]=None
        if y==2015:assert not any(d[k] for k in ('industry','logit','tree'))
        else:exp.update(model([exp[k] for k in ('q3_margin','q3_pp','nine_pp','q3_sales')],d['block']))
        for k,v in exp.items():
            if not equal(v,d[k]):issue.append((c,y,k,v,d[k]))
            else:checked[d['sample']]+=1
        grade[c,y]={**d,**exp}
    print('Cross-checked fields',checked,'conflicts',len(issue),Counter(v[2] for v in issue))
    for detail in issue[:10]:print(detail)
    assert not issue
    return grade

if __name__=='__main__': investigate()
