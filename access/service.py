"""The data-access boundary: the only component that reads claim data (ADR-021).

Every route except /healthz and the development login needs a valid bearer token. The order on every call is:
verify the token, check the role and entitlement, write the audit record, then (and only then) read data.
Run with: uvicorn access.service:app --port 8001
"""
import os

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from access import audit, authz, redaction, tokens, users
from access import repository as repo

# No generated docs pages: every served path is either a token-guarded route or the health check.
app = FastAPI(title='ClaimSense data-access service', docs_url=None, redoc_url=None, openapi_url=None)
REFUSED = HTTPException(status_code=403, detail='Access refused.')   # one answer for every refusal reason


def dev_login_enabled():
    return os.environ.get('CLAIMSENSE_DEV_LOGIN', '1') == '1'


def _bearer(request):
    header = request.headers.get('authorization', '')
    scheme, _, value = header.partition(' ')
    return value.strip() if scheme.lower() == 'bearer' else ''


def guard(request, action, claim_id=None, resource=None):
    """Authenticate and authorise, audit the outcome, and refuse before any data is read."""
    resource = resource or claim_id or '*'
    try:
        user = tokens.verify(_bearer(request))
    except tokens.TokenError as error:
        audit.record(None, None, action, resource, False, error.reason)
        raise HTTPException(status_code=401, detail='Authentication required.',
                            headers={'WWW-Authenticate': 'Bearer'})
    verdict = authz.authorize(user, action, claim_id)
    audit.record(user, verdict.role, action, resource, verdict.allowed, verdict.reason)
    if not verdict.allowed:
        raise REFUSED
    return user, verdict.role


class LoginRequest(BaseModel):
    user: str


@app.get('/healthz')
def healthz():
    """For container health checks. Returns no claim data and needs no token."""
    return {'status': 'ok'}


@app.get('/dev/users')
def dev_users():
    """Development only: names and roles for the sign-in picker. No claim data."""
    if not dev_login_enabled():
        raise HTTPException(status_code=404)
    return [{'user': name, 'role': role} for name, role in sorted(users.USERS.items())]


@app.post('/token')
def issue_token(body: LoginRequest):
    """Development login: no password is checked. Replace with the identity provider before deployment."""
    if not dev_login_enabled():
        raise HTTPException(status_code=404)
    role = users.role_of(body.user)
    audit.record(body.user if role else None, role, 'issue_token', body.user, role is not None,
                 'OK' if role else 'UNKNOWN_USER')
    if role is None:
        raise HTTPException(status_code=401, detail='Authentication required.')
    return {'token': tokens.issue(body.user, role), 'user': body.user, 'role': role,
            'expires_in': tokens.TTL_SECONDS}


@app.get('/claims')
def list_claims(request: Request):
    user, role = guard(request, authz.LIST_CLAIMS)
    if role in authz.ASSIGNED_ONLY:
        return repo.claims_for(user)
    return [dict(c, in_period=repo.in_period(c, repo.POLICIES[c['policy_id']])) for c in repo.CLAIMS.values()]


@app.get('/claims/{claim_id}')
def view_claim(request: Request, claim_id: str):
    user, role = guard(request, authz.VIEW_CLAIM, claim_id)
    file = repo.claim_file(claim_id)
    return file if role in authz.ASSIGNED_ONLY else redaction.redact_file(file)


@app.post('/claims/{claim_id}/decision-context')
def decision_context(request: Request, claim_id: str):
    """The full claim file for the pipeline. Only a role allowed to run decisions gets it."""
    guard(request, authz.RUN_DECISION, claim_id)
    return repo.claim_file(claim_id)


@app.get('/audit')
def read_audit(request: Request, limit: int = 200):
    guard(request, authz.READ_AUDIT, resource='audit')
    return audit.read(max(1, min(limit, 500)))
