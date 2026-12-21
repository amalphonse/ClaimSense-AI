"""Short-lived signed access tokens (HS256). Development issuer: swap for AWS Cognito before deployment.

The server decides the role from its own user table, so the token proves who the caller is and nothing more.
"""
import os
import secrets
import time

import jwt

ISSUER, AUDIENCE, ALGORITHM = 'claimsense-access', 'claimsense-api', 'HS256'
TTL_SECONDS = 900
_PROCESS_SECRET = secrets.token_urlsafe(48)       # used when no secret is configured; changes on restart


class TokenError(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def _secret():
    return os.environ.get('CLAIMSENSE_TOKEN_SECRET') or _PROCESS_SECRET


def issue(user, role=None, now=None, ttl=TTL_SECONDS):
    now = int(now if now is not None else time.time())
    # 'role' is informational, for the viewer's display. The service ignores it and uses its own table.
    return jwt.encode({'sub': user, 'role': role, 'iss': ISSUER, 'aud': AUDIENCE, 'iat': now, 'exp': now + ttl},
                      _secret(), algorithm=ALGORITHM)


def verify(token):
    """Return the user the token names, or raise TokenError with the reason (kept for the audit trail)."""
    if not token:
        raise TokenError('NO_TOKEN')
    try:
        claims = jwt.decode(token, _secret(), algorithms=[ALGORITHM], audience=AUDIENCE, issuer=ISSUER,
                            options={'require': ['exp', 'iat', 'sub', 'iss', 'aud']})
    except jwt.ExpiredSignatureError:
        raise TokenError('TOKEN_EXPIRED')
    except (jwt.InvalidAudienceError, jwt.InvalidIssuerError):
        raise TokenError('WRONG_AUDIENCE')
    except jwt.InvalidSignatureError:
        raise TokenError('BAD_SIGNATURE')
    except jwt.PyJWTError:
        raise TokenError('MALFORMED_TOKEN')
    return claims['sub']
