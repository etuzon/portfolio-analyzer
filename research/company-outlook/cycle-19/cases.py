from baseline import *
import json
from datetime import date
def make():
    a=read('severe_timing.csv')
    ev=read('filing_index.csv')
    idx=[]; out=[]; rows=[]
    for r,line in zip(a,Path('severe_text.txt').read_text().splitlines(),strict=True):
        cols=line.split('|');assert len(cols)==6
        c,y=key(r)
        z={k:r[k] for k in ('name','cik','year')}
        z['date']=date.fromisoformat(r['filed']).strftime('%d/%m/%Y')
        z['links']=[[p,r[k+'_url']] for p,k in [('Q1','origQ1'),('Q2','origQ2'),('Q3','origQ3'),('FY','current'),('Q1 +1','nextQ1'),('Q2 +1','nextQ2'),('Q3 +1','nextQ3'),('FY +1','targetFY')]]
        if 'AVALON' in r['name']:z['links'].append(['PDF 18','https://www.avalonholdings.com/annualreport032024.pdf#page=18'])
        urls=[v for v in Path('releases.txt').read_text().splitlines() if f"/{int(c)}/" in v];press=accepted=''
        if urls:
            u,=urls
            x,=[w for w in ev if key(w)==key(r) and w['acc'].replace('-','') in u]
            idx.append(x);press=x['date'];accepted=x['accepted']
            z['links'].append(['8-K 99.1',u])
        else:
            x,=[w for w in read('qa/news.csv') if w['cik']==c and w['origin']==y]
            press=x['publication_date'];urls=[x['release']]
            assert press==r['first_target'] and x['filing']==r['first_target_url']
            z['links'].append(['IR',x['release']])
        mark=min(r['first_target'],press or r['first_target'])
        def lead(d):return (date.fromisoformat(mark)-date.fromisoformat(d)).days
        rows.append(dict(cik=c,year=y,name=r['name'],q3=r['filed'],earlier=r['origQ1']=='1' or r['origQ2']=='1',period=r['first_target_period'],filing=r['first_target'],release=press,source_type='8-K 99.1' if accepted else 'issuer',exhibit=urls[0] if urls else '',accepted=accepted,first_located=mark,days=lead(r['filed']),decision_days=lead(y+'-12-12'),annual_days=r['filing_days'],signal=cols[0],result=cols[1],test=cols[2]))
        for j,lang in enumerate(['en','he']):z[lang]=dict(zip(['signal','then','action'],cols[j*3:j*3+3]))
        out.append(z)
    save('releases_index.csv',idx)
    save('causes.csv',rows)
    Path('severe.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
if __name__=='__main__':make()
