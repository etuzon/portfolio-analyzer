"""Reproduce the locked US decision-date vs cash illustration from supplied public observations."""
from prices_fetch import *
from statistics import mean,median
hfpage='https://huggingface.co/datasets/HexQuant/Stocks-Daily-Price/tree/cdc5ccc0a7b34bd0a5969a538ed49939051969e9/data'
ta='https://chartexchange.com/symbol/nasdaq-ta/historical/'
tasec='https://www.sec.gov/Archives/edgar/data/1378453/000137845323000005/ta-20221231.htm'
avid='https://www.sec.gov/Archives/edgar/data/896841/000183988223030181/ex99-1.htm'
ex='https://www.nasdaqtrader.com/TraderNews.aspx?id=ECA2023-645'
def run():
 rows=[]; quotes=read('quotes.csv')
 for r,t in zip([x for x in read('withdrawals.csv')if x['sample']=='US'],tickers,strict=True):
  prices={i['source']:i for i in quotes if key(i)==key(r) and i['ticker']==t}
  s=prices['sa'];h=prices['hf']
  for k in ['entry_o','exit_c']:
   if h[k] and s[k]:assert abs(float(h[k])-float(s[k]))<.005,(t,k)
  if all(x['entry_o']and x['exit_c']for x in (h,s)):
   v=lambda x:float(x['exit_a'])*float(x['entry_c'])/(float(x['entry_o'])*float(x['entry_a']))
   assert abs(v(h)-v(s))<.001,(t,v(h),v(s))
  u=s if s['entry_o']and s['exit_c']else h
  api='https://api.stockanalysis.com/api/symbol/s/'+t+'/history?range=5Y'
  src=api if u==s else hfpage
  div=src;exit_note='market';a=b=None
  if t=='AVID':
   assert float(s['entry_v'])>0 and s['last']=='2023-11-07' and not any(x['symbol']=='AVID'for x in read('adjustments.csv'))
   a=float(s['entry_o']);b=27.05;src=api;div=ex;exit_note='cash_merger_2023-11-07';u=s
  elif t=='CTXS':
   # Independent archive of historical constituents retained the delisted common share.
   z=read('ctxs.csv')
   assert z[0]['date']==s['entry'] and z[-1]['date']==s['exit'] and len(z)==6
   a=float(z[0]['open'])*float(z[0]['adj_close'])/float(z[0]['close']);b=float(z[-1]['adj_close'])
   units=1
   for v in z[1:-1]:
    assert float(v['dividends'])==.37
    units*=1+.37/float(v['close'])
   assert abs(b/a-units*float(z[-1]['close'])/float(z[0]['open']))<1e-7
   src='https://github.com/Johnbrick123/sp500-data/releases/tag/snapshot-2026-12'
   div='https://www.sec.gov/Archives/edgar/data/877890/000087789021000351/ctxs-20210930.htm'
  elif t=='LTHM':
   # Later 2.406 share conversion, verified on 118 matching pre-conversion sessions.
   z=read('lthm.csv')
   assert z[0]['Date']==s['entry'] and z[-1]['Date']==s['exit'] and len(z)==119
   for r0 in z:
    for k in ['Open','High','Low','Close']:
     usd=D(r0['usd_'+k.lower()])
     assert usd==(D('2.406')*D(r0[k])).quantize(D('.01'))
     orig=r0.get('chart_'+k.lower())
     if orig:assert abs(usd-D(orig))<=(0 if k=='Close'else D('.01'))
   a=float(z[0]['usd_open']);b=float(z[-1]['usd_close']);exit_note='merger_scale_reversed'
   src='https://www.kaggle.com/datasets/eren2222/nasdaq-nyse-nyse-a-otc-daily-stock-1962-2024'
   div='https://www.sec.gov/Archives/edgar/data/1977303/000197730324000031/lthm-20240630.htm'
  elif t=='TA':
   a=50.38;b=44.78;src=ta;div=tasec;exit_note='historical_unadjusted'
  elif u['entry_o']and u['exit_c']:
   assert all(float(u[k])>0 for k in ['entry_a','entry_c','entry_v','exit_a','exit_v'])
   a=float(u['entry_o'])*float(u['entry_a'])/float(u['entry_c']);b=float(u['exit_a'])
  else:exit_note='unresolved';src=api
  row=dict(id=r['id'],year=r['year'],name=r['name'],ticker=t,entry_ticker={'ARQ':'ADES','AORT':'CRY'}.get(t,t),
    exit_ticker={'ARQ':'ADES'}.get(t,t),share='A' if t in {'ARTNA','CHTR','SAH','MAR','FOUR','IRWD'} else 'common',
    entry=u['entry'],exit=u['exit'],basis=exit_note,adjusted_open=a,adjusted_close=b,
    gross=100*(b/a-1) if a else None,net=100*(b*.999/(a*1.001)-1)if a else None,actual=r['actual'],severe=r['severe'],price_url=src,div_url=div,filing=r['q3_url'])
  rows.append(row)
 save('returns.csv',rows)
 out=[]
 for axis in ['all','year','actual','omit_name','omit_year']:
  for level in sorted({x[axis.removeprefix('omit_')]for x in rows}if axis!='all'else ['all']):
   z=[x for x in rows if axis=='all'or ((x[axis.removeprefix('omit_')]==level)!=axis.startswith('omit_'))]
   u=[x for x in z if x['net']!=None]
   out.append(dict(axis=axis,level=level,attempts=len(z),n=len(u),wins=sum(x['net']>0 for x in u),mean_net=mean(x['net'] for x in u) if u else None,median_net=median(x['net']for x in u) if u else None,mean_gross=mean(x['gross'] for x in u)if u else None))
 save('returns_summary.csv',out)
if __name__=='__main__':run()
