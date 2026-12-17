from chronology import *
def make():
    cases=read('blindspots.csv')
    src=groupby_sources();t=take('timeline.csv',key)
    q2=Path('q2.txt').read_text().splitlines();q3=Path('third.txt').read_text().splitlines()
    notes=[];rows=[];sources=[]
    cash=take('inputs.csv',key)
    for i,r in enumerate(cases):
        c,y=key(r);j=int(y)
        h,m=archive.history(c,src[c])
        for a in (j,j+1):
            for p in ['Q1','Q3','FY']:
                b=archive.first(c,p,a,h,m)
                sources.append(dict(i=i,**b))
        v=t[key(r)]
        x=[z for z in read('filing_index.csv') if key(z)==key(r) and z['form']=='10-Q']
        assert len(x)==2
        q3t=archive.first(c,'Q3',j+1,h,m)
        e={};z=dict(cik=c,name=r['name'],year=y,filed=r['filed'],next_weekday=v['next_weekday'])
        def put(k,when,url,warning):
            z[k+'_date']=when;z[k+'_url']=url;z[k]=warning
            if warning=='1':e[k]=(when,url)
        for k in ('origQ1','origQ3','q4','current','nextQ1'):
            put(k,v[k+'_date'],v[k+'_source'],v[k])
        for k,s,doc in [('origQ2',q2[2*i],x[0]),('nextQ2',q2[2*i+1],x[1]),('nextQ3',q3[i],q3t)]:
            scale,sa,sb,oa,ob,loc=s.split()
            a,b,u,w=map(D,[sa,sb,oa,ob])
            diff=100*(u/a-w/b)
            if k=='nextQ3':
                q=cash[c,y];assert b*D(scale)==D(q['sales']) and w*D(scale)==D(q['op'])
                if v['laterQ3']:assert abs(diff-D(v['laterQ3_pp']))<D('1e-9')
            dt=doc.get('date',doc.get('filed'))
            assert doc['period'].endswith('06-30') if k!='nextQ3' else not doc['problem']
            put(k,dt,doc['url'],str(int(flag(diff))))
            notes.append(dict(cik=c,name=r['name'],origin=y,quarter=k,filed=dt,accepted=doc['accepted'],url=doc['url'],reader_line=loc,scale=scale,
                sales=sa,prev_sales=sb,op=oa,prev_op=ob,delta=diff,warning=int(flag(diff))))
        put('targetFY',r['published'],r['outcome'],'1')
        for name,choices in [('first_warning',['origQ1','origQ2','origQ3','q4','nextQ1','nextQ2','nextQ3','targetFY']),
                             ('first_target',['nextQ1','nextQ2','nextQ3','targetFY']),('first_later',['q4','current','nextQ1','nextQ2','nextQ3','targetFY'])]:
            d,k,url=min((e[f][0],f,e[f][1]) for f in choices if f in e)
            z[name]=d;z[name+'_period']=k;z[name+'_url']=url;z[name+'_days']=days(d,r['filed'])
        z.update(filing_days=days(r['published'],r['filed']),decision_days=days(z['first_target'],r['decision']),prior_fy=r['annual'],nine=r['nineown'])
        rows.append(z)
    save('quarters.csv',sources);save('interim.csv',notes);save('severe_timing.csv',rows)
if __name__=='__main__':make()
