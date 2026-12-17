"""Reproduce the exposed Israeli investigation. Run predict.py before comparing later facts."""
from predict import D,read,save,verify,numeric,event,forecast,root
from datetime import date

def margin(x):
    return D(100)*x['op']/x['sales']

def cash(x):
    return x['cfo']-x['tangible']-x['intangible']-x['lease']

def calculate():
    verify('design.sha256')
    verify('freeze.sha256')
    result=[]; errors=[]; deltas=[]
    for x0,p0,y0 in zip(read('input.csv'),read('predictions.csv'),read('outcomes.csv'),strict=True):
        assert x0['key']==p0['key']==y0['key']
        assert x0['units']==p0['units']==y0['units']
        k=x0['key']
        x,y=numeric(x0),numeric(y0)
        p=forecast(x0)
        assert {a:format(v,'.8f') if isinstance(v,D) else str(v) if v is not None else '' for a,v in p.items()}==p0
        assert y['gp']==y['sales']-y['cost'] and y['net']==y['pretax']-y['tax']
        assert all(y['base_'+t]==x[t] for t in ['sales','net','cfo'])
        assert y['base_eps']==x['dil_eps']
        assert y['base_op']==x['op']+(D('.021') if k=='M' else 0)
        a=y['base_sales']; b=y['base_op']; c=y['sales']; d=y['op']
        reported=event(c,d,a,b)
        lead={'M':('2024-03-26','2024-05-21','2025-03-25'),
              'D':('2024-02-26','2024-05-22','2025-02-11'),
              'S':('2024-03-26','2024-05-27','2025-03-25')}[k]
        start,q,stop=map(date.fromisoformat,lead)
        q_sales,q_op,b_sales,b_op=map(D,{'M':['455.962','60.309','524.425','116.836'],
             'D':['450.779','25.990','442.457','14.420'],'S':['1726','67','1713','316']}[k])
        result.append(dict(key=k,units=y0['units'],margin23_original_pp=margin(x),margin23_recast_pp=100*b/a,
           margin24_pp=margin(y),decline_original=event(c,d,a,x['op']),change_pp=100*(d/c-b/a),decline=reported,
           turn=int(b>0>d),op_down=int(d<b),net_down=int(y['net']<x['net']),cfo_change_pct_sales=100*(y['cfo']-x['cfo'])/a,
           cfo_fell_5=int(20*(x['cfo']-y['cfo'])>=a),op_floor_at_actual_sales=c*(b/a-D('.005')),
           loss_hurdle_at_flat_sales=a/200,allowance_pct_prior=100*x['prev_ecl']/x['prev_ar'],allowance_pct=100*x['ecl']/x['ar'],
           cash_23_after_pp=x['cfo']-x['tangible'],cash_24_after_pp=y['cfo']-y['tangible'],
           cash_23_after_pp_intangibles_lease=cash(x),cash_24_after_pp_intangibles_lease=cash(y),
           q1_24_margin_change_pp=100*(q_op/q_sales-b_op/b_sales),q1_warning=event(q_sales,q_op,b_sales,b_op),
           q1_days_from_report=(q-start).days,fy_days_from_report=(stop-start).days,q1_days_from_origin=(q-date(2024,3,31)).days))
        def err(method,target,guess,actual):
            errors.append(dict(key=k,method=method,target=target,units='pp' if target.endswith('_pp') else y0['units'].split()[0]+'/share' if target=='dil_eps' else y0['units'],forecast=guess,actual=actual,error=guess-actual,abs_error=abs(guess-actual)))
        for name,model in [('bridge',p),('repeat_original',x)]:
            for f in ['sales','op','net','dil_eps']:err(name,f,model[f],y[f])
            err(name,'op_margin_pp',margin(model),margin(y))
            err(name,'net_margin_pp',100*model['net']/model['sales'],100*y['net']/y['sales'])
            err(name,'growth_pp',100*(model['sales']/a-1),100*(c/a-1))
        if p['guide_sales'] is not None and k!='D':err('guidance_mid','sales',p['guide_sales'],c)
        def sensitivity(what,f,v,old=None):
            deltas.append(dict(key=k,what=what,quantity=f,before=old,after=v))
        if k=='M':
            assert y['ecl']==x['ecl']+D('2.221')-D('.129')-D('.088')
            assert y['gross90']==D('19.975')+y['ecl']
            for name,guess in [('bridge',p['q1_sales']),('repeat_original',b_sales)]:err(name,'q1_sales',guess,q_sales)
            drivers=[numeric(r) for r in read('drivers.csv')]
            sales=list(map(D,['1162.337','102.489','361.627']))
            gross=list(map(D,['426.881','56.645','102.635']))
            assert sum(sales)==c and sum(gross)==y['gp']
            prior=sum(s*z['gross_profit_2023']/z['revenue_2023'] for s,z in zip(sales,drivers))
            bridge=prior-x['gp']
            rate=y['gp']-prior
            overhead=d-b-bridge-rate
            for label,amt in [('actual_sales_at_old_segment_rates',bridge),('rates_including_mix_and_idle_cost',rate),('below_gross_net_cost_effect',overhead)]:sensitivity('reported_change','op_effect_'+label,amt)
            assert bridge+rate+overhead==d-b
            sensitivity('recast','Q4_2023_op',b-D('258.165'),x['q_op'])
            sensitivity('recast','customer_A_change',D('217.558')-D('358.141'),D('217.558')-D('487.690'))
            for model,z in [('bridge',p),('repeat',x)]:
                fresh=z['op']+b-x['op']
                sensitivity('recast',model+'_op_error',fresh-d,z['op']-d)
                sensitivity('recast',model+'_margin_error_pp',100*fresh/z['sales']-margin(y),margin(z)-margin(y))
                sensitivity('recast',model+'_call',event(z['sales'],fresh,a,b),event(z['sales'],z['op'],a,x['op']))
            gap=(x['op']/a-D('.005'))*p['sales']-p['op']
            contribution=drivers[0]['gross_profit_2023']/drivers[0]['revenue_2023']-D('63.112')/a
            sensitivity('forecast','cost_saving_required',gap)
            sensitivity('forecast','private_sales_required_above_bridge',gap/(contribution-x['op']/a+D('.005')))
            sensitivity('forecast','pure_price_revenue_required',gap/(1-x['op']/a+D('.005')))
            sensitivity('subsequent','sales_ex_partial_period_Focus',c-D('15.420'))
        elif k=='D':
            assert y['ar']==D('271.873')+y['ecl']
            assert y['ecl']==x['ecl']+D('1.339')-y['write']-D('.089')
            assert d+D('9.578')+D('5.344')==D('184.086')
            for f,v,h in zip(['op','net','dil_eps'],['173','106.9','3.815'],['184.086','108.509','3.82'],strict=True):err('management_adjusted_mid',f,D(v),D(h))
            sensitivity('forecast','overdue_loss_share_to_erase_50bp',a/200/12)
        elif k=='S':
            assert y['ecl']==x['ecl']-3-y['write']
            full=p['op']+D('4498')*D('.017')
            sensitivity('forecast','op_if_price_fully_retained',full,p['op'])
            sensitivity('forecast','call_if_price_fully_retained',event(p['sales'],full,a,b),p['bridge'])
            sensitivity('subsequent','margin_change_before_other_pp',100*((d-404)/c-(b-70)/a),100*(d/c-b/a))
    save('results.csv',result)
    save('errors.csv',errors)
    save('sensitivity.csv',deltas)
if __name__=='__main__': calculate()
