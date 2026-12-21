"""The trust boundary: tokens, roles, entitlement, redaction and the audit trail (Milestone 4)."""
import json
import subprocess
import sys
import time

import jwt
import pytest
from fastapi.testclient import TestClient

from access import audit, repository as repo, tokens, users
from access.service import app

CLAIM = 'CLM-2024-1800'              # assigned to alice
GUARDED = [('GET', '/claims'), ('GET', f'/claims/{CLAIM}'), ('POST', f'/claims/{CLAIM}/decision-context'),
           ('GET', '/audit')]


@pytest.fixture
def audit_log(tmp_path, monkeypatch):
    path = tmp_path / 'audit.jsonl'
    monkeypatch.setenv('CLAIMSENSE_AUDIT_LOG', str(path))
    monkeypatch.setenv('CLAIMSENSE_TOKEN_SECRET', 'test-secret-that-is-long-enough-for-hs256-use')
    return path


@pytest.fixture
def client(audit_log):
    return TestClient(app)


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def call(client, method, path, user=None, token=None):
    headers = {}
    if token or user:
        headers['Authorization'] = f'Bearer {token or tokens.issue(user, users.role_of(user))}'
    return client.request(method, path, headers=headers)


# ---- every guarded route refuses a request without a valid token ----
@pytest.mark.parametrize('method,path', GUARDED)
def test_no_token_is_refused_and_audited(client, audit_log, method, path):
    response = call(client, method, path)
    assert response.status_code == 401
    assert 'Morrison' not in response.text and 'CLM-2024' not in response.text
    last = records(audit_log)[-1]
    assert (last['user'], last['result'], last['reason']) == ('unknown', 'DENIED', 'NO_TOKEN')


def _forged():
    return jwt.encode({'sub': 'alice', 'iss': tokens.ISSUER, 'aud': tokens.AUDIENCE, 'iat': int(time.time()),
                       'exp': int(time.time()) + 600}, 'some-other-secret-that-is-long-enough-xx', algorithm='HS256')


def _wrong_audience():
    return jwt.encode({'sub': 'alice', 'iss': tokens.ISSUER, 'aud': 'someone-else', 'iat': int(time.time()),
                       'exp': int(time.time()) + 600}, 'test-secret-that-is-long-enough-for-hs256-use',
                      algorithm='HS256')


def _alg_none():
    return jwt.encode({'sub': 'alice', 'iss': tokens.ISSUER, 'aud': tokens.AUDIENCE, 'iat': int(time.time()),
                       'exp': int(time.time()) + 600}, None, algorithm='none')


@pytest.mark.parametrize('make,reason', [
    (lambda: 'not-a-token', 'MALFORMED_TOKEN'),
    (lambda: tokens.issue('alice', now=time.time() - 7200), 'TOKEN_EXPIRED'),
    (_forged, 'BAD_SIGNATURE'),
    (_wrong_audience, 'WRONG_AUDIENCE'),
    (_alg_none, 'MALFORMED_TOKEN'),
])
def test_invalid_tokens_are_refused_with_a_recorded_reason(client, audit_log, make, reason):
    response = call(client, 'GET', f'/claims/{CLAIM}', token=make())
    assert response.status_code == 401 and 'Morrison' not in response.text
    assert records(audit_log)[-1]['reason'] == reason


def test_a_valid_token_for_an_unknown_user_gets_nothing(client, audit_log):
    response = call(client, 'GET', f'/claims/{CLAIM}', token=tokens.issue('mallory'))
    assert response.status_code == 403 and 'Morrison' not in response.text
    assert records(audit_log)[-1]['reason'] == 'UNKNOWN_USER'


def test_the_role_inside_a_token_is_ignored(client):
    assert call(client, 'GET', '/audit', token=tokens.issue('alice', users.AUDITOR)).status_code == 403


# ---- roles and entitlement ----
@pytest.mark.parametrize('user,method,path,status', [
    ('alice', 'GET', f'/claims/{CLAIM}', 200),
    ('alice', 'POST', f'/claims/{CLAIM}/decision-context', 200),
    ('bob', 'GET', f'/claims/{CLAIM}', 403),
    ('bob', 'POST', f'/claims/{CLAIM}/decision-context', 403),
    ('quinn', 'GET', f'/claims/{CLAIM}', 200),                       # QA reviewer reads any claim, redacted
    ('quinn', 'POST', f'/claims/{CLAIM}/decision-context', 403),     # but never runs a decision
    ('quinn', 'GET', '/audit', 403),
    ('avery', 'GET', f'/claims/{CLAIM}', 403),                       # auditor sees no claim contents
    ('avery', 'GET', '/claims', 403),
    ('avery', 'POST', f'/claims/{CLAIM}/decision-context', 403),
    ('avery', 'GET', '/audit', 200),
    ('alice', 'GET', '/audit', 403),
])
def test_permission_matrix(client, user, method, path, status):
    assert call(client, method, path, user).status_code == status


def test_unlisted_roles_are_refused_everything(client, monkeypatch):
    monkeypatch.setattr(users, 'USERS', {**users.USERS, 'ed': users.EXECUTIVE, 'svc': users.SERVICE})
    for who in ('ed', 'svc'):
        for method, path in GUARDED:
            assert call(client, method, path, who).status_code == 403, (who, path)


def test_not_yours_and_does_not_exist_look_identical(client):
    mine_not = call(client, 'GET', f'/claims/{CLAIM}', 'bob')
    missing = call(client, 'GET', '/claims/CLM-0000-0000', 'bob')
    assert (mine_not.status_code, mine_not.json()) == (missing.status_code, missing.json())
    assert 'Morrison' not in mine_not.text


def test_lists_are_scoped_by_role(client):
    alice = {c['claim_id'] for c in call(client, 'GET', '/claims', 'alice').json()}
    assert alice == {k for k, v in repo.CLAIMS.items() if v['assigned_adjuster'] == 'alice'}
    assert {c['claim_id'] for c in call(client, 'GET', '/claims', 'quinn').json()} == set(repo.CLAIMS)


def test_qa_reviewer_sees_the_file_redacted_and_the_adjuster_sees_it_whole(client):
    policy = repo.POLICIES[repo.CLAIMS[CLAIM]['policy_id']]
    whole = call(client, 'GET', f'/claims/{CLAIM}', 'alice').text
    masked = call(client, 'GET', f'/claims/{CLAIM}', 'quinn').text
    assert policy['holder_last'] in whole and repo.CLAIMS[CLAIM]['vehicle_vin'] in whole
    for private in (policy['holder_last'], policy['holder_first'], repo.CLAIMS[CLAIM]['vehicle_vin']):
        assert private not in masked
    assert '[POLICYHOLDER]' in masked and '[VIN]' in masked


def test_authorisation_runs_before_any_data_is_read(client, monkeypatch):
    def boom(*_):
        raise AssertionError('claim data was read for a refused request')
    monkeypatch.setattr(repo, 'claim_file', boom)
    assert call(client, 'POST', f'/claims/{CLAIM}/decision-context', 'bob').status_code == 403
    assert call(client, 'GET', f'/claims/{CLAIM}', 'avery').status_code == 403
    assert call(client, 'GET', f'/claims/{CLAIM}').status_code == 401


# ---- the audit trail ----
@pytest.mark.parametrize('user,method,path', [
    ('alice', 'GET', '/claims'), ('alice', 'GET', f'/claims/{CLAIM}'), ('bob', 'GET', f'/claims/{CLAIM}'),
    ('alice', 'POST', f'/claims/{CLAIM}/decision-context'), ('avery', 'GET', '/audit'),
    ('quinn', 'GET', '/audit'), (None, 'GET', '/claims'),
])
def test_every_call_writes_exactly_one_record_with_user_action_and_resource(client, audit_log, user, method, path):
    before = len(records(audit_log))
    call(client, method, path, user)
    new = records(audit_log)[before:]
    assert len(new) == 1
    assert set(new[0]) == {'time', 'user', 'role', 'action', 'resource', 'result', 'reason'}
    assert new[0]['user'] == (user or 'unknown') and new[0]['action'] and new[0]['resource']
    assert new[0]['result'] in {'GRANTED', 'DENIED'}


def test_the_audit_trail_never_holds_claim_contents(client, audit_log):
    call(client, 'GET', f'/claims/{CLAIM}', 'alice')
    call(client, 'GET', f'/claims/{CLAIM}', 'bob')
    text = audit_log.read_text()
    claim = repo.CLAIMS[CLAIM]
    for private in ('Morrison', claim['vehicle_vin'], claim['incident_description'][:30]):
        assert private not in text


def test_login_is_audited_and_unknown_users_get_no_token(client, audit_log):
    assert client.post('/token', json={'user': 'alice'}).status_code == 200
    assert client.post('/token', json={'user': 'mallory'}).status_code == 401
    ok, bad = records(audit_log)
    assert (ok['action'], ok['result']) == ('issue_token', 'GRANTED')
    assert (bad['action'], bad['result'], bad['reason']) == ('issue_token', 'DENIED', 'UNKNOWN_USER')


def test_development_login_can_be_switched_off(client, monkeypatch):
    monkeypatch.setenv('CLAIMSENSE_DEV_LOGIN', '0')
    assert client.post('/token', json={'user': 'alice'}).status_code == 404
    assert client.get('/dev/users').status_code == 404


def test_only_health_is_open_and_it_returns_no_data(client):
    assert client.get('/healthz').json() == {'status': 'ok'}
    for path in ('/docs', '/openapi.json', '/redoc'):
        assert client.get(path).status_code == 404


def test_the_viewer_and_pipeline_never_load_claim_data_when_a_service_is_configured():
    code = ('import sys, app.main, pipeline.runner, pipeline.retrieval, pipeline.verifier\n'
            'print("access.repository" in sys.modules)')
    result = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True,
                            env={'ACCESS_URL': 'http://access:8001', 'PATH': '/usr/bin'}, cwd=str(repo.ROOT))
    assert result.stdout.strip() == 'False', result.stderr


def test_the_two_user_script_passes_in_process(client, tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location('two_user_test', repo.ROOT / 'scripts' / 'two_user_test.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    steps, trail = module.run(client)
    assert module.verdict(steps)
    module.write(steps, trail, 'in-process', tmp_path / 'record.md')
    text = (tmp_path / 'record.md').read_text()
    assert 'alice requests her own claim' in text and 'Access refused.' in text
    seen = [(r['user'], r['action'], r['resource'], r['result']) for r in trail['response']]
    assert seen == [('alice', 'view_claim', CLAIM, 'GRANTED'), ('bob', 'view_claim', CLAIM, 'DENIED'),
                    ('bob', 'view_claim', 'CLM-0000-0000', 'DENIED'), ('unknown', 'view_claim', CLAIM, 'DENIED')]
