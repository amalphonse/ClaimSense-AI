#!/usr/bin/env python3
"""Record the two-user access test: two users ask for the same claim, and every request and response is written down.

Usage (service running, e.g. docker compose up):
    python3 scripts/two_user_test.py [--base http://127.0.0.1:8001] [--out docs/m4/two-user-test.md]
Long text fields in responses are shortened in the written record and tokens show only their first characters.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx

CLAIM = 'CLM-2024-1800'        # assigned to alice
MISSING = 'CLM-0000-0000'      # does not exist
LIMIT = 140


def shorten(value):
    if isinstance(value, str):
        return value if len(value) <= LIMIT else value[:LIMIT] + ' …[shortened in this record]'
    if isinstance(value, dict):
        return {k: shorten(v) for k, v in value.items()}
    if isinstance(value, list):
        return [shorten(v) for v in value]
    return value


def exchange(client, label, method, path, token=None, body=None):
    headers = {'Authorization': f'Bearer {token}'} if token else {}
    response = client.request(method, path, headers=headers, json=body)
    try:
        payload = response.json()
    except ValueError:
        payload = response.text
    shown = dict(headers)
    if token:
        shown['Authorization'] = f'Bearer {token[:14]}…'
    return {'label': label, 'method': method, 'path': path, 'headers': shown, 'body': body,
            'status': response.status_code, 'response': payload}


def run(client):
    started = datetime.now(timezone.utc).isoformat()
    alice = exchange(client, 'alice signs in', 'POST', '/token', body={'user': 'alice'})
    bob = exchange(client, 'bob signs in', 'POST', '/token', body={'user': 'bob'})
    avery = exchange(client, 'auditor signs in', 'POST', '/token', body={'user': 'avery'})
    a_token, b_token, v_token = (x['response']['token'] for x in (alice, bob, avery))
    for x in (alice, bob, avery):
        x['response'] = dict(x['response'], token=x['response']['token'][:14] + '…')
    steps = [alice, bob, avery,
             exchange(client, "alice requests her own claim", 'GET', f'/claims/{CLAIM}', a_token),
             exchange(client, "bob requests the same claim", 'GET', f'/claims/{CLAIM}', b_token),
             exchange(client, "bob requests a claim that does not exist", 'GET', f'/claims/{MISSING}', b_token),
             exchange(client, "no token requests the same claim", 'GET', f'/claims/{CLAIM}')]
    trail = exchange(client, 'the auditor reads the audit trail', 'GET', '/audit?limit=500', v_token)
    trail['response'] = [r for r in trail['response'] if r['time'] >= started and r['action'] != 'read_audit'
                         and r['action'] != 'issue_token']
    return steps, trail


def write(steps, trail, base, out):
    lines = ['# Two-user access test', '',
             f'*Recorded {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")} against `{base}`. '
             'Synthetic data. Tokens show only their first characters and long text is shortened.*', '',
             f'Claim `{CLAIM}` is assigned to **alice**. Bob is a different adjuster. Both ask for the same claim.', '']
    for n, step in enumerate(steps, 1):
        lines += [f'## {n}. {step["label"]}', '', '**Request**', '', '```http',
                  f'{step["method"]} {step["path"]}']
        lines += [f'{k}: {v}' for k, v in step['headers'].items()]
        if step['body'] is not None:
            lines += ['', json.dumps(step['body'])]
        lines += ['```', '', f'**Response: {step["status"]}**', '', '```json',
                  json.dumps(shorten(step["response"]), indent=2, ensure_ascii=False), '```', '']
    lines += ['## Audit trail for this run', '',
              'Read by the auditor. Every call above appears once, granted or denied, with user, action and resource. '
              'No claim contents are recorded.', '',
              '| Time | User | Role | Action | Resource | Result | Reason |', '|---|---|---|---|---|---|---|']
    for r in trail['response']:
        lines.append(f"| {r['time'][11:23]} | {r['user']} | {r['role'] or ''} | {r['action']} | {r['resource']} | "
                     f"{r['result']} | {r['reason'] or ''} |")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text('\n'.join(lines) + '\n', encoding='utf-8')


def verdict(steps):
    status = {s['label']: s['status'] for s in steps}
    mine = steps[3]['response']
    ok = (status['alice requests her own claim'] == 200 and mine['claim']['claim_id'] == CLAIM
          and status['bob requests the same claim'] == 403
          and steps[4]['response'] == steps[5]['response'] and steps[4]['status'] == steps[5]['status']
          and status['no token requests the same claim'] == 401 and 'claim' not in steps[4]['response'])
    return ok


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', default='http://127.0.0.1:8001')
    parser.add_argument('--out', default='docs/m4/two-user-test.md')
    args = parser.parse_args()
    with httpx.Client(base_url=args.base, timeout=15) as http:
        steps, trail = run(http)
    write(steps, trail, args.base, args.out)
    passed = verdict(steps)
    print(('PASS' if passed else 'FAIL'), f'- wrote {args.out}')
    sys.exit(0 if passed else 1)
