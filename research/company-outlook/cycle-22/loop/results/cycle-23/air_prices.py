"""Research only. Extract two named instruments from the earlier checked price sources."""
import csv
from hashlib import sha256
from pathlib import Path
import pyarrow.parquet as pq

here = Path(__file__).resolve().parent
cycles = here.parents[3]
for line in (here/'air-price-inputs.sha256').read_text().splitlines():
    digest, path = line.split('  ')
    assert sha256((here/path).read_bytes()).hexdigest() == digest


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def save(filename, rows):
    with (here/filename).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for row in rows for k in row)), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


dates = [r['date'] for r in read(cycles/'cycle-21/sessions.csv') if '2020-12-12'<r['date']<='2021-12-31']
start, end = dates[0], dates[-1]
assert (start, end) == ('2020-12-14','2021-12-31') and dates == sorted(set(dates))
bars = {s:{} for s in ('HXL','SPR','SPY')}
for n, line in enumerate((cycles/'cycle-19/quotes.sha256').read_text().splitlines()):
    source = cycles/f'cycle-20/.work/prices/{n}.parquet'
    assert sha256(source.read_bytes()).hexdigest()==line.split()[0]
    raw = pq.read_table(source,filters=[('symbol','in',['HXL','SPR']),('date','>=',start),('date','<=',end)])
    for item in raw.to_pylist():
        p = bars[item['symbol']]
        assert item['date'] not in p
        p[item['date']] = item
second = cycles/'cycle-20/.work/sp.parquet'
assert sha256(second.read_bytes()).hexdigest()==read(here/'../../../money/sources.csv')[0]['sha256']
assert pq.read_table(second,columns=['ticker'],filters=[('ticker','in',['HXL','SPR'])]).num_rows==0
for r in read(here/'../../../money/prices.csv'):
    if r['ticker']=='SPY' and start<=r['date']<=end:
        assert r['date'] not in bars['SPY']
        bars['SPY'][r['date']] = {k:float(r[k]) for k in ('open','close','adj_close','volume','dividends','stock_splits')}

summary, actions = [], []
for symbol, p in bars.items():
    row = dict(ticker=symbol,entry=start,exit=end,expected_sessions=len(dates),found_sessions=len(p))
    summary.append(row)
    if sorted(p)!=dates:
        row['status']='no complete dated series'
        continue
    last = None
    jumps = []
    for d in dates:
        bar = p[d]
        assert min(bar[k] for k in ('open','close','adj_close','volume'))>0
        factor = bar['adj_close']/bar['close']
        if last is not None and abs(factor/last-1)>.0002:
            jumps.append(d)
            actions.append(dict(ticker=symbol,date=d,adj_factor_change=factor/last-1,
                                dividend=bar.get('dividends',''),stock_split=bar.get('stock_splits','')))
        last = factor
    if symbol=='SPY':
        assert jumps==[d for d in dates if p[d]['dividends']>0]
        assert all(p[d]['stock_splits'] in (0,1) for d in dates)
    elif symbol=='HXL':
        assert not jumps
    else:
        raise ValueError('Further action evidence required')
    opening = p[start]['open'] * p[start]['adj_close']/p[start]['close']
    growth = p[end]['adj_close']/opening
    row.update(status='complete', adjustment_changes=len(jumps),
               open=p[start]['open'],entry_close=p[start]['close'],entry_adj_close=p[start]['adj_close'],
               entry_volume=p[start]['volume'],adj_open=opening,
               exit_close=p[end]['close'], exit_adj_close=p[end]['adj_close'],exit_volume=p[end]['volume'],
               gross_pct=(growth-1)*100)
    for fee in (10,50):
        c = fee/10000
        row['net_'+str(fee)+'bp_pct'] = (growth*(1-c)/(1+c)-1)*100
assert len(summary)==3
save('air-prices.csv',summary)
save('air-actions.csv',actions)
