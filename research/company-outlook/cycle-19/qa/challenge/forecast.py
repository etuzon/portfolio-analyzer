"""Input-only transformation. Run from this directory, with no outcome data."""
import sys
from common import *
if '--index' in sys.argv:documented(read('inputs.psv'),'sources.csv')
sources={x['key']:x for x in read('sources.csv')}
originals={x['key']:x for x in read('inputs.psv')}
gaps={'CRG':'Ticker reused. No in-window annual original located.',
      'GWT':'Code reassigned. Issuer report located without matching independently dated announcement.',
      'LEI':'No full original with a dated release. Concise report insufficient.',
      'CAB':'No verified in-window complete original and date for former code.',
      'SPT':'Ticker search unavailable for historic issuer. No dated annual original recovered.',
      'TSE':'Infrastructure fund is a different entity. Historic issuer posting and date not verified.',
      'ALS':'Code reused. No dated 2008 original recovered.'}
methods=('write','asset','overdue','warranty')
rows=[]
for company in read('roster.csv'):
    code=company['id']
    for y in (2008,2009):
        key=code+str(y)[-2:]
        r=originals.get(key)
        end=period_end(code,y)
        decision=cutoff(end)
        unit=source(code)
        meta=sources.get(key,{})
        if r: assert end<date.fromisoformat(meta['announced'])<=decision
        assert decision>date(2008,9,23)
        delta=change(r) if r else None
        row=dict(key=key,company=company['company'],industry=company['industry'],group='LEI_MAH' if code in ('LEI','MAH') else code,
            input_end=end,cutoff=decision,target_end=period_end(code,y+2),currency=unit[0] if r else None,unit=unit[1] if r else None,
            announced=meta.get('announced'),url=meta.get('url'),gap='' if r else gaps[code],annual_change=delta,
            annual_bridge=bridge(r) if r else None,annual=declines(delta) if r else None)
        for field in methods:
            pair=[money((r or {}).get(k)) for k in (field,'prior_'+field)]
            if pair[0] is not None: assert min(pair)>=0
            row[field]=None if None in pair else int(pair[0]>pair[1])
        row['trade_only']=row['write'] if r and r['scope']=='trade' else None
        row['age_trade_only']=row['overdue'] if code!='NWH' else None
        row['asset_stable']=row['asset'] if key!='AAX09' else None
        row['write_stable']=row['write'] if key not in ('BKN08','BKN09') else None
        rows.append(row)
for row in rows:
    peers=[q['annual'] for q in rows if q['input_end']==row['input_end'] and q['industry']==row['industry'] and q['group']!=row['group'] and q['annual'] is not None]
    row['sector']=None if len(peers)<2 or 2*sum(peers)==len(peers) else int(2*sum(peers)>len(peers))
    row['always']=1
    row['never']=0
assert len(rows)==len({x['key'] for x in rows})==38
write(sys.argv[1],rows)
