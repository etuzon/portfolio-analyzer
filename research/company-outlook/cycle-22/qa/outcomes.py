"""Independent dated grades. Use primary extracts for the US and the QA parser for China."""
from claims import *
from source import contrast
from collections import defaultdict

def us_financial(calls):
    wanted={(c,y+a,t) for c,y in calls for a,t in [(1,'Q1'),(1,'FY'),(2,'FY')]}
    fix={r['acc']:r for r in read('../cycle-17/printed_sources.csv')}
    out={}
    for d in read('../cycle-18/later.csv'):
        k=(d['cik'],int(d['year']),d['period'])
        if k not in wanted:continue
        assert k not in out,k
        if d['acc']:
            assert d['filed']<=d['cut'] and d['accepted'][:10]<=d['cut']
        for t in ['sales','prev_sales']:
            if d['acc'] in fix and norm(d[t])!=None:
                d[t]=D(fix[d['acc']][t+'_thousands'])*1000
        out[k]=dict(comparable(d),filed=d['filed'],url=d['url'])
    return out

def cn_financial(primary):
    out={}
    for d in read('qa/targets_read.csv'):
        r={k:norm(d[k]) for k in ['sales','op','prev_op','prev_sales','net','prev_net']}
        if d['review'] or not r['sales'] or not r['prev_sales'] or (d['code'] in ['600090','600882'] and d['period']=='fy'):
            r={k:None for k in r}
        # Mechanical abstentions in the frozen reader. Keep independent extra readings
        # in the separate sensitivity. No other issuer-specific adjustments.
        if primary and key(d) in {('600562',2016,'fy'),('600422',2016,'fy'),('600846',2016,'fy')}:
            r={k:None for k in r}
        if primary and key(d)==('600971',2020,'fy'):
            r['op']=r['prev_op']=None
        if primary and key(d)==('600276',2020,'fy'):
            r['net']=r['prev_net']=None
        out[key(d)]=dict(r,filed=d['filed'],url='https://pdf.dfcfw.com/pdf/H2_'+d['art']+'_1.pdf')
    return out

def days(start,end):
    if start and end:return (date.fromisoformat(end)-date.fromisoformat(start)).days

def label_status(alert, observed, critical):
    if alert==None:return 'unclassified'
    if observed==None:return 'ungraded'
    if alert==1:return 'tp' if observed else 'fp'
    if critical:return 'severe_miss'
    return 'fn' if observed else 'tn'

def expected(primary=True):
    calls=investigate()
    us=us_prior()
    uf=us_financial(us)
    cf=cn_financial(primary)
    computed={}
    for (c,y),r in calls.items():
        usa=(c,y) in us
        src=uf if usa else cf
        one=src.get((c,y+1,'FY' if usa else 'fy'),{})
        two=src.get((c,y+2,'FY' if usa else 'fy'),{}) if not usa or y<2024 else {}
        quarter=src.get((c,y+1,'Q1' if usa else 'q1'),{})
        assert r['decision']==f'{y}-12-12'
        event=signal(one)
        serious=int(bool(event and one['op']<0<one['prev_op'])) if event!=None else None
        v={'id':c,'year':y,'actual':event,'severe':serious,'delta':delta(one,'margin'),
           'op_failure':failure(one.get('op'),two.get('op')),
           'fcf_failure':failure(cash(one),cash(two)) if usa else None,
           'lead':days(r['decision'],one.get('filed')) if event!=None else None,
           'initial_flag':label_status(r['pressure'],event,serious)}
        for k in metrics:v['out_'+k]=delta(one,k)
        for k in ('sales','prev_sales','op','prev_op','net','prev_net'):v[k]=one.get(k)
        if event!=None:
            v.update(published=one['filed'],outcome=one['url'])
        if v['op_failure']!=None:v.update(second_date=two['filed'],second_url=two['url'])
        if not usa:
            q=[one.get('sales'),one.get('op'),two.get('prev_sales'),two.get('prev_op')]
            v['second_stable']=int(q[:2]==q[2:]) if None not in q else None
        qe=signal(quarter)
        qd=delta(quarter,'margin')
        wait=days(r['decision'],quarter.get('filed')) if qe!=None else None
        v.update(next1_event=qe,wait_days=wait,q1_next_pp=qd,
                 q1_next_margin=quarter['op']*100/quarter['sales'] if qe!=None else None,
                 q1_next_sales=delta(quarter,'sales') if qe!=None else None)
        if qe!=None:v.update(next1_date=quarter['filed'],next1_url=quarter['url'])
        for light,after,raised,improved,retain,stage in [('light','update_proxy','pressure_up','apparent','pressure_release','follow_alarm'),('color','after_q1','escalate','recover','release','staged')]:
            level=r[light]
            state=more=less=None
            if level and qe!=None:
                more=int(level=='Y' and qe and (quarter['op']<0 or quarter['sales']<quarter['prev_sales']))
                less=int(level in ('R','Y') and quarter['op']>0 and qd>=0 and quarter['sales']>=quarter['prev_sales'])
                state='R' if more else 'G' if less else level
            v.update({after:state,raised:more,improved:less,stage:int(level=='R' or more==1) if level else None,retain:int(level!='G' and less!=1) if level else None})
        v['next_light']=calls.get((c,y+1),{}).get('light')
        length=0
        while calls.get((c,y-length),{}).get('pressure')==1:length+=1
        v['run_length']=length if r['light'] else None
        v['repeat_eligible']=int(bool(calls.get((c,y-1),{}).get('light'))) if r['light'] else None
        v['economic_switch']=int(any(r[k]!=None and r[k]!=r['pressure'] for k in ['product_rule','earned','collected']))
        v['disagree']=int(len({norm(i) for i in (r['base'],r['pressure'],r['memory'],r['exchange'],v['release']) if i not in ('',None)})>1)
        if not usa:v.update(first_days=wait if qe else None,full_grid=0)
        else:
            timing=[(us[c,y]['next'+str(t)+'_date'],us[c,y]['next'+str(t)+'_event']) for t in [1,2,3]]
            v['first_days']=min((days(r['decision'],stamp) for stamp,a in timing if a=='1'),default=None)
            v['full_grid']=int(all(a!='' for stamp,a in timing))
        computed[c,y]=v
    return calls,computed

def compare_expectations(calls,computed,save_csv=True):
    if save_csv:write('primary',computed.values())
    for country in ['US','CN']:
        obs=[v for (c,y),v in computed.items() if calls[c,y]['sample']==country]
        print(country,'declines/serious',Counter((v['actual'],v['severe']) for v in obs),'initial',Counter(v['initial_flag'] for v in obs))
        print(country,'quality',Counter(v['op_failure'] for v in obs),'Q1',Counter(v['next1_event'] for v in obs))
    if not Path('ledger.csv').is_file():return
    answer={order(r):r for r in read('ledger.csv')}
    assert len(answer)==963 and set(answer)==set(computed)
    bad=[];compared=Counter()
    for k,obs in computed.items():
        for name,pred in obs.items():
            found=answer[k].get(name)
            if not equal(pred,found):bad.append((*k,name,pred,found))
            else:compared[calls[k]['sample']]+=1
        for name,pred in calls[k].items():
            assert equal(pred,answer[k].get(name)),(k,name,pred,answer[k].get(name))
    print('Grading matches',compared,'issues',len(bad),Counter(x[2] for x in bad))
    for conflict in bad[:25]:print(conflict)
    assert not bad

if __name__=='__main__':
    calls,computed=expected()
    alt=expected(False)[1]
    for r in read('qa/expectations.csv'):
        assert all(equal(alt[order(r)].get(k),v) for k,v in r.items())
    raw={d['art']:d for d in read('qa/targets_read.csv')}
    assert not contrast(raw,read('reported.csv'))
    diff=[{**alt[k], 'pressure':calls[k]['pressure'], 'base':calls[k]['base']} for k in alt if alt[k]['actual']!=computed[k]['actual']]
    assert len(diff)==4
    write('extended_only',diff)
    compare_expectations(calls,computed)
