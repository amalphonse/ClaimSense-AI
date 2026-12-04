"""Read-only access to the example data, with entitlement and audit in code (ADR-004).

Everything computed here is deterministic. No coverage judgment is made, and the eval
cases (which hold the gold labels) are never read.
"""
import csv
import json
import os
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'

TOTAL_LOSS_PERCENT = 70      # proposed threshold (ADR-009)
HISTORY_WINDOW_DAYS = 60     # ADR-010


def _read_csv(name):
    with open(DATA / f'claimsense_{name}.csv', encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def _read_jsonl(name):
    path = DATA / 'generated' / f'{name}.jsonl'
    with open(path, encoding='utf-8') as f:
        return [json.loads(line) for line in f]


CLAIMS = {r['claim_id']: r for r in _read_csv('claims')}
POLICIES = {r['policy_id']: r for r in _read_csv('policies')}
DOCUMENTS = _read_csv('documents')
DOCUMENT_TEXT = {r['document_id']: r['text'] for r in _read_jsonl('documents')}
CLAUSES = _read_jsonl('policy_clauses')
USERS = sorted({c['assigned_adjuster'] for c in CLAIMS.values()})


def audit(user, action, resource, granted):
    """Append one record for every access attempt, granted or denied."""
    path = Path(os.environ.get('CLAIMSENSE_AUDIT_LOG', ROOT / 'logs' / 'audit.jsonl'))
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {'time': datetime.now(timezone.utc).isoformat(), 'user': user, 'action': action,
              'resource': resource, 'result': 'GRANTED' if granted else 'DENIED'}
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(record) + '\n')


def is_entitled(user, claim_id):
    claim = CLAIMS.get(claim_id)
    return claim is not None and claim['assigned_adjuster'] == user


def _is_high_value(claim):
    return int(claim['repair_estimate_usd']) * 100 >= int(claim['vehicle_acv_usd']) * TOTAL_LOSS_PERCENT


def _in_period(claim, policy):
    return policy['policy_start'] <= claim['incident_date'] <= policy['policy_end']


def _vehicle_history(claim):
    """Earlier claims on the same VIN. Only ID, date and flag are disclosed (ADR-010)."""
    incident = date.fromisoformat(claim['incident_date'])
    history = []
    for other in CLAIMS.values():
        if other['vehicle_vin'] != claim['vehicle_vin']:
            continue
        days = (incident - date.fromisoformat(other['incident_date'])).days
        if days > 0:
            history.append({'claim_id': other['claim_id'], 'incident_date': other['incident_date'],
                            'days_before': days,
                            'flagged': days <= HISTORY_WINDOW_DAYS and _is_high_value(other)})
    return sorted(history, key=lambda h: h['incident_date'])


def claims_for(user):
    rows = []
    for claim in CLAIMS.values():
        if claim['assigned_adjuster'] == user:
            rows.append(dict(claim, in_period=_in_period(claim, POLICIES[claim['policy_id']])))
    return sorted(rows, key=lambda c: c['claim_id'])


def claim_file(claim_id):
    """The full file for one claim. Call only after is_entitled() has returned True."""
    claim = CLAIMS[claim_id]
    policy = POLICIES[claim['policy_id']]
    estimate, value = int(claim['repair_estimate_usd']), int(claim['vehicle_acv_usd'])
    documents = [dict(d, text=DOCUMENT_TEXT.get(d['document_id']))
                 for d in DOCUMENTS if d['claim_id'] == claim_id]
    return {
        'claim': claim,
        'policy': policy,
        'documents': sorted(documents, key=lambda d: (d['upload_date'], d['document_id'])),
        'clauses': [c for c in CLAUSES if policy['coverage_type'] in c['applies_to']],
        'facts': {
            'in_period': _in_period(claim, policy),
            'estimate_percent': round(estimate * 100 / value),
            'high_value': _is_high_value(claim),
            'threshold': TOTAL_LOSS_PERCENT,
            'history': _vehicle_history(claim),
        },
    }
