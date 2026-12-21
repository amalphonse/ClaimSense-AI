"""One audit record for every call, granted or denied. Records hold identifiers, never claim contents."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def path():
    return Path(os.environ.get('CLAIMSENSE_AUDIT_LOG', ROOT / 'logs' / 'audit.jsonl'))


def record(user, role, action, resource, granted, reason=None):
    entry = {'time': datetime.now(timezone.utc).isoformat(), 'user': user or 'unknown', 'role': role,
             'action': action, 'resource': resource, 'result': 'GRANTED' if granted else 'DENIED',
             'reason': reason}
    target = path()
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, 'a', encoding='utf-8') as f:
        f.write(json.dumps(entry) + '\n')
    return entry


def read(limit=200):
    target = path()
    if not target.exists():
        return []
    lines = target.read_text(encoding='utf-8').splitlines()
    return [json.loads(line) for line in lines[-limit:]]
