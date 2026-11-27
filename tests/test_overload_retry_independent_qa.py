"""Independent, synthetic acceptance for overload retries; no live data used."""
from copy import deepcopy

import pytest

from app import llm_assistant
from app.llm_assistant import AssistantError
from test_research_tools_qa import research_app, run_job, tool, final, SOURCE, KEY, worker_http


def overload():
    return AssistantError('Synthetic overload', code='ai_provider_unavailable', reason_code='provider_overloaded')


def test_overload_recovery_retains_same_job_evidence_and_request_counts(research_app, monkeypatch):
    env = research_app
    original = env.manager.settings
    env.manager.settings = lambda: {**deepcopy(original()), 'max_tool_loops': 8, 'max_rest_calls': 8}
    sleeps = []
    monkeypatch.setattr(llm_assistant.time, 'sleep', sleeps.append)
    source_id = env.session._add(KEY, SOURCE, 'Synthetic source')
    env.state.responses = [tool('read_security_source', source_id=source_id), overload(), overload(), overload(), final()]
    result = run_job(env)
    assert result['status'] == 'completed'
    assert sleeps == [1, 1, 1]
    assert result['counts']['model_requests'] == len(env.state.model) == 5
    assert result['counts']['rest_requests'] == len(worker_http(env.state)) == 3
    assert result['counts']['web_requests'] == len(env.state.reads) == 1
    assert len(env.state.saved) == 1
    assert env.state.saved[0]['request_id'] == result['request_id']
    assert env.state.saved[0]['evidence_by_key'][KEY]
    assert all(row['messages'] == env.state.model[1]['messages'] for row in env.state.model[2:])


@pytest.mark.parametrize('model_limit,expected_attempts', [(2, 2), (8, 4)])
def test_overload_stops_at_budget_or_three_retries(research_app, monkeypatch, model_limit, expected_attempts):
    env = research_app
    original = env.manager.settings
    env.manager.settings = lambda: {**deepcopy(original()), 'max_tool_loops': model_limit}
    sleeps = []
    monkeypatch.setattr(llm_assistant.time, 'sleep', sleeps.append)
    env.state.responses = [overload() for _ in range(8)]
    result = run_job(env)
    assert result['status'] == 'failed'
    assert result['failure']['reason_code'] == 'provider_overloaded'
    assert result['counts']['model_requests'] == len(env.state.model) == expected_attempts
    assert sleeps == [1] * (expected_attempts - 1)
    assert result['counts']['rest_requests'] == len(worker_http(env.state)) == 2
    assert result['counts']['web_requests'] == 0


def test_retry_allowance_resets_after_a_successful_response(research_app, monkeypatch):
    env = research_app
    original = env.manager.settings
    env.manager.settings = lambda: {**deepcopy(original()), 'max_tool_loops': 8}
    sleeps = []
    monkeypatch.setattr(llm_assistant.time, 'sleep', sleeps.append)
    env.state.responses = [overload(), overload(), tool('search_security_sources', query='QAEXAMPLE'),
                           overload(), overload(), final()]
    result = run_job(env)
    assert result['status'] == 'completed'
    assert sleeps == [1, 1, 1, 1]
    assert result['counts']['model_requests'] == 6
    assert len(env.state.queries) == result['counts']['web_requests'] == 1
