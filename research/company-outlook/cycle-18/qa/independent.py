"""QA comparison of homebuilder, MYR and Israeli tests plus all statement screens. Uses only static files."""
from aggregate import *
from itertools import product
from statistics import mean, median
from decimal import InvalidOperation

def additional():
    before=load('builders_inputs')
    after={(r['issuer'],str(int(r['fy'])-1)):r for r in load('builders_outcomes')}
    more=index(load('finance/cancels'),'issuer year')
    pairs=index(load('builders'),'issuer year')
    assert len(before)==len(after)==len(more)==len(pairs)==9
    results={}
    for r in before:
        key=(r['issuer'],r['year'])
        b,c=after[key],more[key]
        y=int(key[1])
        assert f'{y}-09-30'<r['date']<=c['filed']<=f'{y}-12-12'<f'{y+1}-12-31'<b['date']
        def growth(z,k,p=None):
            a,d=D(z[k]),D(z['prev_'+k])
            if p:
                a*=D(z['prev_'+p])
                d*=D(z[p])
            assert 0<min(a,d)
            return 100*(a-d)/d
        f=dict(book=growth(r,'dollars'), units=growth(r,'backlog'), price=growth(r,'dollars','backlog'),
               orders=growth(r,'orders'),q3=growth(r,'sales'),flat=0,
               cancel=(D(r['cancel'])>D(r['prev_cancel'])) if r['prev_cancel'] else None,
               actual=growth(b,'sales'),deliveries=growth(b,'units'),realized=growth(b,'sales','units'),
               gross_pp=100*(D(b['prev_cost'])/D(b['prev_sales'])-D(b['cost'])/D(b['sales'])))
        check(pairs[key],origin=r['date'],reported=b['date'],source=r['url'],result=b['url'],**f)
        gross=D(c['gross_q3_pct'])>D(c['prev_gross_q3_pct'])
        assert gross==(y==2022)
        results[key]=f|dict(gross_rise=gross,common_2022=y==2022)
    def evaluate(g,m,t):
        tp,fp,fn,tn=[0]*4
        errs=[]
        for s in g:
            warn=s[m] if type(s[m])==bool else s[m]<0
            bad=s[t]<0
            tp+=warn and bad
            fp+=warn and not bad
            fn+=not warn and bad
            tn+=not warn and not bad
            if type(s[m])!=bool and t!='gross_pp':errs.append(abs(s[m]-s[t]))
        return dict(n=len(g),tp=tp,fp=fp,fn=fn,tn=tn,correct=tp+tn),errs
    metrics=load('builders_metrics')
    assert len(index(metrics,'method target scope'))==84
    for row in metrics:
        m,t,s=(row[k] for k in ('method','target','scope'))
        g=[r for k,r in results.items() if r[m]!=None and not (s=='paired_cancellations' and r['cancel']==None or s=='omit_recast' and k==('PulteGroup','2022'))]
        cells,e=evaluate(g,m,t)
        check(row,**cells,mae=mean(e) if e else None,medae=median(e) if e else None)
    metrics=load('finance/cancellations')
    assert len(index(metrics,'factor target omit'))==224
    def pct(a,b):
        return round(share(a,b),4) if b else None
    for row in metrics:
        m,t,s=(row[k] for k in ('factor','target','omit'))
        g=[r for k,r in results.items() if s not in k]
        v,e=evaluate(g,m,t)
        n,tp,fp,fn,tn=(v[k] for k in ('n','tp','fp','fn','tn'))
        bal=round(50*(tp/(tp+fn)+tn/(tn+fp)),4) if (tp+fn and tn+fp) else None
        check(row,**v,accuracy_pct=pct(tp+tn,n),balanced_pct=bal,precision_pct=pct(tp,tp+fp),recall_pct=pct(tp,tp+fn))
    print('Builders 9, 84 + 224 metrics. All gross cancellation rises coincide with 2022.')
    evidence=load('project_inputs')
    ledger={r['year']:r for r in load('ledger') if r['horizon']=='future' and r['cik']=='0000700923'}
    rows=load('project')
    assert len(rows)==len(evidence)==len(ledger)==5
    for i,r in enumerate(evidence):
        if i:assert r['prior_september']==evidence[i-1]['claims']
        chosen=ledger[r['year']]
        check(rows[i],**{k:chosen[k] for k in rows[i] if k in chosen and k not in r},**r,
              q_rev=D(r['op_revision_q3'])<0,m_rev=D(r['op_revision_9m'])<0,claims_rise=D(r['claims'])>D(r['prior_september']))
    summaries=index(load('project_metrics'),'method')
    assert len(summaries)==12
    for s in summaries.values():measure(s,rows)
    print('MYR 5, 12 metrics')

def israel():
    locked(['method.sha256'],BASE/'finance')
    data={r['id']:r for r in load('finance/annual')+load('finance/quarters')}
    src={r['id']:r for r in load('finance/sources')}
    checks=index(load('finance/warnings'),'issuer year')
    table=index(load('finance/resets'),'issuer year method')
    assert (len(src),len(data),len(checks),len(table))==(35,22,8,88)
    for code,z in data.items():
        assert z['filed']==src[code]['published']>src[code]['fiscal_end'] and min(int(z['scale']),int(code[3:7]))>0
        assert src[code]['fiscal_end']==code[3:7]+('-12-31' if code[-1]=='F' else '-09-30')
    def income(r,s=''):
        return [D(r[name+s])*D(r['scale'])/1000000 for name in ('revenue','op')]
    def compare(n,o):
        a,b=n
        c,d=o
        assert a>0 and c>0
        return 100*(a-c)/c,100*(b*c-d*a)/a/c
    def equal(first,later):
        assert first==later or (company=='ZIM' and [round(z,1) for z in first]==later)
    def ttm(a,b,c):
        assert a[0]>c[0]
        return [v+w-x for v,w,x in zip(a,b,c)]
    for (company,year),summary in checks.items():
        y=int(year)
        q,p,last,full,following=[data[company+str(j)+k] for j,k in [(y,'Q'),(y-1,'Q'),(y-1,'F'),(y,'F'),(y+1,'F')]]
        signal,cut,published=date.fromisoformat(q['filed']),date(y,12,12),date.fromisoformat(following['filed'])
        assert max(last['filed'],p['filed'])<q['filed']<str(cut)<full['filed']<following['filed']
        old=income(data[f'{company}{y-2}F']) if y>2021 else ([D('3299.761'),D('153.022')] if company=='ZIM' else [D(5271),D(756)])
        equal(old,income(last,'Prior'))
        equal(income(full),income(following,'Prior'))
        equal(income(p,'9'),income(q,'9prior'))
        equal(income(p,'Q'),income(q,'Qprior'))
        R,O=income(q,'9')
        u,n,uq,px,p9,py=[D(q[k]) for k in ('unitsQ','units9','unitsQprior','priceQ','price9','priceQprior')]
        exposure=p9*n/1000 if company=='ZIM' else D(q['potash_external9'])
        assert 0<exposure<R and min(u,n,uq,px,p9,py)>0
        def delta(k,a=0,b=0,c=0):
            if k=='volume':
                diff=3*(u+a)-(n+b)
                return diff*((p9+c)/1000 if company=='ZIM' else (exposure+c)/(n+b))
            diff=px+a-(p9+b)
            return diff*((n+c)/1000 if company=='ZIM' else (exposure+c)/(p9+b))
        def effect(d,profit=True):
            assert R+d>0
            return 100*d/R,100*d*(R*profit-O)/R/(R+d)
        expected=dict(issuer=company,year=y,q=q['id'],priorq=p['id'],annualID=last['id'],signal=signal,cut=cut,days_to_FY=(date(y+1,1,1)-signal).days)
        points=dict(flat=(D(0),D(0)),q3=compare(income(q,'Q'),income(q,'Qprior')),nine=compare((R,O),income(q,'9prior')),
            annual=compare(income(last),income(last,'Prior')),
            trailing=compare(ttm(income(last),[R,O],income(p,'9')),ttm(old,income(p,'9'),income(p,'9prior'))),
            volume_zero_profit=effect(delta('volume'),False))
        for k in ('price','volume'):
            points[k]=effect(delta(k))
            bounds=[effect(delta(k,*args))[1] for args in product([D('-.5'),D('.5')],repeat=3)]
            check(summary,**{k+'_low_pp':min(bounds),k+'_high_pp':max(bounds),'d'+k:delta(k)})
        calls={k:v[1]<D('-.5') for k,v in points.items()}|dict(always=True,price_yoy=px<py,volume_yoy=u<uq)
        check(summary,**expected,**calls,revenue9=R,op9=O,exposed9=exposure)
        sales,margin=compare(income(following),income(following,'Prior'))
        event=margin<D('-.5')
        severe=D(following['op'])<0<D(following['opPrior'])
        for k,v in calls.items():
            growth,change=points.get(k,(None,None))
            check(table[company,year,k],**expected,outcome=following['id'],published=published,days_from_signal=(published-signal).days,
                  days_from_cut=(published-cut).days,pred_growth=growth,pred_margin=change,warning=v,actual_growth=sales,
                  actual_margin=margin,decline=event,profit_to_loss=severe,correct=v==event,class_id=('T' if v==event else 'F')+('P' if v else 'N'),
                  q3=calls['q3'],annual=calls['annual'])
    summaries=index(load('finance/reset_metrics'),'method')
    assert len(summaries)==11
    for (m,),r in summaries.items():
        cases=[s for a,s in table.items() if a[-1]==m]
        tp,fp,tn,fn=(sum(s['class_id']==label for s in cases) for label in ('TP','FP','TN','FN'))
        check(r,N=8,TP=tp,FP=fp,TN=tn,FN=fn,correct=tp+tn,accuracy=share(tp+tn,8),balanced=50*(tp/(tp+fn)+tn/(tn+fp)),
            precision=share(tp,tp+fp),recall=share(tp,tp+fn),missed_switches=sum(z['profit_to_loss']=='1' and z['warning']=='0' for z in cases))
        for j in ('growth','margin'):
            errors=[abs(D(c['pred_'+j])-D(c['actual_'+j])) for c in cases if c['pred_'+j]!='']
            check(r,**{j+'_mae':mean(errors) if errors else None,j+'_medae':median(errors) if errors else None})
        for j in ('issuer','year'):
            rates=[mean(100*int(c['correct']) for c in cases if c[j]!=v) for v in {c[j] for c in cases}]
            check(r,**{j+'_low':min(rates),j+'_high':max(rates)})
        for j in ('q3','annual'):
            switched=Counter(z['class_id'] for z in cases if z[j]!=z['warning'])
            check(r,**{j+'_'+k:switched[tag] for k,tag in zip(('gained','lost','added','removed'),('TP','FN','FP','TN'))})
    print('Israel 8, 88 grades, 11 metrics. FY2023 ICL cash break', D(data['ICL2024F']['cfoPrior'])-D(data['ICL2023F']['cfo']))

def screens():
    f={(r['cik'],r['acc']):r for r in load('inputs')+load('later')}
    owners=Counter(k[1] for k in f)
    screen=index(load('statement_screen'),'acc cik basis')
    assert len(screen)==sum(4 if r['period']=='Q3' else 2 for r in f.values())
    counts=Counter()
    for (code,cik,b),z in screen.items():
        r=f[cik,code]
        p='' if b=='current' else b
        def calc(k):
            try:
                s=D(r[p+'sales'])
                if s<=0 or not r[p+'tags']:return None
                if k=='op_pct':return 100*D(r[p+'op'])/s
                keys=('gross','cogs') if k=='gross_gap' else ('op','expense')
                return sum(D(r[p+item]) for item in keys)-s
            except InvalidOperation:return None
        check(z,**{key:r[key] for key in ('filed','year','period','url')},sales=r[p+'sales'],op=r[p+'op'],owners=owners[code],
            **{k:calc(k) for k in ('gross_gap','op_gap','op_pct')})
        for k in ('gross_gap','op_gap'):
            if z[k]:counts[k,int(D(z[k])==0)]+=1
    print('Statements',len(f),len(owners),len(screen),counts)

if __name__=='__main__':
    additional()
    israel()
    screens()
    print('Cross-checks',SEEN)
