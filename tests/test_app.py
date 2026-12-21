import json

import pytest
from fastapi.testclient import TestClient

from access import repository as repo
from app.main import app


@pytest.fixture
def audit_log(tmp_path, monkeypatch):
    path = tmp_path / 'audit.jsonl'
    monkeypatch.setenv('CLAIMSENSE_AUDIT_LOG', str(path))
    return path


def signed_in(user):
    client = TestClient(app)
    client.post('/login', data={'user': user})
    return client


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_every_claim_opens_for_its_adjuster(audit_log):
    for claim_id, claim in repo.CLAIMS.items():
        response = signed_in(claim['assigned_adjuster']).get(f'/claims/{claim_id}')
        assert response.status_code == 200, claim_id
        assert claim_id in response.text


def test_list_shows_only_own_claims(audit_log):
    text = signed_in('alice').get('/').text
    for claim_id, claim in repo.CLAIMS.items():
        assert (claim_id in text) == (claim['assigned_adjuster'] == 'alice'), claim_id


def test_two_users_same_claim(audit_log):
    granted = signed_in('alice').get('/claims/CLM-2024-1800')
    denied = signed_in('bob').get('/claims/CLM-2024-1800')
    assert granted.status_code == 200 and 'Morrison' in granted.text
    assert denied.status_code == 403
    for leaked in ('CLM-2024-1800', 'Morrison', 'Camry', '3,200'):
        assert leaked not in denied.text
    assert [(r['user'], r['resource'], r['result']) for r in records(audit_log) if r['action'] == 'view_claim'] == [
        ('alice', 'CLM-2024-1800', 'GRANTED'), ('bob', 'CLM-2024-1800', 'DENIED')]


def test_unknown_claim_looks_like_a_refusal(audit_log):
    assert signed_in('alice').get('/claims/CLM-0000-0000').status_code == 403


@pytest.mark.parametrize('cookie', [None, 'mallory'])
def test_no_valid_user_gets_no_data(audit_log, cookie):
    client = TestClient(app, cookies={'claimsense_user': cookie} if cookie else None)
    response = client.get('/claims/CLM-2024-1800', follow_redirects=False)
    assert response.status_code == 303 and 'Morrison' not in response.text
    assert records(audit_log)[-1]['result'] == 'DENIED'


def test_code_checks():
    assert repo.claim_file('CLM-2024-2530')['facts']['in_period'] is False
    history = repo.claim_file('CLM-2024-3041')['facts']['history']
    assert [(h['claim_id'], h['flagged']) for h in history] == [('CLM-2024-1946', True)]
    assert set(history[0]) == {'claim_id', 'incident_date', 'days_before', 'flagged'}


def test_pending_documents_have_no_text():
    for claim_id in repo.CLAIMS:
        for document in repo.claim_file(claim_id)['documents']:
            assert (document['text'] is None) == (document['ocr_status'] == 'Pending')


def test_decision_panel_labels_the_source(audit_log):
    from tests import stubs
    app.state.runner = stubs.StubRunner(stubs.coverage(), stubs.fraud(), stubs.decision('APPROVE'))
    try:
        text = signed_in('alice').post('/claims/CLM-2024-1800/decision').text
    finally:
        app.state.runner = None
    assert 'APPROVE' in text and 'produced by the model' in text and 'PENDING_ADJUSTER_CONFIRMATION' in text


def test_decision_refused_for_another_adjusters_claim_runs_nothing(audit_log):
    from tests import stubs
    stub = stubs.StubRunner(stubs.coverage(), stubs.fraud(), stubs.decision('APPROVE'))
    app.state.runner = stub
    try:
        response = signed_in('bob').post('/claims/CLM-2024-1800/decision')
    finally:
        app.state.runner = None
    assert response.status_code == 403 and stub.calls == 0 and 'Morrison' not in response.text
    assert records(audit_log)[-1]['action'] == 'run_decision' and records(audit_log)[-1]['result'] == 'DENIED'


def test_decision_without_a_key_is_a_labelled_fallback(audit_log, monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    text = signed_in('alice').post('/claims/CLM-2024-1800/decision').text
    assert 'FALLBACK' in text and 'not a model verdict' in text


def test_qa_reviewer_reads_all_claims_masked_and_cannot_run_the_copilot(audit_log):
    client = signed_in('quinn')
    assert all(c in client.get('/').text for c in repo.CLAIMS)
    page = client.get('/claims/CLM-2024-1800').text
    assert 'Morrison' not in page and '[POLICYHOLDER]' in page and 'Run co-pilot' not in page
    assert client.post('/claims/CLM-2024-1800/decision').status_code == 403


def test_auditor_sees_the_audit_trail_and_no_claims(audit_log):
    signed_in('bob').get('/claims/CLM-2024-1800')                      # leaves a DENIED record
    client = signed_in('avery')
    trail = client.get('/', follow_redirects=True).text
    assert 'Audit trail' in trail and 'CLM-2024-1800' in trail and 'DENIED' in trail
    assert 'Morrison' not in trail
    assert client.get('/claims/CLM-2024-1800').status_code == 403


def test_adjuster_cannot_read_the_audit_trail(audit_log):
    assert signed_in('alice').get('/audit').status_code == 403
