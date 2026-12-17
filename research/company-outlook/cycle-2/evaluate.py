"""Grade sealed calls against their original peers, retaining every unavailable outcome."""
from collections import Counter
from datetime import date, timedelta
from itertools import groupby
from statistics import median
import sys
from unittest.mock import patch

from evidence import HERE, origin, read
from engine import OUTLOOK_MODEL_VERSION, direction, evaluation_contract, main, report
from forecast import display, entries, predictions, save_rows, verify_seal


def grade(call, inputs, actuals):
    year = int(call['year'])
    keys = [(year, cik) for cik in [call['cik'], *call['peers'].split()]]
    start = origin(year)
    deadline = start + timedelta(days=450)
    sample = dict(year=year, cik=call['cik'], outcome='', actual='', status='', comparison_recast='')
    baselines, observations, reports, changed = [], [], {}, []
    for key in keys:
        _, cik = key
        before = inputs[key]['latest']
        record, data = actuals[key]
        now = data['latest']
        if not now or now.get('revenue_growth_percent') is None or now.get('net_margin_percent') is None:
            sample['status'] = ('target_' if key == keys[0] else 'peer_') + record.get('reason', 'missing_metrics')
            return sample
        assert data['profile']['cik'] == inputs[key]['profile']['cik'] == cik
        assert now['currency'] == before['currency'] == 'USD'
        assert start.isoformat() < now['first_filing_date'] == now['filing_date'] <= deadline.isoformat()
        if now['comparison_fiscal_date'] != before['fiscal_date']:
            sample['status'] = 'mismatched_comparison'
            return sample
        if now['previous_revenue'] != before['revenue']:
            changed.append(cik)
        baselines.append(dict(before, symbol=cik, cik=cik))
        observations.append(now)
        reports[cik] = data
    baseline = dict(target=baselines[0], peers=baselines[1:], evaluation_contract=evaluation_contract())
    prediction = dict(id='research', baseline=baseline, symbol=call['cik'], direction=call['v6'],
                      model_version=OUTLOOK_MODEL_VERSION, horizon_date=deadline.isoformat())
    with (patch.object(main, '_finance_report_payload', lambda symbol, n, cutoff: reports[symbol]),
          patch.object(main, 'local_store') as store):
        store.evaluate_company_report_prediction.side_effect = lambda pk, actual, label, score, msg: (label, score)
        label, score = main._evaluate_prediction(prediction)
    assert direction(observations) == label and score == 100 * (label == call['v6'])
    now = observations[0]
    def delta(field):
        return now[field] - median(p[field] for p in observations[1:])
    sample.update(status='graded', outcome=display(now['fiscal_date']), actual=label,
                  first_filed=display(now['first_filing_date']), comparison_recast=' '.join(changed),
                  cohort_filed=' '.join(display(r['filing_date']) for r in observations),
                  growth_pp=delta('revenue_growth_percent'), margin_pp=delta('net_margin_percent'))
    return sample


def evaluate(group):
    if group == 'forward':
        raise ValueError('use followup.py only after the new filings are published')
    verify_seal(group)
    inputs = {(r['year'], r['cik']): report(r) for r in read(HERE / f'{group}-baseline.jsonl.gz')}
    actuals = {(r['year'], r['cik']): (r, report(r)) for r in read(HERE / f'{group}-actual.jsonl.gz')}
    frozen = {(r['year'], r['cik']): r for r in predictions(group)}
    seen = set()
    prior = {(r['cik'], r['outcome_end']) for r in entries('../graded-cases.csv')}
    results, batches = [], []
    for batch, attempts in groupby(entries(f'{group}-attempts.csv'), lambda t: t['batch']):
        attempts = list(attempts)
        assert len(attempts) <= 10
        counts, confidence = Counter(), Counter()
        n = 0
        for r in attempts:
            if r['reason'] != 'forecast':
                continue
            n += 1
            call = frozen[r['year'], r['cik']]
            result = grade(call, inputs, actuals)
            results.append(result)
            if result['actual']:
                key = r['cik'], result['outcome']
                assert key not in seen and key not in prior
                seen.add(key)
                counts[call['v6'], result['actual']] += 1
                confidence[call['confidence'], call['v6'] == result['actual']] += 1
        graded = sum(counts.values())
        hits = sum(v for (p, a), v in counts.items() if p == a)
        batches.append(dict(batch=batch, phase=group, sic=attempts[0]['sic'], attempts=len(attempts),
                            forecasts=n, graded=graded, ungraded=n-graded, pending=0,
                            v6_accuracy=hits/graded if graded else None,
                            v6_predicted_actual=' '.join(f'{p}/{a}={v}' for (p,a),v in sorted(counts.items())),
                            coverage_hits=' '.join(f'{k}/{ok}={v}' for (k,ok),v in sorted(confidence.items()))))
    assert len(results) == len(frozen)
    save_rows(f'{group}-grades.csv', results)
    save_rows(f'{group}-batches.csv', batches)
    print(group, Counter(r['status'] for r in results))


if __name__ == '__main__':
    evaluate(sys.argv[1])
