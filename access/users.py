"""Who can sign in and with which role. Synthetic users only.

Adjusters come from the claims data (the people claims are assigned to). The two staff users are added for
the QA reviewer and auditor roles. Replace this table with the identity provider's groups (AWS Cognito) before
any real deployment.
"""
from access import repository as repo

ADJUSTER, QA_REVIEWER, AUDITOR, EXECUTIVE, SERVICE = 'adjuster', 'qa_reviewer', 'auditor', 'executive', 'service'
ROLES = (ADJUSTER, QA_REVIEWER, AUDITOR, EXECUTIVE, SERVICE)

STAFF = {'quinn': QA_REVIEWER, 'avery': AUDITOR}
USERS = {**{name: ADJUSTER for name in repo.USERS}, **STAFF}


def role_of(user):
    """The role the server holds for this user. The token never decides it."""
    return USERS.get(user)
