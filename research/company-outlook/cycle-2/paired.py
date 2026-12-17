"""Human-readable historical join and benchmark checks for restricted samples."""
from forecast import entries, predictions, save_rows
from metrics import combine, paired, intervals


def key(row):
    return row['year'], row['cik']


def build():
    comparisons, details = [], []
    for group in ('early', 'final'):
        raw = {key(r):r for r in entries(f'{group}-grades.csv')}
        stress = {key(r):r['stress'] for r in entries(f'{group}-interest.csv')}
        unfiltered = {key(r) for r in entries(f'{group}-attempts.csv') if r['unfiltered_scored']=='1'}
        for r in predictions(group):
            grade = raw[key(r)]
            comparisons.append(dict(sample=group, as_of=r['as_of'], issuer=r['name'], cik=r['cik'], sic=r['sic'],
                                    peer_ciks=r['peers'], fiscal=r['fiscal'], score=r['score'], v6=r['v6'],
                                    margin=r['margin'], cash=r['cash'], neutral=r['neutral'], persistence=r['persistence'],
                                    status=grade['status'], next_end=grade['outcome'], actual=grade['actual'],
                                    growth_pp=grade['growth_pp'], margin_pp=grade['margin_pp'],
                                    nearest_already_complete=key(r) in unfiltered))
        rows = list(combine(group))
        subsets = [('peer interest', 'service', [r for r in rows if r['service']]),
                   ('target interest', 'stress', [dict(r,stress=stress[key(r)]) for r in rows if key(r) in stress]),
                   ('nearest peers complete', 'margin', [r for r in rows if key(r) in unfiltered]),
                   ('added coverage', 'margin', [r for r in rows if key(r) not in unfiltered])]
        for name, alternative, sample in subsets:
            for model in ('v6', alternative, 'neutral', 'persistence'):
                data = dict(sample=group, subset=name, model=model, n=len(sample))
                if sample:
                    data.update(paired(sample, model), **intervals(sample, model))
                details.append(data)
                print(group, name, model, len(sample), data.get('hits'))
    save_rows('paired-subsets.csv', details)
    save_rows('historical-comparisons.csv', comparisons)


if __name__ == '__main__':
    build()
