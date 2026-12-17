"""Authenticated report-check journeys against isolated forecasts and report evidence."""

from collections import Counter
from threading import Event
import time

from fastapi.testclient import TestClient

from isolated_runtime import require_pytest_runtime

require_pytest_runtime()

from app import local_portfolio, main
from app.outlook_scoring import OUTLOOK_MODEL_VERSION, evaluation_contract
from test_portfolio_ai_research_integration import login
from test_scheduling import schedule_environment

CHECKS = '/api/company-outlook/report-checks'
SCHEDULE = CHECKS + '/schedule'


def save_forecast(store, symbol, *, horizon='2026-06-01', **overrides):
    return store.save_company_report_prediction({
        'symbol': symbol,
        'model_version': OUTLOOK_MODEL_VERSION,
        'score': 72,
        'score_status': 'scored',
        'direction': 'positive',
        'confidence': 'High',
        'horizon_date': horizon,
        'baseline': {
            'model_version': OUTLOOK_MODEL_VERSION,
            'target': {'symbol': symbol, 'fiscal_date': '2024-12-31', 'filing_date': '2025-02-01'},
            'peers': [
                {'symbol': 'QAP1', 'fiscal_date': '2024-12-31', 'filing_date': '2025-02-02'},
                {'symbol': 'QAP2', 'fiscal_date': '2024-12-31', 'filing_date': '2025-02-03'},
            ],
            'evaluation_contract': evaluation_contract(),
            'validation_evidence': {'mode': 'prospective', 'as_of_date': '2025-06-01'},
        },
        **overrides,
    })


def reads(client, path=CHECKS):
    response = client.get(path)
    assert response.status_code == 200, response.text
    return response.json()


def terminal(client, expected=None):
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        run = reads(client)['run']
        if run and run['status'] not in {'queued', 'running'}:
            if expected:
                assert run['status'] == expected, run
            return run
        time.sleep(0.025)
    raise AssertionError('Report check did not reach terminal status')


def accounts_fixture(monkeypatch):
    calls = Counter()
    missing_peers = {'QAINCOMPLETE'}

    def evidence(symbol, _, cutoff):
        calls[symbol, cutoff] += 1
        if symbol == 'QADOWN':
            raise RuntimeError('PRIVATE synthetic provider text must remain internal')
        baseline = {'fiscal_date': '2024-12-31', 'filing_date': '2025-02-01'}
        outcome = {
            'fiscal_date': '2025-12-31',
            'filing_date': '2026-02-02',
            'revenue_growth_percent': 8 if symbol.startswith('QAP') else 11,
            'net_margin_percent': 9 if symbol.startswith('QAP') else 12,
        }
        reports = []
        if symbol != 'QANONE' and outcome['filing_date'] <= cutoff:
            reports.append(outcome)
        if symbol in missing_peers and reports:
            reports[0] = {**outcome, 'net_margin_percent': None}
        return {'reports': [*reports, baseline], 'provider_status': {'synthetic': 'ok'}}

    monkeypatch.setattr(main, '_finance_report_payload', evidence)
    return calls


def test_all_companies_are_checked_with_distinct_frozen_cutoffs_and_safe_partial_status(schedule_environment, monkeypatch):
    client, auth, session, _ = schedule_environment
    headers = {'X-CSRF-Token': session['csrf_token']}
    store = main.local_store
    monkeypatch.setattr(local_portfolio, '_now', lambda: '2025-06-01T12:00:00Z')
    positive = save_forecast(store, 'QAUP')
    narrow = save_forecast(store, 'QAUP', horizon='2026-01-31')
    unavailable = save_forecast(store, 'QADOWN')
    no_report = save_forecast(store, 'QANONE')
    incomplete = save_forecast(store, 'QAINCOMPLETE')
    completed = save_forecast(store, 'QADONE', actual_direction='positive', accuracy_score=100)
    other = save_forecast(store, 'QAINACTIVE', actual_direction='inconclusive', actual={})
    monkeypatch.setattr(local_portfolio, '_now', lambda: '2026-04-01T12:00:00Z')
    calls = accounts_fixture(monkeypatch)

    assert TestClient(main.app).get(CHECKS).status_code == 401
    viewer, viewer_headers = login(auth, role='Viewer', suffix='reports-viewer')
    assert not reads(viewer)['schedule']['enabled']
    assert viewer.post(CHECKS, headers=viewer_headers).status_code == 403
    assert viewer.put(SCHEDULE, headers=viewer_headers, json={'enabled': True}).status_code == 403
    assert client.post(CHECKS).status_code == 403
    operator, operator_headers = login(auth, role='Operator', suffix='reports-operator')
    accepted = operator.post(CHECKS, headers=operator_headers)
    assert accepted.status_code == 202, accepted.text
    run = terminal(client, 'partial')
    assert run['trigger'] == 'manual'
    assert (run['total'], run['checked'], run['evaluated'], run['pending'], run['inconclusive'], run['failed'], run['alerts']) == (5, 5, 1, 2, 1, 1, 0), run
    assert run['failed_symbols'] == ['QADOWN'] and 'PRIVATE' not in str(run)
    checked = {item['id']: item for item in reads(client, '/api/company-outlook/predictions')['items']}
    assert checked[positive['id']]['accuracy_score'] == 100
    assert checked[positive['id']]['actual']['filing_date'] == '2026-02-02'
    assert checked[narrow['id']]['actual_direction'] == 'pending'
    assert checked[no_report['id']]['evaluation'] == 'No newer annual report is available yet.'
    assert checked[incomplete['id']]['actual_direction'] == 'inconclusive'
    assert checked[incomplete['id']]['actual']['retryable'] is True
    assert checked[incomplete['id']]['accuracy_score'] is None
    assert checked[unavailable['id']] == unavailable
    assert checked[completed['id']] == completed
    assert checked[other['id']] == other
    for previous in (positive, narrow, no_report, incomplete):
        row = checked[previous['id']]
        assert row['baseline'] == previous['baseline'] and row['horizon_date'] == previous['horizon_date']
    assert {cutoff for (symbol, cutoff) in calls if symbol == 'QAUP'} == {'2026-01-31', '2026-06-01'}
    assert not {'QADONE', 'QAINACTIVE'}.intersection(symbol for symbol, _ in calls)
    assert all(count == 1 for count in calls.values())


def test_manual_overlap_is_fenced_and_zero_forecasts_remain_an_honest_result(schedule_environment, monkeypatch):
    client, _, session, _ = schedule_environment
    headers = {'X-CSRF-Token': session['csrf_token']}
    accepted = client.post(CHECKS, headers=headers)
    assert accepted.status_code == 202, accepted.text
    run = terminal(client, 'completed')
    assert (run['total'], run['checked'], run['alerts']) == (0, 0, 0)

    save_forecast(main.local_store, 'QANONE')
    entered = Event()
    release = Event()
    def blocked(*_):
        entered.set()
        assert release.wait(4)
        return {'reports': [{'fiscal_date': '2024-12-31'}], 'provider_status': {'synthetic': 'ok'}}

    monkeypatch.setattr(main, '_finance_report_payload', blocked)
    accepted = client.post(CHECKS, headers=headers)
    assert accepted.status_code == 202
    try:
        assert entered.wait(2), 'check failed to reach the report provider'
        starting = reads(client)['run']
        duplicate = client.post(CHECKS, headers=headers)
        assert duplicate.status_code == 202 and duplicate.json()['run']['id'] == starting['id']
        assert reads(client)['run']['status'] == 'running'
    finally:
        release.set()
    assert terminal(client, 'completed')['pending'] == 1


def test_schedule_persists_fires_with_in_app_deduped_dismissible_alert_and_fences_revoked_owner(schedule_environment, monkeypatch):
    from datetime import datetime
    from types import SimpleNamespace
    from zoneinfo import ZoneInfo

    client, auth, session, _ = schedule_environment
    admin_headers = {'X-CSRF-Token': session['csrf_token']}
    operator, headers = login(auth, role='Operator', suffix='reports-owner')
    store = main.local_store
    monkeypatch.setattr(local_portfolio, '_now', lambda: '2025-06-01T12:00:00Z')
    forecast = save_forecast(store, 'QAINCOMPLETE')
    sibling = save_forecast(store, 'QAINCOMPLETE')
    monkeypatch.setattr(local_portfolio, '_now', lambda: '2026-04-01T12:00:00Z')
    calls = accounts_fixture(monkeypatch)

    jobs = {}
    class Scheduler:
        def get_job(self, identifier):
            return jobs.get(identifier)

        def add_job(self, callback, trigger, *, id, **kwargs):
            next_run_time = trigger.get_next_fire_time(None, datetime(2026, 4, 1, 8, tzinfo=ZoneInfo('UTC')))
            jobs[id] = SimpleNamespace(func=callback, next_run_time=next_run_time, trigger=trigger)

        def remove_job(self, identifier):
            jobs.pop(identifier, None)

        def get_jobs(self):
            return list(jobs.values())

    monkeypatch.setattr(main, 'scheduler', Scheduler())
    assert not reads(client)['schedule']['enabled']
    assert not jobs and not calls
    settings = {'enabled': True, 'alerts_enabled': True, 'timezone': 'Asia/Jerusalem',
                'schedule_config': {'frequency': 'weekly', 'weekdays': [0], 'hour': 9, 'minute': 15}}
    assert operator.put(SCHEDULE, json=settings).status_code == 403
    assert operator.put(SCHEDULE, headers=headers, json={**settings, 'timezone': 'Invalid/Zone'}).status_code == 400
    response = operator.put(SCHEDULE, headers=headers, json=settings)
    assert response.status_code == 200, response.text
    configured = reads(client)['schedule']
    assert {key: configured[key] for key in settings} == settings
    assert configured['next_run'] and 'owner_id' not in str(configured)
    assert not calls, 'Saving a schedule cannot trigger an immediate provider request'
    job_id = 'company-outlook-report-checks'
    job = jobs[job_id]
    assert job.next_run_time.weekday() == 0 and (job.next_run_time.hour, job.next_run_time.minute) == (9, 15)

    job.func()
    first = terminal(client)
    assert first['trigger'] == 'scheduled'
    assert first['inconclusive'] == 2 and first['alerts'] == 1, first
    alerts = reads(client, '/api/alerts')['company_report_alerts']
    assert len(alerts) == 1 and alerts[0]['symbol'] == 'QAINCOMPLETE'
    alert_id = alerts[0]['id']
    dismissal = CHECKS + f'/alerts/{alert_id}/dismiss'
    assert client.post(dismissal).status_code == 403
    dismissed = client.post(dismissal, headers=admin_headers)
    assert dismissed.status_code == 200, dismissed.text
    assert reads(client, '/api/alerts')['company_report_alerts'] == []
    current_predictions = {row['id']: row for row in reads(client, '/api/company-outlook/predictions')['items']}
    for original in (forecast, sibling):
        report = current_predictions[original['id']]
        assert report['actual']['fiscal_date'] == '2025-12-31'
        assert report['actual']['retryable'] is True and report['accuracy_score'] is None
        assert report['baseline'] == original['baseline']

    job.func()
    second = terminal(client)
    assert second['inconclusive'] == 2 and second['alerts'] == 0
    assert reads(client, '/api/alerts')['company_report_alerts'] == []
    assert sum(calls.values()) > 1

    calls_before = calls.copy()
    owner_id = next(row['id'] for row in reads(client, '/api/auth/users')['items']
                    if row['username'] == 'qa-reports-owner')
    revoked = client.put(f'/api/auth/users/{owner_id}/status', headers=admin_headers, json={'enabled': False})
    assert revoked.status_code == 200, revoked.text
    job.func()
    stopped = terminal(client)
    assert stopped['status'] == 'failed' and stopped['failure_reason'] == 'owner_not_authorized'
    assert calls == calls_before, 'A revoked schedule owner must not fetch a report'

    response = client.put(SCHEDULE, headers=admin_headers, json={**settings, 'enabled': False})
    assert response.status_code == 200, response.text
    assert not reads(client)['schedule']['enabled'] and job_id not in jobs


def test_saved_seven_member_rank_and_unheld_peer_research_preserve_the_forecast(schedule_environment, monkeypatch):
    from copy import deepcopy
    from test_outlook_scoring_v5 import raw_reports, report_payload

    client, auth, session, _ = schedule_environment
    admin_headers = {'X-CSRF-Token': session['csrf_token']}
    viewer, _ = login(auth, role='Viewer', suffix='outlook-peer')
    target = 'QATARGET'
    peers = [f'QACOMP{n}' for n in range(1, 7)]
    facts = {symbol: report_payload(symbol) for symbol in [target, *peers]}
    for symbol in peers[:-1]:
        raw = raw_reports()
        raw[-1].update(totalRevenue=1000, netIncome=500, operatingIncome=600, operatingCashFlow=800, capitalExpenditures=0,
                       longTermDebt=0, totalCurrentAssets=1000)
        facts[symbol] = report_payload(symbol, raw)
    raw = raw_reports()
    raw[-1].update(totalRevenue=10, netIncome=-10, operatingIncome=-10, operatingCashFlow=-100, capitalExpenditures=0,
                   longTermDebt=1000, totalCurrentAssets=0)
    facts[peers[-1]] = report_payload(peers[-1], raw)
    calls = []
    def fundamentals(symbol, limit, as_of):
        calls.append((symbol, as_of))
        return deepcopy(facts[symbol])
    monkeypatch.setattr(main, '_finance_report_payload', fundamentals)
    response = client.post('/api/company-outlook/'+target, headers=admin_headers,
                           json={'peers': peers, 'industry': 'Industrial components', 'as_of_date': '2026-04-01'})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['rank'] == 6 and data['ranked_company_count'] == 7, (data['rank'], data['ranked_company_count'])
    pred_id = data['prediction_record']['id']
    root = f'/api/company-outlook/predictions/{pred_id}'
    original = reads(client, '/api/company-outlook/predictions')['items']
    calls.clear()
    ranking = reads(viewer, root+'/peer-ranking')
    assert ranking['basis'] == 'saved' and len(ranking['items']) == 7
    assert ranking['saved_rank'] == {'rank': 6, 'count': 7, 'tied': True, 'date': '2026-04-01T00:00:00Z'}
    assert [row['symbol'] for row in ranking['items']] == peers[:-1] + [target, peers[-1]]
    scores = [row['score'] for row in ranking['items']]
    assert scores == sorted(scores, reverse=True)
    assert all(row['rank'] == scores.index(row['score']) + 1 for row in ranking['items'])
    assert next(row for row in ranking['items'] if row['symbol'] == target)['rank'] == 6
    assert not calls, 'Original ranking must not depend on current provider availability'
    assert viewer.get(root+'/peer-research', params={'symbol': 'NOTINCOHORT'}).status_code == 404
    assert not calls
    reviewed = viewer.get(root+'/peer-research', params={'symbol': peers[-1]})
    assert reviewed.status_code == 200, reviewed.text
    assert reviewed.json()['symbol'] == peers[-1] and reviewed.json()['prediction_record'] is None
    assert {symbol for symbol, _ in calls} == {target, *peers}
    assert reads(client, '/api/company-outlook/predictions')['items'] == original

    original_record = original[0]
    baseline = deepcopy(original_record['baseline'])
    baseline.pop('peer_ranking')
    legacy_id = main.local_store.save_company_report_prediction({**original_record, 'id': 'qa-legacy-no-frozen-ranks', 'baseline': baseline})['id']
    calls.clear()
    facts[peers[0]] = report_payload(peers[0], [])
    rebuilt = reads(viewer, f'/api/company-outlook/predictions/{legacy_id}/peer-ranking')
    assert rebuilt['basis'] == 'current'
    assert rebuilt['saved_rank'] == ranking['saved_rank']
    assert (rebuilt['ranked_count'], rebuilt['comparison_count']) == (6, 7)
    assert {row['symbol'] for row in rebuilt['items']} == {target, *peers}
    absent = next(row for row in rebuilt['items'] if row['symbol'] == peers[0])
    assert absent.get('rank') is None and absent.get('score') is None


def test_legacy_peer_details_show_saved_rank_beside_smaller_current_cohort(schedule_environment, monkeypatch):
    client, _, _, _ = schedule_environment
    prediction = {
        'symbol': 'CSCO', 'created_at': '2025-12-31T00:00:00Z',
        'thesis': 'CSCO ranks 6 of 7 on available report growth signals.',
    }
    symbols = ['CSCO', 'DGII', 'FFIV', 'EXTR', 'ANET', 'ATEN', 'NTGR']
    members = [{'symbol': symbol} for symbol in symbols]
    ranked = [{'symbol': symbol, 'rank': index} for index, symbol in
              enumerate(['DGII', 'CSCO', 'FFIV', 'EXTR'], start=1)]
    monkeypatch.setattr(main, '_saved_outlook_cohort', lambda _: (prediction, members))
    current_calls = []

    def current_reports(*args):
        current_calls.append(args)
        return {'peer_ranking': ranked, 'companies': members}

    monkeypatch.setattr(main, '_research_saved_outlook_peer', current_reports)
    path = '/api/company-outlook/predictions/csco-legacy/peer-ranking'
    saved_view = reads(client, path + '?view=saved')
    assert saved_view['basis'] == 'saved-summary'
    assert {row['symbol']: row.get('rank') for row in saved_view['items']} == dict.fromkeys(symbols) | {'CSCO': 6}
    assert not current_calls
    result = reads(client, path + '?view=current')
    assert len(current_calls) == 1
    assert result['saved_rank'] == {'rank': 6, 'count': 7, 'tied': False, 'date': '2025-12-31T00:00:00Z'}
    assert (result['basis'], result['ranked_count'], result['comparison_count']) == ('current', 4, 7)
    assert {row['symbol'] for row in result['items']} == set(symbols)
    assert next(row['rank'] for row in result['items'] if row['symbol'] == 'CSCO') == 2
    assert reads(client, path + '?view=saved') == saved_view
    assert len(current_calls) == 1
    monkeypatch.setattr(main, '_research_saved_outlook_peer', lambda *_: {'peer_ranking': []})
    unavailable = reads(client, path + '?view=current')
    assert unavailable['basis'] == 'unavailable'
    assert unavailable['saved_rank'] == result['saved_rank']
    assert (unavailable['ranked_count'], unavailable['comparison_count']) == (0, 7)
