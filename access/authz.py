"""Authorisation in deterministic code (ADR-004, ADR-021). Default deny: whatever is not listed is refused.

No model is asked whether a user may see a claim, and this runs before any agent is invoked.
"""
from dataclasses import dataclass
from typing import Optional

from access import repository as repo
from access import users

LIST_CLAIMS, VIEW_CLAIM, RUN_DECISION, READ_AUDIT = 'list_claims', 'view_claim', 'run_decision', 'read_audit'

PERMISSIONS = {
    users.ADJUSTER: {LIST_CLAIMS, VIEW_CLAIM, RUN_DECISION},
    users.QA_REVIEWER: {LIST_CLAIMS, VIEW_CLAIM},     # read-only; sees redacted files
    users.AUDITOR: {READ_AUDIT},                      # the audit trail, never claim contents
    users.EXECUTIVE: set(),                           # aggregate dashboard arrives in Milestone 5
    users.SERVICE: set(),                             # no machine identity is issued yet
}
ASSIGNED_ONLY = {users.ADJUSTER}                      # these roles reach only their own assigned claims


@dataclass(frozen=True)
class Verdict:
    allowed: bool
    reason: str            # recorded in the audit trail, never returned to the caller
    role: Optional[str] = None


def authorize(user, action, claim_id=None):
    role = users.role_of(user)
    if role is None:
        return Verdict(False, 'UNKNOWN_USER')
    if action not in PERMISSIONS.get(role, set()):
        return Verdict(False, 'ROLE_NOT_PERMITTED', role)
    if claim_id is not None:
        if claim_id not in repo.CLAIMS:
            return Verdict(False, 'NOT_ENTITLED', role)          # same answer as "not yours"
        if role in ASSIGNED_ONLY and not repo.is_entitled(user, claim_id):
            return Verdict(False, 'NOT_ENTITLED', role)
    return Verdict(True, 'OK', role)
