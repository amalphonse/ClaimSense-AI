"""FastAPI claims viewer. Run with: uvicorn app.main:app --reload

Sign-in is a DEVELOPMENT STAND-IN: you pick a user and no password is checked. Real
authentication is Milestone 4. Run it on localhost only.
"""
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app import repository as repo

app = FastAPI(title='ClaimSense claims viewer')
templates = Jinja2Templates(directory=str(Path(__file__).parent / 'templates'))
templates.env.filters['usd'] = lambda value: f'${int(value):,}'

COOKIE = 'claimsense_user'


def current_user(request: Request):
    user = request.cookies.get(COOKIE)
    return user if user in repo.USERS else None


def page(request, name, status_code=200, **context):
    context.setdefault('user', current_user(request))
    response = templates.TemplateResponse(request, name, context, status_code=status_code)
    response.headers['Cache-Control'] = 'no-store'
    return response


@app.get('/login', response_class=HTMLResponse)
def login_form(request: Request):
    return page(request, 'login.html', users=repo.USERS)


@app.post('/login')
def login(user: str = Form(...)):
    if user not in repo.USERS:
        return RedirectResponse('/login', status_code=303)
    response = RedirectResponse('/', status_code=303)
    response.set_cookie(COOKIE, user, httponly=True, samesite='strict')
    return response


@app.post('/logout')
def logout():
    response = RedirectResponse('/login', status_code=303)
    response.delete_cookie(COOKIE)
    return response


@app.get('/', response_class=HTMLResponse)
def claim_list(request: Request):
    user = current_user(request)
    if user is None:
        repo.audit(None, 'list_claims', '*', False)
        return RedirectResponse('/login', status_code=303)
    repo.audit(user, 'list_claims', '*', True)
    return page(request, 'claims.html', claims=repo.claims_for(user))


@app.get('/claims/{claim_id}', response_class=HTMLResponse)
def claim_detail(request: Request, claim_id: str):
    user = current_user(request)
    if user is None:
        repo.audit(None, 'view_claim', claim_id, False)
        return RedirectResponse('/login', status_code=303)
    granted = repo.is_entitled(user, claim_id)
    repo.audit(user, 'view_claim', claim_id, granted)
    if not granted:
        # Same answer for "not yours" and "does not exist", so claim IDs cannot be probed.
        return page(request, 'refused.html', status_code=403)
    return page(request, 'claim.html', **repo.claim_file(claim_id))
