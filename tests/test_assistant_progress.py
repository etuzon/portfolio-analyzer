"""Progress receipts expose actual work without exposing question or tool data."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import main
from app.assistant_progress import AssistantProgress
from app.llm_assistant import PortfolioAssistant, AssistantError
from test_assistant_security import authenticated_chats


def test_progress_stages_counts_are_owned_redacted_and_terminal():
    progress = AssistantProgress()
    identifier = str(uuid4())
    assert progress.start('owner', identifier)
    assert not progress.start('owner', identifier)
    assert progress.get('other', identifier) is None
    for event, fields in [('model_request', {}), ('tool_request', {'prompt': 'PRIVATE', 'result': 'PRIVATE'}),
                          ('rest_request', {}),
                          ('model_retry', {'retry': 2}), ('model_request', {'tools_enabled': False}),
                          ('answer_saving', {}), ('request_completed', {})]:
        progress.event('owner', identifier, event, **fields)
        receipt = progress.get('owner', identifier)
        assert 'PRIVATE' not in str(receipt)
    assert receipt['model_requests'] == 2
    assert receipt['rest_requests'] == 1
    assert receipt['stage'] == receipt['status'] == 'completed'
    assert 'retry' not in receipt
    progress.event('owner', identifier, 'request_failed')
    assert progress.get('owner', identifier) == receipt


def test_progress_is_bounded_and_copies_receipts():
    progress = AssistantProgress(capacity=2)
    for identifier in ('a', 'b', 'c'):
        assert progress.start('owner', identifier)
    assert progress.get('owner', 'a') is None
    receipt = progress.get('owner', 'c')
    receipt['status'] = 'forged'
    assert progress.get('owner', 'c')['status'] == 'running'


@pytest.mark.parametrize('fails', [False, True])
def test_progress_api_during_question_auth_ownership_completion_and_failure(authenticated_chats, fails):
    env = authenticated_chats
    owner = env.login()
    other = env.login('qa-progress-other', 'Viewer')
    anonymous = TestClient(main.app, base_url='https://localhost:6443')
    progress = AssistantProgress()
    env.patch.setattr(main, 'assistant_progress', progress)
    entered, release = Event(), Event()
    identifier = str(uuid4())
    path = f'/api/assistant/progress?request_id={identifier}'

    def provider(self, **_kwargs):
        entered.set()
        assert release.wait(10)
        if fails:
            raise AssistantError('Synthetic failure', code='ai_provider_unavailable', reason_code='model_unavailable')
        return {'choices': [{'message': {'role': 'assistant', 'content': 'Synthetic response'}}]}

    env.patch.setattr(PortfolioAssistant, '_call_provider', provider)
    assert anonymous.get(path).status_code == 401
    assert owner.get(path).status_code == 404
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(owner.post, '/api/assistant/questions', json={'prompt': 'Private synthetic question', 'request_id': identifier})
        try:
            assert entered.wait(10)
            current = owner.get(path)
            assert current.status_code == 200
            assert current.json()['stage'] == 'model'
            assert current.json()['model_requests'] == 1
            assert other.get(path).status_code == 404
            assert 'Private synthetic question' not in current.text
        finally:
            release.set()
        response = pending.result(timeout=10)
    assert response.status_code == (503 if fails else 200)
    receipt = owner.get(path).json()
    assert receipt['stage'] == receipt['status'] == ('failed' if fails else 'completed')
    assert receipt['model_requests'] == 1
    # A repeated tracking ID cannot start a second inference.
    repeated = owner.post('/api/assistant/questions', json={'prompt': 'Again', 'request_id': identifier})
    assert repeated.status_code == 409
    assert owner.get(path).json() == receipt


def test_invalid_tracking_id_never_starts_a_provider_call(authenticated_chats):
    env = authenticated_chats
    owner = env.login()
    calls = []
    env.patch.setattr(PortfolioAssistant, '_call_provider', lambda *_a, **_k: calls.append(True))
    for invalid in (None, 4, 'bad', {}):
        response = owner.post('/api/assistant/questions', json={'prompt': 'Question', 'request_id': invalid})
        assert response.status_code == 400
    assert calls == []
