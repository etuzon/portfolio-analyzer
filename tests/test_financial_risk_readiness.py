"""Financial-risk evidence editing remains available without completed analytics.

Synthetic current ledgers and retained quotes only; frozen trade/history contexts
must still reject the same incomplete aggregate snapshots.
"""
from copy import deepcopy
from datetime import date
import pytest

from app import main
from test_risk_scenarios_api import scenario_api, login
from test_current_derivative_valuation import registered_contract


@pytest.mark.parametrize('state', ['expired', 'refreshing', 'failed', 'pending_item'])
def test_financial_view_keeps_same_revision_saved_evidence_available(scenario_api, monkeypatch, state):
    client, store, raw = scenario_api
    login(client)
    original = deepcopy(raw)
    if state == 'expired':
        main._portfolio_cache['expires_at'] = 0
    elif state == 'refreshing':
        monkeypatch.setattr(main, '_portfolio_refresh_in_progress', True)
        main._portfolio_cache['payload']['refresh_pending'] = True
        main._portfolio_cache['payload']['refresh_state'] = 'refreshing'
    elif state == 'failed':
        monkeypatch.setattr(main, '_portfolio_refresh_failure', {'signature': 'saved-revision'})
        main._portfolio_cache['payload']['refresh_state'] = 'failed'
    else:
        main._portfolio_cache['payload']['items'][0]['analytics_state'] = 'failed'
        main._portfolio_cache['payload']['items'][0]['holding']['market_value'] = None
        original['items'][0]['analytics_state'] = 'failed'
        original['items'][0]['holding']['market_value'] = None
    monkeypatch.setattr(main, 'enriched_local_holdings', lambda **kwargs: pytest.fail('Matching saved source should be retained'))
    before = store.change_token()
    response = client.get('/api/portfolio/financial-risk/context?base_currency=ILS')
    assert response.status_code == 200, response.text
    body = response.json()
    assert body['source'] == 'saved_evidence'
    assert body['accounts'] == original['accounts'][:-1]
    assert body['items'][0]['holding']['market_value'] == original['items'][0]['holding']['market_value']
    assert store.change_token() == before
    assert client.get('/api/portfolio/risk-scenarios/context').status_code == 409


@pytest.mark.parametrize('state', ['missing', 'changed_revision'])
def test_financial_view_rebuilds_current_positions_from_cache_only_when_aggregate_missing(scenario_api, monkeypatch, state):
    client, store, raw = scenario_api
    login(client)
    stale = deepcopy(main._portfolio_cache)
    stale['payload']['items'][0]['holding']['market_value'] = 9999
    if state == 'missing':
        monkeypatch.setattr(main, '_portfolio_cache', None)
        monkeypatch.setattr(main, 'read_portfolio_cache', lambda: None)
    else:
        stale['signature'] = 'previous-ledger'
        monkeypatch.setattr(main, '_portfolio_cache', stale)
    calls = []
    def current_analyses(**kwargs):
        assert kwargs == {'cached_only': True}
        calls.append('current-ledger-cache-only')
        return deepcopy(raw['items'])
    def serialize(rows, source):
        calls.append('serialize')
        return {'items': deepcopy(rows)}
    monkeypatch.setattr(main, 'enriched_local_holdings', current_analyses)
    monkeypatch.setattr(main, '_serialized_portfolio_payload', serialize)
    monkeypatch.setattr(main, 'write_portfolio_cache', lambda *args: pytest.fail('Read may not publish aggregate cache'))
    response = client.get('/api/portfolio/financial-risk/context?base_currency=ILS')
    assert response.status_code == 200, response.text
    assert response.json()['items'][0]['holding']['market_value'] == 100
    assert calls == ['current-ledger-cache-only', 'serialize']
    if state == 'changed_revision':
        assert main._portfolio_cache == stale
    else:
        assert main._portfolio_cache is None
    assert client.get('/api/portfolio/risk-scenarios/context').status_code == 409


def test_financial_view_rejects_mutation_during_saved_capture_and_recovers_after_reload(scenario_api, monkeypatch):
    client, store, raw = scenario_api
    login(client)
    guards = iter([('saved-revision', 4), ('changed-revision', 5)])
    monkeypatch.setattr(main, '_risk_history_guard', lambda: next(guards))
    response = client.get('/api/portfolio/financial-risk/context')
    assert response.status_code == 409
    assert response.json()['detail']['code'] == 'risk_context_stale'
    monkeypatch.setattr(main, '_risk_history_guard', lambda: ('saved-revision', 4))
    response = client.get('/api/portfolio/financial-risk/context')
    assert response.status_code == 200, response.text


def test_actual_current_ledger_and_retained_option_mark_win_over_stale_aggregate(registered_contract, monkeypatch):
    from types import SimpleNamespace
    from test_current_derivative_valuation import create_registered
    store, owner = registered_contract
    service, security = create_registered(store, owner)
    cache_only = SimpleNamespace(cached_profile=lambda *a, **k: {}, prices=lambda *a, **k: ([], {}), providers=[])
    cache_only.cached_view = lambda: cache_only
    # Real holdings, serialisation, derivative normalization and local historical
    # prices; the retained provider adapter exposes no network method at all.
    service._cached_hub = lambda: cache_only
    monkeypatch.setattr(main, 'local_store', store)
    monkeypatch.setattr(main, 'hub', lambda: cache_only)
    monkeypatch.setattr(main, 'financial_risk_inputs', service)
    monkeypatch.setattr(main, '_enrich_risk_inputs', service.enrich)
    monkeypatch.setattr(main, '_risk_history_guard', lambda: (store.change_token(), 4, ('stress', service.revision())))
    stale = {'signature': 'previous-ledger', 'expires_at': 9999999999,
             'payload': {'items': [{'holding': {'account_id': owner['id'], 'quantity': 999, 'market_value': 9999}}]}}
    monkeypatch.setattr(main, '_portfolio_cache', deepcopy(stale))
    monkeypatch.setattr(main, 'schedule_portfolio_refresh', lambda: pytest.fail('Financial evidence read must not start providers'))
    monkeypatch.setattr(main, 'write_portfolio_cache', lambda *a: pytest.fail('Financial evidence read must not publish a cache'))
    first = main.financial_risk_context('USD')
    assert first['items'][0]['holding']['quantity'] == 1
    assert first['items'][0]['holding']['market_value'] == 500  # 1 option * 100 units * premium 5
    store.add_transaction({'account_db_id': owner['id'], 'security_id': security['id'], 'action': 'ADD',
                           'quantity': 1, 'price_input': 5, 'trade_date': date.today().isoformat()})
    before = store.change_token()
    updated = main.financial_risk_context('USD')
    assert updated['items'][0]['holding']['quantity'] == 2
    assert updated['items'][0]['holding']['market_value'] == 1000
    assert updated['accounts'][0]['initial_cash'] == 1000
    assert store.change_token() == before
    assert main._portfolio_cache == stale
    current = service.read(service.inventory()[0])
    service.update({'security_key': current['security_key'], 'expected_identity': current['identity_token'],
                    'expected_revision': current['revision']}, {'id': 'fixture'}, clear=True)
    unknown = main.financial_risk_context('USD')['items'][0]
    assert unknown['holding']['market_value'] is None
    assert unknown['financial_risk']['valuation']['status'] == 'unavailable'

