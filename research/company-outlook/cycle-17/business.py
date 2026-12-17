"""Separate business resilience and organic sales challenges on exposed data."""
from study import D, OUT, Missing, need, num, detail, read, save, strict, compare, verify
from model import capital


def investment():
    book = detail('inputs')
    rows = []
    for row in read(OUT/'ledger.csv'):
        if row['horizon'] != 'long':
            continue
        y = int(row['year'])
        a, b = [book[row['cik'], 'FY', y-i] for i in (1, 2)]
        r = {k:row[k] for k in 'cik year name horizon cluster base_url prior_url outcome'.split()}
        r.update(start_url=b['url'], problem='', k0='', k1='', op0='', op1='', incremental_pct='',
                 below_start='', negative='', falling='', last='', average='', failure='')
        for key, val in [('last','op_last'),('average','capital'),('failure','op_failure')]:
            if row[val] != '':
                r[key] = int(row[val])
        try:
            need(strict(a,b),'scope')
            for key in ['assets','funds','due','debt']:
                need(num(a,'prev_'+key)==num(b,key),'recast_'+key)
            k0, k1, op0, op1 = capital(b), capital(a), num(b,'op'), num(a,'op')
            assert a['filed']<=f'{y}-12-12' and b['filed']<=f'{y}-12-12'
            r.update(k0=k0,k1=k1,op0=op0,op1=op1)
            need(k1>k0,'no_net_investment')
            ret = (op1-op0)/(k1-k0)
            r.update(incremental_pct=100*ret,negative=int(ret<0),falling=int(op1<op0),
                     below_start=int((op1-op0)*k0 < op0*(k1-k0)))
            assert r['negative']==r['falling'] and r['below_start']==(op1*k0 < op0*k1)
        except Missing as ex:
            r['problem']=str(ex)
        rows.append(r)
    save('reinvestment.csv',rows)
    metrics=[]
    for name, methods in [('positive_delta',['last','falling','negative','below_start']),
                          ('average_available',['last','falling','negative','below_start','average'])]:
        support = [r for r in rows if all(r[m]!='' for m in methods)]
        for m in methods:
            metrics.append(dict(sample=name,origins=len(rows),**compare(support,m,'last','failure',True)))
    save('reinvestment_metrics.csv', metrics)


def organic():
    folder='../cycle-14/finance/'
    reports = {r['source']:r for r in read(folder+'commercial.csv')}
    receipts = {r['source']:r for r in read(folder+'sources.csv')}
    rows = []
    methods = ['reported','organic','guide','flat']
    for issuer in ('PG','KMB'):
        for y in range(2019,2026):
            a, b = issuer+str(y-1), issuer+str(y)
            x, z = reports[a], reports[b]
            u, v = receipts[a], receipts[b]
            assert v['period_start']<=u['filed']<v['period_end']<v['filed']
            guide = (D(x['guide_low'])+D(x['guide_high']))/2 if x['guide_low'] and x['guide_high'] else ''
            actual = D(z['organic']) if z['scope']==x['scope'] else ''
            forecasts=dict(reported=D(x['reported']),organic=D(x['organic']),guide=guide,flat=D(0))
            r = dict(horizon='underway',year=y,issuer=issuer,origin=u['filed'],source=u['url'],
                     released=v['filed'],outcome=v['url'],result=actual,**forecasts)
            for key, val in forecasts.items():
                r[key+'_error'] = abs(val-actual) if actual!='' and val!='' else ''
                r[key+'_down'] = int(val<0) if val!='' else ''
                r[key+'_slower'] = int(val<forecasts['organic']) if val!='' else ''
            r['down'] = int(actual<0) if actual!='' else ''
            r['slower'] = int(actual<forecasts['organic']) if actual!='' else ''
            rows.append(r)
    save('organic.csv',rows)
    joint = [r for r in rows if r['guide']!='' and r['result']!='']
    metrics=[]
    for target in ('down','slower'):
        for m in methods:
            mae = sum(r[m+'_error'] for r in joint)/len(joint)
            metrics.append(dict(target=target,total=len(rows),mae=mae,
                                **compare(joint,m+'_'+target,'organic_'+target,target)))
    save('organic_metrics.csv',metrics)


if __name__=='__main__':
    verify('business.sha256')
    investment()
    organic()
