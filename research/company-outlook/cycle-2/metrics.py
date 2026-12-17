"""Paired metrics. Rates are fractions in the CSVs, not percent or probabilities."""
from collections import Counter, defaultdict
import sys

import numpy as np

from forecast import LABOR, VARIANTS, entries, predictions, save_rows, verify_seal

LABELS = ['positive', 'neutral', 'negative']


def summarize(rows, model):
    pairs = Counter((r[model], r['actual']) for r in rows)
    stats = {'n': len(rows), 'hits': sum(pairs[k, k] for k in LABELS)}
    stats['accuracy'] = stats['hits'] / len(rows)
    f1, recalls = [], []
    for k in LABELS:
        actual = sum(pairs[p, k] for p in LABELS)
        predicted = sum(pairs[k, a] for a in LABELS)
        tp = pairs[k, k]
        stats[k + '_actual'] = actual
        stats[k + '_fp'] = predicted - tp
        stats[k + '_fn'] = actual - tp
        if actual:
            recalls.append(tp / actual)
            f1.append(2 * tp / (actual + predicted))
        for a in LABELS:
            stats[k + '_as_' + a] = pairs[a, k]
    stats.update(balanced_accuracy=sum(recalls)/3 if len(recalls) == 3 else None,
                 macro_f1=sum(f1)/3 if len(f1) == 3 else None,
                 reversals=pairs['positive','negative'] + pairs['negative','positive'])
    stats['reversal_rate'] = stats['reversals']/len(rows)
    return stats


def intervals(rows, model):
    estimates = {}
    for dimension in ['cik', 'sic', 'year']:
        cells = defaultdict(lambda: [0, 0, 0])
        for row in rows:
            cell = cells[row[dimension]]
            cell[0] += 1
            cell[1] += row[model] == row['actual']
            cell[2] += row['v6'] == row['actual']
        n = len(cells)
        estimates[dimension + '_clusters'] = n
        if n <= 1:
            continue
        totals = np.array([cells[k] for k in sorted(cells)], dtype=np.int64)
        rng = np.random.default_rng(1102)
        draws = rng.integers(0, n, (5000, n))
        size, hits, v6 = totals[draws].sum(axis=1).T
        for quantity, values in [('accuracy', hits/size), ('gain', (hits-v6)/size)]:
            lo, hi = np.quantile(values, [.025, .975])
            estimates[dimension + '_' + quantity + '_low'] = float(lo)
            estimates[dimension + '_' + quantity + '_high'] = float(hi)
    return estimates


def subsets(rows):
    for dim in ['year','sic','labor','sector_type','changed_comparison','confidence','roster_2026']:
        groups = defaultdict(list)
        for row in rows:
            if dim in row:
                groups[row[dim]].append(row)
        for key in sorted(groups):
            yield dim, key, groups[key]


def paired(rows, model):
    use = [r for r in rows if r[model]]
    if not use:
        return {}
    s = summarize(use, model)
    base = summarize(use, 'v6')
    s.update(v6_hits=base['hits'], v6_accuracy=base['accuracy'], gain=s['accuracy']-base['accuracy'],
             changed=sum(r[model] != r['v6'] for r in use),
             corrected=sum(r[model] == r['actual'] != r['v6'] for r in use),
             spoiled=sum(r['v6'] == r['actual'] != r[model] for r in use))
    return s


def combine(group):
    verify_seal(group)
    results = {(r['year'],r['cik']):r for r in entries(f'{group}-grades.csv')}
    calls = list(predictions(group))
    assert len(results) == len(calls)
    for call in calls:
        r = results[call['year'], call['cik']]
        if r['status'] == 'graded':
            assert r['actual'] in LABELS and all(call[k] in LABELS for k in VARIANTS if k != 'service')
            yield dict(**call, actual=r['actual'], outcome=r['outcome'],
                       labor='slack' if LABOR[int(r['year'])] >= 5 else 'tighter',
                       changed_comparison='yes' if r['comparison_recast'] else 'no',
                       sector_type='SIC 10-39' if 10 <= int(call['sic'][:2]) <= 39 else 'other')


def score(group):
    rows = list(combine(group))
    allstats, bygroup = [], []
    for model in VARIANTS:
        stats = paired(rows, model)
        if stats:
            allstats.append(dict(model=model, **stats, **intervals([r for r in rows if r[model]], model)))
    for dim, key, subset in subsets(rows):
        for model in VARIANTS:
            stats = paired(subset, model)
            if stats:
                bygroup.append(dict(dimension=dim, value=key, model=model, **stats))
    save_rows(f'{group}-metrics.csv', allstats)
    save_rows(f'{group}-subgroups.csv', bygroup)
    s = {row['model']: row for row in allstats}
    a, b = s['margin'], s['v6']
    cells = [r for r in bygroup if r['model']=='margin' and r['dimension'] in ('year','sic') and r['n'] >= 30]
    limits = dict(same_coverage=a['n']==b['n'], gain=a['gain'] >= .03-1e-12,
                  issuer_lower=a.get('cik_gain_low', 0) > 0,
                  beat_neutral=a['hits'] > s['neutral']['hits'],
                  beat_persistence=a['hits'] > s['persistence']['hits'],
                  reversals=a['reversals'] <= b['reversals'],
                  years_and_industries=bool(cells) and all(r['gain'] >= -.05-1e-12 for r in cells))
    for key in ['balanced_accuracy','macro_f1']:
        limits[key] = a[key] is not None and a[key] >= b[key] - .01-1e-12
    save_rows(f'{group}-limits.csv', [dict(**limits, all_pass=all(limits.values()))])
    for row in allstats:
        print(group, row['model'], row['n'], row['hits'], round(row['accuracy']*100, 2))
    print('Limits', limits)


if __name__ == '__main__':
    score(sys.argv[1])
