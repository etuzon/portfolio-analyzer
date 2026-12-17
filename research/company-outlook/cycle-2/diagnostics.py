"""Post-grade coverage, roster survival, recast and missing-outcome checks."""
from collections import Counter
import csv
from evidence import HERE, read, source_list
from forecast import check_hashes, entries, predictions, save_rows, verify_seal
from metrics import combine

def key(row):
    return row['year'], row['cik']


def count_sample(group, attempts, forecast, grades, name):
    calls = [forecast[key(r)] for r in attempts if key(r) in forecast]
    available = [grades[key(r)] for r in calls if key(r) in grades]
    q = dict(group=group, subset=name, attempts=len(attempts),
             unfiltered_scored=sum(r.get('unfiltered_scored')=='1' for r in attempts),
             forecasts=len(calls), graded=len(available), ungraded=len(calls)-len(available),
             issuers=len({r['cik'] for r in available}), industries=len({r['sic'] for r in available}))
    if available:
        q.update(v6_hits=sum(r['v6']==r['actual'] for r in available),
                 margin_hits=sum(r['margin']==r['actual'] for r in available))
        # Only unresolved pairs that disagree can change the numerator of the paired gain.
        unknown = sum(r['margin'] != r['v6'] for r in calls if key(r) not in grades)
        gain = q['margin_hits'] - q['v6_hits']
        q.update(unknown_disagreements=unknown, worst_gain=(gain-unknown)/len(calls),
                 best_gain=(gain+unknown)/len(calls))
    return q


def run():
    check_hashes('interest.sha256')
    roster = {r['cik'] for r in entries('forward-attempts.csv')}
    samples, exclusions, stress, all_trials, all_grades, all_calls = [], [], [], [], {}, {}
    for group in ('early','final','forward'):
        verify_seal(group)
        trials = list(entries(group + '-attempts.csv'))
        calls = {key(r):r for r in predictions(group)}
        valid = {key(r):r for r in combine(group)} if group != 'forward' else {}
        assert not set(valid).intersection(all_grades)
        counts = Counter(r['reason'] for r in trials)
        print(group, counts)
        for reason, n in counts.items():
            exclusions.append(dict(group=group, stage='input', reason=reason, n=n))
        samples.append(count_sample(group, trials, calls, valid, 'all'))
        if group == 'forward':
            continue
        all_trials.extend(trials)
        all_grades.update(valid)
        all_calls.update(calls)
        for status, n in Counter(r['status'] for r in entries(group+'-grades.csv')).items():
            exclusions.append(dict(group=group, stage='outcome', reason=status, n=n))
        for present in [True, False]:
            subset = [r for r in trials if (r['cik'] in roster) == present]
            samples.append(count_sample(group, subset, calls, valid, '2026 roster' if present else 'absent'))
        for same in [True, False]:
            subset = [r for r in trials if (r.get('unfiltered_scored')=='1')==same]
            samples.append(count_sample(group, subset, calls, valid, 'original nearest' if same else 'other attempts'))
        tested = [dict(r, actual=valid[key(r)]['actual']) for r in entries(group+'-interest.csv') if key(r) in valid]
        stress.append(dict(group=group, available=len(tested), below_one=sum(float(r['cover'])<1 for r in tested),
                           changed=sum(r['stress']!=r['v6'] for r in tested),
                           v6_hits=sum(r['v6']==r['actual'] for r in tested),
                           stress_hits=sum(r['stress']==r['actual'] for r in tested)))
    assert len({(r['cik'],r['outcome']) for r in all_grades.values()}) == len(all_grades)
    samples.append(count_sample('historical', all_trials, all_calls, all_grades, 'all'))
    for row in samples:
        print(row)
    print(stress)
    save_rows('coverage.csv', samples)
    save_rows('exclusions.csv', exclusions)
    save_rows('interest-results.csv', stress)


if __name__ == '__main__':
    run()
