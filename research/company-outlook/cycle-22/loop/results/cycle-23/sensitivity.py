"""Post-replay uncertainty and descriptive shareholder consequences. No rule selection."""
import csv
import math
from hashlib import sha256
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
for line in (HERE / 'sensitivity-inputs.sha256').read_text().splitlines():
    digest, path = line.split('  ')
    assert sha256((HERE / path).read_bytes()).hexdigest() == digest


def read(name):
    with (HERE / name).open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    data = {(r['id'], r['year']): r for r in rows}
    assert len(data) == len(rows)
    return data


def publish(name, rows):
    with (HERE / name).open('w', newline='') as f:
        writer = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def wilson_pct(c, n):
    z = 1.959963984540054
    center = (c + z*z/2) / (n + z*z)
    half = z * math.sqrt(c * (n-c) / n + z*z/4) / (n + z*z)
    return 100*(center-half), 100*(center+half)


def resample(rows, diff):
    # Groups and origins are crossed. Pair comparisons before resampling.
    groups = sorted({r['group'] for r in rows})
    years = sorted({r['year'] for r in rows})
    g, y = len(groups), len(years)
    cells = np.zeros((g, y, 2))
    for r, d in zip(rows, diff, strict=True):
        cells[groups.index(r['group']), years.index(r['year'])] += [1, d]
    rng = np.random.default_rng(2212)
    w = rng.multinomial(g, [1/g]*g, size=5000)[:, :, None]
    w = w * rng.multinomial(y, [1/y]*y, size=5000)[:, None, :]
    sums = w.reshape(5000, -1) @ cells.reshape(-1, 2)
    valid = sums[sums[:, 0] > 0]
    lows, highs = np.quantile(valid[:, 1] / valid[:, 0], [.025, .975])
    out = dict(groups=g, years=y, draws=len(valid), paired_mean_pp=float(np.mean(diff)),
               paired_low_pp=lows, paired_high_pp=highs)
    for axis, field in ((1, 'group'), (0, 'year')):
        omitted = cells.sum(axis=(0, 1)) - cells.sum(axis=axis)
        assert np.all(omitted[:, 0] > 0)
        means = omitted[:, 1] / omitted[:, 0]
        out['omit_' + field + '_min'] = means.min()
        out['omit_' + field + '_max'] = means.max()
    return out


ann, times = read('annotation.csv'), read('timing.csv')
rows = []
for key, a in ann.items():
    if a['unavailable']:
        continue
    t = times[key]
    assert all(a[k] == t[k] for k in set(a).intersection(t))
    assert a['label_base_drop'] == t['base_fall']
    rows.append(a | t)
assert len(rows) == 404
names = {'boundary': 'Q4 Replacement Boundary* v1', 'nine': 'Nine-month margin',
         'repeat_q4': 'Repeat prior Q4 (never tag)', 'always': 'Always tag'}
replay, money = [], []
for key, name in names.items():
    correct = np.array([int(r[key] == r['label_base_drop']) for r in rows])
    ref = np.array([int(r['nine'] == r['label_base_drop']) for r in rows])
    missed = [r for r in rows if r[key]=='0' and r['label_base_drop']=='1']
    cl, ch = wilson_pct(int(correct.sum()), len(rows))
    replay.append(dict(method=name, comparator=names['nine'], n=len(rows), correct=correct.sum(),
                       accuracy=100*correct.mean(), wilson_low_pct=cl, wilson_high_pct=ch,
                       wins=sum(correct>ref), losses=sum(correct<ref), misses=len(missed),
                       missed_with_negative_q4_margin_effect=sum(int(r['negative_margin_component']) for r in missed),
                       **resample(rows, 100*(correct-ref))))
    if key not in ('boundary', 'nine'):
        continue
    for flag in ('1', '0'):
        pool = [r for r in rows if r[key]==flag]
        for extended in (False, True):
            priced = [r for r in pool if r['hold'] and r['spy'] and
                      (r['coverage']=='original' or (extended and r['coverage']=='added'))]
            missing = len(pool)-len(priced)
            for bp, suffix in ((10, ''), (50, '_50')):
                stock, passive = (np.asarray([float(r[k+suffix]) for r in priced]) for k in ('hold','spy'))
                delta = stock-passive
                money.append(dict(method=name, tag=flag, sample='extended' if extended else 'original',
                    bp_each_side=bp, n=len(pool), priced=len(priced), missing=missing,
                    added=sum(r['coverage']=='added' for r in priced),
                    actual=sum(int(r['actual']) for r in priced), serious=sum(int(r['severe']) for r in priced),
                    stock_pct=stock.mean(), median_pct=np.median(stock), cash_pct=0, spy_pct=passive.mean(),
                    beat_cash=(stock>0).sum(), beat_spy=(delta>0).sum(),
                    foregone_gains_usd=stock[stock>0].sum()/100, avoided_losses_usd=-stock[stock<0].sum()/100,
                    missing_excess_for_tie_pp=-delta.sum()/missing if missing else '', **resample(priced,delta)))
publish('sensitivity.csv',replay)
publish('annotation-returns.csv',money)
