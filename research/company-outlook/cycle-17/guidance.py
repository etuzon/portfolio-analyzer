"""Independent Q4 sales challenge and later FY+1 operating warnings. USD million."""
from challenges import numeric, compare, detail, D, read, save, verify
from statistics import mean

def run():
    verify('guide.sha256')
    b=detail('inputs')
    data=numeric()
    future={(r['cik'],int(r['year'])):r for r in data if r['horizon']=='future' and r['cik'] in ['0000029002','0001463101']}
    prior={}
    out=[]
    for r in read('guidance.csv'):
        c,y=r['cik'],int(r['year'])
        t=future.pop((c,y))
        q,l,h,v=[D(r[k]) for k in ['quarter','low','high','result']]
        assert q*1000000==D(b[c,'Q3',y]['sales'])
        assert f'{y}-09-30'<r['guided']<=f'{y}-12-12'<r['released']<=f'{y+1}-03-31'
        assert l<h and q>0 and v>0
        m=(l+h)/2
        ok=not r['basis'].startswith('excluded')
        last=prior.get((c,y-1))
        adj=m+q*last if last is not None else ''
        if ok:prior[c,y]=(v-m)/q
        row={k:t[k] for k in ('horizon','name','q3own','year','cik','cluster','severe','actual','delta','outcome','url')}
        row.update(sequential=int(v<q),base=q,mid=m,corrected=adj,range_hit=int(l<=v<=h) if ok else '',
                   guide_down=int(m<q) if r['basis']!='excluded_liteon' else '',
                   prior_miss=int(last<0) if last is not None else '',comparable=int(ok))
        for k in ['base','mid','corrected']:
            x=row[k]
            row[k+'_error']=100*(x-v)/q if ok and x!='' else ''
            row[k+'_down']=int(x<q) if ok and x!='' else ''
        out.append(r|row)
    assert not future
    save('guided_cases.csv',out)
    tests=[]
    for field in ['mid','corrected']:
        rows=[r for r in out if r[field+'_error']!='']
        for k in (['base','mid'] if field=='mid' else ['mid','corrected']):
            t=compare(rows,k+'_down','base_down' if field=='mid' else 'mid_down','sequential',True)
            t['horizon']='q4'
            tests.append(dict(sample=field,mae_pct_q3=mean(abs(r[k+'_error']) for r in rows),**t))
    for k in ['guide_down','prior_miss']:
        tests.append(dict(sample='warning',mae_pct_q3='',**compare(out,k,ci=True)))
    save('guided_metrics.csv',tests)
if __name__=='__main__':run()
