"""How the viewer and the pipeline reach claim data: over HTTP, with the caller's token, never from files.

With ACCESS_URL set the calls go to the deployed service. Without it (a single-process development run) they
go to the same service application in memory, through the same token-checked routes.
"""
import os

import httpx

from access.errors import Refused, Unauthenticated


class AccessClient:
    def __init__(self, base_url=None, asgi_app=None):
        self.base_url, self.asgi_app = base_url, asgi_app

    def _http(self):
        if self.asgi_app is not None:
            return httpx.AsyncClient(transport=httpx.ASGITransport(app=self.asgi_app), base_url='http://access',
                                     timeout=15)
        return httpx.AsyncClient(base_url=self.base_url, timeout=15)

    async def _call(self, method, path, token=None, json=None):
        headers = {'Authorization': f'Bearer {token}'} if token else {}
        async with self._http() as http:
            response = await http.request(method, path, headers=headers, json=json)
        if response.status_code == 401:
            raise Unauthenticated()
        if response.status_code == 403:
            raise Refused()
        response.raise_for_status()
        return response.json()

    async def users(self):
        return await self._call('GET', '/dev/users')

    async def login(self, user):
        try:
            return await self._call('POST', '/token', json={'user': user})
        except Unauthenticated:
            return None

    async def list_claims(self, token):
        return await self._call('GET', '/claims', token)

    async def view_claim(self, token, claim_id):
        return await self._call('GET', f'/claims/{claim_id}', token)

    async def decision_context(self, token, claim_id):
        return await self._call('POST', f'/claims/{claim_id}/decision-context', token)

    async def audit(self, token, limit=200):
        return await self._call('GET', f'/audit?limit={limit}', token)


def default_client():
    url = os.environ.get('ACCESS_URL')
    if url:
        return AccessClient(base_url=url)
    from access.service import app as service_app
    return AccessClient(asgi_app=service_app)
