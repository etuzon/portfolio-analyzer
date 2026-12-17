"""QA arithmetic for the retrospective analyst case checks and original document dates."""
from audit import *
from statistics import mean

def dates():
    locked(['before.sha256'],HERE)
    active={name:datetime.fromisoformat((HERE/(name+'.utc')).read_text().strip()) for name in ('selection','turbine','warnings')}
    roster=index(load('sample',HERE),'id')
    for name in ['input_sources','output_sources']:
        rows=index(load(name,HERE),'id')
        for (identifier,),r in rows.items():
            when=datetime.fromisoformat(r['retrieved_utc'])
            if identifier=='Nwrong':
                assert roster['N',]['use']=='0' and when<active['warnings']
                continue
            project=identifier[0] in 'FGXW'
            start=active['turbine' if project else 'selection']
            decision=date(2008 if project else 2010,12,12)
            doc=date(2008,5,31) if identifier=='We' else datetime.strptime(r['document_date'],'%d/%m/%Y').date()
            assert when>start and len(r['sha256'])==64
            if name=='input_sources':assert when<active['warnings'] and doc<decision
            else:assert when>active['warnings'] and doc>decision
        print(name,len(rows),'retrieval checks including disclosed withdrawal if applicable')
    archive=load('finance/cancels')
    for s,r in zip(load('filings',HERE),archive,strict=True):
        check(r,issuer=s['issuer'],year=s['year'],filed=s['filed'])
        assert s['filed']==s['accepted_ET'][:10] and s['filed']<=s['year']+'-12-12'
        assert s['index'] in (r['index'],'https://data.sec.gov/submissions/CIK0001562476.json')

def main():
    dates()
    sources=index(load('finance/sources')+load('finance/cases'),'id')
    results=index(load('finance/guidance_check'),'year')
    assert len(results)==5
    for m in load('finance/guidance'):
        year=m['year']
        initial,update,final=[sources[m[k],]['published'] for k in ('first','q3','fy')]
        assert year+'-01-01'<initial<year+'-04-01'<year+'-09-30'<update<=year+'-12-12'<year+'-12-31'<final
        lo,hi,a,b,ytd,actual,last=[D(m[k]) for k in 'low high low_q high_q reported9 reported reported4'.split()]
        difference=actual-ytd-last
        assert abs(difference)<=1
        half=(b+a)/2
        check(results[year,],first=initial,update=update,final=final,q4_low=a-ytd,q4_high=b-ytd,q4=last,rounding_gap=difference,
           first_inside=lo<=actual<=hi,latest_inside=a<=actual<=b,q4_inside=a<=last+ytd<=b,
           first_mid_error=abs(lo+hi-2*actual)/2,latest_mid_error=abs(half-actual),q4_mid_error=abs(half-ytd-last))
    print('Adjusted EBIT guidance',len(results),'years. In range counts and MAE in USD millions',
          [(sum(int(r[t+'_inside']) for r in results.values()),mean(float(r[t+'_mid_error']) for r in results.values())) for t in ['first','latest','q4']])
    # Separate checks keyed by case and order of the numerical bridge in the source notes.
    percent=lambda a,b:100*(a-b)/b
    pp=lambda x,a,y,b:100*(x*b-y*a)/(a*b)
    receipt=defaultdict(list)
    for r in load('finance/bridges'):
        assert all((v,) in sources for v in r['ids'].split())
        receipt[r['case']].append(r)
    z=[(5162.2-12561.6)-(-7003.8-485.7+226.1),5162.2-12561.6,-2511+2034.9+28.5]
    for remaining,capex in [(6110.1-(1449.4+221),345.5),(1020-(1713.1+380.7),115.7)]:z.extend([remaining,remaining-capex])
    z.extend([3020+1424.7,percent(3596,3848),3.38*(1203-3240),1.203*(3281-3380)])
    i=[2142,1693-2710,percent(393,682),percent(4683,4499),1595+(125-10),1468-(122-17),
       percent(1468,1710),percent(1468,1595),873,873,pp(660,7153,775,6841),pp(873,7153,873,6841)]
    t=[pp(5324,39001,4330,40007),percent(50007,45999),pp(4990,48751,7489,49367),
       119.721-48.751-30.347,(188.104-49.367-39.001-50.007)*.88,percent(158614,188104),2730/(188.104-158.614),
       pp(1752,158614,25883,188104),1.752-25.883,-2.756+.7]
    end=date.fromisoformat(sources['T07Q3',]['published'])
    for first in ('T06','T06Y','T07Q1','T07'):
        t.append((end-date.fromisoformat(sources[first,]['published'])).days)
    t.append(2.867+1.133)
    for firm,amounts in [('ZIM',z),('ICL',i),('Tefron',t),('Lipman',[percent(235.4,180.6)]),('Partner',[percent(3592,4248),percent(742,1287)])]:
        for r,c in zip(receipt[firm],amounts,strict=True):check(r,value=round(c,6))
    print('Bridges',sum(map(len,receipt.values())),SEEN)
if __name__=='__main__':main()
