"""Later attribution audit. Calendar calls were already examined before this ad bridge."""
from chronology import *
from score import measure
def make():
    d=take('inputs.csv',key)
    s=take('ledger.csv',k3)
    rows=read('broadcast.csv')
    amounts={int(t[0]):t[1:] for t in [line.split() for line in Path('stations.txt').read_text().splitlines()]}
    swings=[]
    out=[];src=groupby_sources()
    for i,r in enumerate(rows):
        w=s['future',*key(r)];q=d[key(r)]
        sa,so,op,base=[D(w['reported_'+k])/1000000 for k in 'sales prev_sales op prev_op'.split()]
        m=base/so;gap=(m-D('.005'))*sa-op
        values=dict(row_id=i,**r,sales_q3=D(q['sales'])/1000000,political_q3='',share_pct='',reading='',ad_source='',ad_filed='',ad_accepted='',input_line='',new_sales=sa,prior_sales=so,new_op=op,prior_op=base,profit_gap=gap,target_political='',prior_political='',delta_ads='',result_line='',contribution_to_cross_pct='',implied_other_at_full='')
        if i in amounts:
            raw,loc,n,o,pos,*ext=amounts[i];ads=D(raw);public=r['filed'];accept=r['accepted'];url=r['url']
            if ext:
                url=ext[0];c=r['cik']
                h,_=archive.history(c,src[c])
                public,accept,acc,f,its=next(x for x in h['8-K','event'] if x[2].replace('-','') in url)
                assert public<r['year']+'-12-12'
            values.update(political_q3=ads,share_pct=100*ads/values['sales_q3'],reading='446 minus 434' if i==11 else 'direct',
                        ad_source=url,ad_filed=public,ad_accepted=accept,input_line=loc)
            if n!='-':
                delta=D(n)-D(o) if o!='-' else D(n)
                values.update(target_political=n if o!='-' else '',prior_political=o if o!='-' else '',delta_ads=delta,result_line=pos,
                              implied_other_at_full=op-base-delta)
                # With all nonpolitical business and its costs held flat, and falling ads,
                # O1=O0 - c * lost ads. Solve the strict half-point threshold against the lower revenue.
                if delta<0:values['contribution_to_cross_pct']=100*(m-D('.005')+D('.005')*so/(-delta))
        if values['political_q3'] and r['year']=='2024':
            earlier,=[t for t in out if t['year']=='2023' and t['cik']==r['cik']]
            reduction=ads-earlier['political_q3']
            assert D(q['prev_sales'])==earlier['sales_q3']*1000000 and reduction>0
            margin=D(q['op'])/D(q['sales'])
            x=values['sales_q3']
            swings.append(dict(name=r['name'],cik=r['cik'],filed=r['filed'],q3_political=ads,prev_political=earlier['political_q3'],q3_sales=x,prior_sales=earlier['sales_q3'],q3_op=D(q['op'])/1000000,reversal=reduction,nonpolitical_change=x-earlier['sales_q3']-reduction,margin_pc=100*margin,contribution_threshold_pc=100*(margin+D('.005')*(x-reduction)/reduction),url=values['ad_source'],prior=earlier['ad_source'],statement=r['url']))
        out.append(values)
    save('stations.csv',out)
    save('swings.csv',swings)
    checks=[]
    for mode in ['all','quantified','explicit','not_disclosed','three_repeat','outside_three']:
        def keep(x):
            repeat=x['name'].startswith(('TEGNA','GRAY TELE','NEXSTAR'))
            return dict(all=True,quantified=bool(x['reading']),explicit=x['reading']=='direct',not_disclosed=not x['reading'],three_repeat=repeat,outside_three=not repeat)[mode]
        a=[r for r in out if keep(r)]
        for b in ['q3own','v6','either','annual','never']:
            checks.append(dict(sample=mode,**measure(a,'off_year',b)))
    save('station_check.csv',checks)
if __name__=='__main__':make()
