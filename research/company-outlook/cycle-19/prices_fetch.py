from baseline import *
import subprocess,time,datetime
tickers=dict(zip([2,4,6,8,11,12,15,16,17,18,22,23,24,25,26,27,30,32,34,36,37,41,45],
                 'GTN PLPC PLPC SXT ACCS FCN FCN FCN TWI PRFT IPGP IPGP AMN CPAY CPAY FSLR EXLS EXLS WCN TRU MGNI GOLF MRVI'.split(),strict=True))
base=Path('.scratch/prices')
if __name__=='__main__':
    base.mkdir(exist_ok=True,parents=True)
    done=[]
    for t in sorted(set(tickers.values())|{'ISDR','FLT','SPY'}):
        for p,url in [('5Y',f'https://api.stockanalysis.com/api/symbol/{"e" if t=="SPY" else "s"}/{t}/history?range=5Y'),
                 ('div',f'https://stockanalysis.com/stocks/{t.lower()}/dividend/')]:
            if t=='SPY' and p=='div':continue
            f=base/(t+p)
            x=subprocess.run(['curl','-sSL','--max-time','14','-w','%{http_code}','-o',str(f),url],capture_output=True)
            done.append(dict(ticker=t,series=p,url=url,utc=datetime.datetime.now(datetime.UTC).isoformat(),status=x.stdout.decode(),size=f.stat().st_size if f.exists() else 0,digest=sha(f) if f.exists() else ''))
            save('price_sources.csv',done)
            time.sleep(.4)
