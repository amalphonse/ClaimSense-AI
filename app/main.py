"""FastAPI claims viewer. Run with: uvicorn app.main:app --reload

The viewer holds no claim data and no authorisation logic. It signs a user in through the data-access
service, keeps the token in a cookie, and passes it on every call; the service decides what that user may see.
Sign-in is a DEVELOPMENT STAND-IN (no password); real authentication replaces the token issuer. Localhost only.
"""
from pathlib import Path

import jwt
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.access_client import AccessClient, Refused, Unauthenticated, default_client
from pipeline import agents, runner as pipeline_runner

app = FastAPI(title='ClaimSense claims viewer')
templates = Jinja2Templates(directory=str(Path(__file__).parent / 'templates'))
templates.env.filters['usd'] = lambda value: f'${int(value):,}'

COOKIE = 'claimsense_token'


def access(request) -> AccessClient:
    return getattr(request.app.state, 'access', None) or default_client()


def token_of(request):
    return request.cookies.get(COOKIE)


def who(request):
    """Display only: the user and role the token names. The service re-checks the token on every call."""
    token = token_of(request)
    if not token:
        return None, None
    try:
        claims = jwt.decode(token, options={'verify_signature': False})
    except jwt.PyJWTError:
        return None, None
    return claims.get('sub'), claims.get('role')


def page(request, name, status_code=200, **context):
    user, role = who(request)
    context.setdefault('user', user)
    context.setdefault('role', role)
    response = templates.TemplateResponse(request, name, context, status_code=status_code)
    response.headers['Cache-Control'] = 'no-store'
    return response


def to_login():
    response = RedirectResponse('/login', status_code=303)
    response.delete_cookie(COOKIE)
    return response


def refused(request):
    return page(request, 'refused.html', status_code=403)


@app.get('/healthz')
def healthz():
    """For the container health check. Returns no claim data."""
    return {'status': 'ok'}


@app.get('/login', response_class=HTMLResponse)
async def login_form(request: Request):
    return page(request, 'login.html', users=await access(request).users())


@app.post('/login')
async def login(request: Request, user: str = Form(...)):
    session = await access(request).login(user)
    if session is None:
        return RedirectResponse('/login', status_code=303)
    response = RedirectResponse('/', status_code=303)
    response.set_cookie(COOKIE, session['token'], httponly=True, samesite='strict',
                        max_age=session['expires_in'])
    return response


@app.post('/logout')
def logout():
    return to_login()


@app.get('/', response_class=HTMLResponse)
async def claim_list(request: Request):
    _, role = who(request)
    if role == 'auditor':
        return RedirectResponse('/audit', status_code=303)
    try:
        claims = await access(request).list_claims(token_of(request))
    except Unauthenticated:
        return to_login()
    except Refused:
        return refused(request)
    return page(request, 'claims.html', claims=claims)


@app.get('/claims/{claim_id}', response_class=HTMLResponse)
async def claim_detail(request: Request, claim_id: str):
    try:
        file = await access(request).view_claim(token_of(request), claim_id)
    except Unauthenticated:
        return to_login()
    except Refused:
        # Same answer for "not yours" and "does not exist", so claim IDs cannot be probed.
        return refused(request)
    return page(request, 'claim.html', decision=None, **file)


@app.post('/claims/{claim_id}/decision', response_class=HTMLResponse)
async def run_decision(request: Request, claim_id: str):
    """The service checks the token, role and entitlement before it returns the file, so no agent can run first."""
    try:
        run = await pipeline_runner.decide(claim_id, token_of(request), access(request),
                                           getattr(request.app.state, 'runner', None))
        if run is None:
            return refused(request)
        file = await access(request).view_claim(token_of(request), claim_id)
    except Unauthenticated:
        return to_login()
    except Refused:
        return refused(request)
    return page(request, 'claim.html', decision=run, model_ready=agents.api_key_present(), **file)


@app.get('/audit', response_class=HTMLResponse)
async def audit_trail(request: Request):
    try:
        records = await access(request).audit(token_of(request))
    except Unauthenticated:
        return to_login()
    except Refused:
        return refused(request)
    return page(request, 'audit.html', records=list(reversed(records)))
