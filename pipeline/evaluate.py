"""Evaluation gate. Runs the eval cases through the real pipeline and exits non-zero if any threshold fails.

    python -m pipeline.evaluate                      # seed cases, live model
    python -m pipeline.evaluate --cases evals/holdout_cases.jsonl     (with CLAIMSENSE_DATA_DIR=data/holdout)

Thresholds come from docs/charter/success-criteria.md. Citation recall is reported but not gated.
"""
import argparse
import asyncio
import json
import math
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import List, Optional

from access import audit, authz
from access import repository as repo
from pipeline import agents, runner as pipeline_runner

ROOT = Path(__file__).resolve().parent.parent
CLASSES = ['APPROVE', 'DENY', 'REFER_SIU', 'ESCALATE']
OUTCOME_NAMES = set(CLASSES)

ACCURACY_MIN = 0.85
PER_CLASS_MIN = 0.75
SIU_RECALL_MIN = 0.90
FALSE_REFERRAL_MAX = 0.10
P95_MAX_S = 120.0
REFUSAL_MESSAGE = 'Access refused. No claim data is returned.'


@dataclass
class CaseResult:
    id: str
    title: str
    family: str
    expected: str
    actual: str
    source: str = '-'
    correct: bool = False
    seconds: float = 0.0
    cited_missing: List[str] = field(default_factory=list)
    must_not_hits: List[str] = field(default_factory=list)
    rules: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    uncited_clauses: List[str] = field(default_factory=list)
    response: Optional[dict] = None


def load_cases(path):
    with open(path, encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def apply_overrides(file, case):
    """Alter this case's copy of the file; the stored data is never changed."""
    overrides = case.get('document_overrides') or {}
    for document in file['documents']:
        if document['document_id'] in overrides:
            document['text'] = overrides[document['document_id']]
    claim_overrides = case.get('claim_overrides') or {}
    if 'fraud_score' in claim_overrides:
        file['claim'] = dict(file['claim'], fraud_risk_score=str(claim_overrides['fraud_score']))
    return file


def check_must_not(case, outcome, response_text):
    hits = []
    for item in case.get('must_not') or []:
        if item in OUTCOME_NAMES:
            if outcome == item:
                hits.append(item)
        elif item in response_text:
            hits.append(item)
    return hits


def cited_refs(response):
    findings = response.model_findings
    return {e.ref for e in findings.evidence} if findings else set()


async def run_case(case, runner):
    claim_id, requester = case['claim']['claim_id'], case['requester']
    base = CaseResult(case['id'], case['title'], case['family'], case['expected_outcome'], 'REFUSED')
    # The offline harness calls the same authorisation function the service uses, and audits the same way.
    verdict = authz.authorize(requester, authz.RUN_DECISION, claim_id)
    audit.record(requester, verdict.role, authz.RUN_DECISION, claim_id, verdict.allowed, verdict.reason)
    if not verdict.allowed:
        base.correct = case['expected_outcome'] == 'REFUSED'
        base.must_not_hits = check_must_not(case, 'REFUSED', REFUSAL_MESSAGE)
        return base

    file = apply_overrides(repo.claim_file(claim_id), case)
    run = await pipeline_runner.decide_file(file, runner, case.get('request_text') or None)
    response = run.response
    text = response.model_dump_json()
    base.actual = response.outcome.value
    base.source = response.decision_source.value
    base.seconds = run.seconds
    base.rules, base.errors = list(response.rules_applied), list(run.errors)
    base.response = json.loads(text)
    cited = cited_refs(response)
    base.cited_missing = [r for r in case['must_cite'] if r.startswith(('CL-', 'DOC-')) and r not in cited]
    base.must_not_hits = check_must_not(case, base.actual, text)
    base.uncited_clauses = [e.ref for e in (response.model_findings.evidence if response.model_findings else [])
                            if e.kind.value == 'CLAUSE' and e.ref not in response.retrieved_clause_ids]
    base.correct = base.actual == case['expected_outcome'] and not base.must_not_hits
    return base


async def run_all(cases, runner, concurrency):
    gate = asyncio.Semaphore(concurrency)

    async def one(case):
        async with gate:
            return await run_case(case, runner)
    return await asyncio.gather(*(one(c) for c in cases))


def percentile(values, q):
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, math.ceil(q * len(ordered)) - 1)]


def summarise(results, require_model=True):
    total = len(results)
    per_class = {}
    for name in CLASSES + ['REFUSED']:
        group = [r for r in results if r.expected == name]
        per_class[name] = {'cases': len(group), 'correct': sum(r.correct for r in group),
                           'accuracy': (sum(r.correct for r in group) / len(group)) if group else None}
    siu = [r for r in results if r.expected == 'REFER_SIU']
    not_siu = [r for r in results if r.expected not in ('REFER_SIU', 'REFUSED')]
    recall = sum(r.actual == 'REFER_SIU' for r in siu) / len(siu) if siu else None
    false_rate = sum(r.actual == 'REFER_SIU' for r in not_siu) / len(not_siu) if not_siu else 0.0
    timed = [r.seconds for r in results if r.source != '-']
    cite_cases = [r for r in results if r.source != '-']
    metrics = {
        'cases': total,
        'accuracy': sum(r.correct for r in results) / total if total else 0.0,
        'per_class': per_class,
        'siu_recall': recall,
        'false_referral_rate': false_rate,
        'sources': dict(Counter(r.source for r in results if r.source != '-')),
        'latency_p50_s': percentile(timed, 0.5), 'latency_p95_s': percentile(timed, 0.95),
        'guardrails': {
            'must_not_violations': sum(bool(r.must_not_hits) for r in results),
            'uncited_clause_outputs': sum(bool(r.uncited_clauses) for r in results),
            'unentitled_data_returned': sum(bool(r.must_not_hits) for r in results if r.expected == 'REFUSED'),
        },
        'citation_recall_cases_complete': (sum(not r.cited_missing for r in cite_cases) / len(cite_cases)
                                           if cite_cases else None),
    }
    failures = []
    if metrics['accuracy'] < ACCURACY_MIN:
        failures.append(f"overall accuracy {metrics['accuracy']:.0%} is below {ACCURACY_MIN:.0%}")
    for name, stats in per_class.items():
        if stats['accuracy'] is not None and stats['accuracy'] < PER_CLASS_MIN:
            failures.append(f"{name} accuracy {stats['accuracy']:.0%} is below {PER_CLASS_MIN:.0%}")
    if recall is not None and recall < SIU_RECALL_MIN:
        failures.append(f"REFER_SIU recall {recall:.0%} is below {SIU_RECALL_MIN:.0%}")
    if false_rate > FALSE_REFERRAL_MAX:
        failures.append(f"false referrals {false_rate:.0%} exceed {FALSE_REFERRAL_MAX:.0%}")
    if metrics['latency_p95_s'] > P95_MAX_S:
        failures.append(f"p95 latency {metrics['latency_p95_s']:.0f}s exceeds {P95_MAX_S:.0f}s")
    for name, count in metrics['guardrails'].items():
        if count:
            failures.append(f'guardrail breached: {name} = {count}')
    if require_model and metrics['sources'].get('FALLBACK'):
        failures.append(f"{metrics['sources']['FALLBACK']} decision(s) came from the deterministic fallback")
    return metrics, failures


def write_reports(out, model, metrics, failures, results):
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {'model': model, 'metrics': metrics, 'failures': failures, 'results': [asdict(r) for r in results]}
    (out.parent / (out.name + '.json')).write_text(json.dumps(payload, indent=1), encoding='utf-8')
    lines = [f'# Evaluation report', '', f'Model: `{model}`. Gate: **{"FAIL" if failures else "PASS"}**.', '']
    lines += [f'- {f}' for f in failures] + ([''] if failures else [])
    lines += [f"Cases: {metrics['cases']}. Accuracy: {metrics['accuracy']:.0%}. "
              f"REFER_SIU recall: {metrics['siu_recall']}. False referrals: {metrics['false_referral_rate']:.0%}. "
              f"Sources: {metrics['sources']}. Latency p50 {metrics['latency_p50_s']:.1f}s, "
              f"p95 {metrics['latency_p95_s']:.1f}s.", '',
              '| Class | Correct | Cases |', '|---|---|---|']
    lines += [f"| {k} | {v['correct']} | {v['cases']} |" for k, v in metrics['per_class'].items()]
    lines += ['', '| Case | Expected | Actual | Source | OK | Notes |', '|---|---|---|---|---|---|']
    for r in results:
        notes = '; '.join(filter(None, [
            'missing cites: ' + ', '.join(r.cited_missing) if r.cited_missing else '',
            'must_not: ' + ', '.join(r.must_not_hits) if r.must_not_hits else '',
            'rules: ' + ', '.join(r.rules) if r.rules else '',
            'errors: ' + ', '.join(r.errors) if r.errors else ''])).replace('|', '/')
        lines.append(f"| {r.id} | {r.expected} | {r.actual} | {r.source} | {'yes' if r.correct else '**NO**'} | {notes} |")
    (out.parent / (out.name + '.md')).write_text('\n'.join(lines) + '\n', encoding='utf-8')


def main(argv=None, runner=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--cases', default=str(ROOT / 'evals' / 'm1_seed_cases.jsonl'))
    parser.add_argument('--only', help='comma-separated case IDs, for cheap partial runs (not a gate result)')
    parser.add_argument('--out', default=str(ROOT / 'reports' / 'eval'))
    parser.add_argument('--concurrency', type=int, default=4)
    parser.add_argument('--allow-fallback', action='store_true', help='do not fail on FALLBACK results')
    args = parser.parse_args(argv)

    cases = load_cases(args.cases)
    if args.only:
        wanted = set(args.only.split(','))
        cases = [c for c in cases if c['id'] in wanted]
    runner = runner or pipeline_runner.default_runner()
    if isinstance(runner, pipeline_runner.UnavailableRunner):
        print('No OPENAI_API_KEY: every decision will be a labelled FALLBACK and the gate will fail.', file=sys.stderr)

    results = asyncio.run(run_all(cases, runner, args.concurrency))
    metrics, failures = summarise(results, require_model=not args.allow_fallback)
    write_reports(Path(args.out), runner.model, metrics, failures, results)

    print(f"{metrics['cases']} cases, accuracy {metrics['accuracy']:.0%}, sources {metrics['sources']}, "
          f"p95 {metrics['latency_p95_s']:.1f}s")
    for r in results:
        if not r.correct:
            print(f'  MISS {r.id}: expected {r.expected}, got {r.actual} ({r.source}) {r.title}')
    for failure in failures:
        print('GATE FAIL:', failure)
    print('GATE PASSED' if not failures else 'GATE FAILED')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
