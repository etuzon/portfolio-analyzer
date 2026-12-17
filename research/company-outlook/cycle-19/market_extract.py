"""Optional reconstruction with DuckDB and lxml from raw market feeds. No app imports."""
from prices_fetch import *
from datetime import date, timedelta
import duckdb,json,lxml.html
from decimal import Decimal as D
def getdate(s):
    return datetime.datetime.strptime(s,'%b %d, %Y').date().isoformat()
def first(d,n):
    d=date.fromisoformat(d)+timedelta(days=n)
    while d.weekday()>4:d+=timedelta(days=n)
    return d.isoformat()
def extract():
    keys={int(r['id']):r for r in read('collections.csv') if r['wrate']=='1'}
    assert set(keys)==set(tickers)
    rows=[];cash=[]
    db=duckdb.connect(':memory:')
    db.sql('create table market as select * from ".scratch/q*.parquet" where symbol in ('+','.join("'"+v+"'" for v in set(tickers.values()))+')')
    for i,t in tickers.items():
        r=keys[i];start=first(r['filed'],1);end=first(str(int(r['year'])+2)+'-01-01',-1)
        f=base/(t+'5Y')
        quotes={q['t']:q for q in json.load(f.open())['data'] if start<=q['t']<=end}
        ref=db.execute("select date,open,close,adj_close,volume from market where symbol=? and date between ? and ? order by date",[t,start,end]).fetchall()
        book={u:(o,c,a,v) for u,o,c,a,v in ref}
        def raw(k,j):
            return round(book[k][j],4) if k in book else ''
        def source(k,j):return quotes.get(k,{}).get(j,'')
        # if no distributions in XBRL check independently that close/adjusted stays proportional throughout
        ratios=[a/c for _,_,c,a,_ in ref if c>0 and a]
        changes=[str(b[0]) for a,b in zip(ref,ref[1:]) if abs(b[3]/b[2]-a[3]/a[2])>.00005]
        rd=lxml.html.parse(str(base/(t+'div')))
        for z in rd.xpath('//tr'):
            row=[x.text_content() for x in z.findall('td')]
            if not row:continue
            d=getdate(row[0])
            if start<d<=end:cash.append(dict(id=i,symbol=t,ex=d,amount=row[1].strip('$'),pay=getdate(row[-1]),source=f'https://stockanalysis.com/stocks/{t.lower()}/dividend/'))
        rows.append(dict(id=i,ticker=t,filed=r['filed'],start=start,end=end,sa_open=source(start,'o'),sa_close=source(end,'c'),sa_volume=source(start,'v'),sa_exit_volume=source(end,'v'),
            hf_open=raw(start,0),hf_close=raw(end,1),hf_volume=raw(start,3),hf_exit_volume=raw(end,3),hf_days=len(ref),sa_days=len(quotes),
            hf_ex_dates=' '.join(changes),hf_adjustment_range=max(ratios)-min(ratios) if ratios else '',sa_ratio_range=max(q['a']/q['c'] for q in quotes.values())-min(q['a']/q['c'] for q in quotes.values()) if quotes else '',
            source=f'https://api.stockanalysis.com/api/symbol/s/{t}/history?range=5Y'))
    save('prices.csv',rows)
    save('cash.csv',cash)
if __name__=='__main__':extract()
