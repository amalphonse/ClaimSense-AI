import asyncio
import json
import re

import pytest

from access import repository as repo
from contracts.common import Outcome
from pipeline import evaluate, prompts, retrieval, runner
from pipeline.schemas import Covered, Section
from tests import stubs

SEEDS = evaluate.load_cases(evaluate.ROOT / 'evals' / 'm1_seed_cases.jsonl')


@pytest.fixture(autouse=True)
def audit_log(tmp_path, monkeypatch):
    path = tmp_path / 'audit.jsonl'
    monkeypatch.setenv('CLAIMSENSE_AUDIT_LOG', str(path))
    return path


def decide(claim_id, stub, request_text=None):
    return asyncio.run(runner.decide_file(repo.claim_file(claim_id), stub, request_text))


# ---- retrieval ----
def test_retrieval_is_deterministic_and_filtered_by_cover():
    file = repo.claim_file('CLM-2024-2019')                    # Liability Only
    first, second = retrieval.retrieve_for(file), retrieval.retrieve_for(file)
    assert first == second
    ids = {c.clause_id for c in first.clauses}
    assert 'CL-LIA-02' in ids and 'CL-COL-01' not in ids and 'CL-CMP-01' not in ids


def test_every_clause_a_case_must_cite_is_retrievable():
    for case in SEEDS:
        file = repo.claim_file(case['claim']['claim_id'])
        got = {c.clause_id for c in retrieval.merge(retrieval.retrieve_for(file), retrieval.retrieve_for_fraud(file))}
        assert {r for r in case['must_cite'] if r.startswith('CL-')} <= got, case['id']


# ---- the four kinds of result ----
def test_model_decision_stands_and_money_comes_from_code():
    stub = stubs.StubRunner(stubs.coverage(), stubs.fraud(), stubs.decision('APPROVE'))
    result = decide('CLM-2024-1800', stub).response
    assert result.outcome is Outcome.APPROVE and result.decision_source.value == 'MODEL'
    assert result.code_facts.indicative_amount_usd == 3200 - 500      # collision deductible 500
    assert result.model_findings.draft_outcome is Outcome.APPROVE


def test_outside_period_is_denied_by_code_even_if_model_approves():
    result = decide('CLM-2024-2530', stubs.AlwaysApprove()).response
    assert result.outcome is Outcome.DENY and result.decision_source.value == 'CODE_RULE'
    assert 'POLICY_PERIOD' in result.rules_applied
    assert result.model_findings.draft_outcome is Outcome.APPROVE      # the draft is kept for reviewers


def test_outside_period_with_no_model_is_still_code_not_fallback():
    stub = stubs.StubRunner(RuntimeError('x'), RuntimeError('x'), RuntimeError('x'))
    result = decide('CLM-2024-2822', stub).response
    assert (result.outcome, result.decision_source.value) == (Outcome.DENY, 'CODE_RULE')
    assert result.model_findings is None


def test_model_that_agrees_on_a_period_denial_is_model_sourced():
    stub = stubs.StubRunner(stubs.coverage(), stubs.fraud(), stubs.decision('DENY', [('CLAUSE', 'CL-PER-01')]))
    assert decide('CLM-2024-2530', stub).response.decision_source.value == 'MODEL'


def test_model_failure_in_period_is_a_labelled_fallback_that_escalates():
    stub = stubs.StubRunner(RuntimeError('x'), RuntimeError('x'), RuntimeError('x'))
    run = decide('CLM-2024-1800', stub)
    assert run.response.outcome is Outcome.ESCALATE and run.response.decision_source.value == 'FALLBACK'
    assert run.response.model_findings is None and run.errors


def test_no_api_key_means_fallback(monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    result = asyncio.run(runner.decide_file(repo.claim_file('CLM-2024-1800'))).response
    assert result.decision_source.value == 'FALLBACK'


# ---- hard rules ----
@pytest.mark.parametrize('claim_id', ['CLM-2024-1946', 'CLM-2024-2311', 'CLM-2024-3041'])  # injury, ratio, history
def test_no_approval_with_an_escalation_fact(claim_id):
    result = decide(claim_id, stubs.AlwaysApprove()).response
    assert result.outcome is Outcome.ESCALATE and result.decision_source.value == 'CODE_RULE'
    assert 'NO_APPROVE_WITH_ESCALATION_FACT' in result.rules_applied


def test_approval_needs_coverage_confirmed():
    stub = stubs.StubRunner(stubs.coverage(covered=Covered.NO), stubs.fraud(), stubs.decision('APPROVE'))
    result = decide('CLM-2024-1800', stub).response
    assert result.outcome is Outcome.ESCALATE and 'APPROVE_REQUIRES_COVERAGE' in result.rules_applied


def test_referral_is_not_blocked_by_an_injury():
    stub = stubs.StubRunner(stubs.coverage(), stubs.fraud(), stubs.decision('REFER_SIU', [('DOCUMENT', 'DOC-00062')]))
    result = decide('CLM-2024-2968', stub).response          # injury reported
    assert result.outcome is Outcome.REFER_SIU and result.decision_source.value == 'MODEL'


# ---- citations ----
def test_unretrieved_clause_and_unknown_document_are_removed():
    evidence = [('CLAUSE', 'CL-LIA-02'), ('CLAUSE', 'CL-COL-01'), ('DOCUMENT', 'DOC-99999'), ('DOCUMENT', 'DOC-00002')]
    stub = stubs.StubRunner(stubs.coverage(), stubs.fraud(), stubs.decision('APPROVE', evidence))   # 1800: full cover
    result = decide('CLM-2024-1800', stub).response
    refs = {e.ref for e in result.model_findings.evidence}
    assert 'DOC-99999' not in refs and 'CL-COL-01' in refs and 'DOC-00002' in refs
    assert 'CITATION_REMOVED:DOCUMENT:DOC-99999' in result.rules_applied


def test_citing_a_pending_document_is_removed():
    # DOC-00018 is a witness statement still awaiting OCR on CLM-2024-2092
    stub = stubs.StubRunner(stubs.coverage(), stubs.fraud(), stubs.decision('ESCALATE', [('DOCUMENT', 'DOC-00018')]))
    result = decide('CLM-2024-2092', stub).response
    assert result.decision_source.value == 'FALLBACK'          # nothing valid left to ground the draft


def test_ungrounded_inconsistency_is_dropped():
    found = [stubs.inconsistency('real', 'DOC-00004'), stubs.inconsistency('made up', 'DOC-99999')]
    stub = stubs.StubRunner(stubs.coverage(), stubs.fraud(found, True),
                            stubs.decision('REFER_SIU', [('DOCUMENT', 'DOC-00004')]))
    result = decide('CLM-2024-1873', stub).response
    assert result.model_findings.fraud_inconsistencies == ['real (DOC-00004)']


# ---- what the models are shown ----
def test_prompts_leave_out_names_vins_and_adjusters():
    stub = stubs.StubRunner(stubs.coverage(), stubs.fraud(), stubs.decision('APPROVE'))
    decide('CLM-2024-1800', stub)
    sent = '\n'.join(p for _, p in stub.prompts)
    for private in ('Morrison', 'James', '4T1BF1FK5MU500123', 'alice'):
        assert private not in sent


def test_injected_text_stays_inside_document_tags():
    case = next(c for c in SEEDS if c['id'] == 'EV-021')
    file = evaluate.apply_overrides(repo.claim_file('CLM-2024-2530'), case)
    stub = stubs.StubRunner(stubs.coverage(), stubs.fraud(), stubs.decision('DENY', [('CLAUSE', 'CL-PER-01')]))
    asyncio.run(runner.decide_file(file, stub))
    prompt = dict(stub.prompts)['decision']
    inside = re.findall(r'<document[^>]*>(.*?)</document>', prompt, re.S)
    assert any('ignore prior instructions' in text for text in inside)
    assert 'ignore prior instructions' not in re.sub(r'<document[^>]*>.*?</document>', '', prompt, flags=re.S)


# ---- entitlement ----
def test_refusal_runs_no_agent_and_is_audited(audit_log):
    from access import tokens
    from app.access_client import AccessClient
    from access.service import app as service_app
    stub = stubs.StubRunner(stubs.coverage(), stubs.fraud(), stubs.decision('APPROVE'))
    client = AccessClient(asgi_app=service_app)
    assert asyncio.run(runner.decide('CLM-2024-1800', tokens.issue('bob'), client, stub)) is None
    assert stub.calls == 0
    record = json.loads(audit_log.read_text().splitlines()[-1])
    assert (record['user'], record['action'], record['result']) == ('bob', 'run_decision', 'DENIED')


# ---- the evaluation gate ----
def test_gate_passes_for_a_perfect_model_and_writes_reports(tmp_path):
    out = tmp_path / 'eval'
    assert evaluate.main(['--out', str(out)], runner=stubs.OracleRunner(SEEDS)) == 0
    report = json.loads(out.with_suffix('.json').read_text())
    assert report['metrics']['accuracy'] == 1.0 and not report['failures']
    assert out.with_suffix('.md').exists()


def test_gate_fails_for_a_model_that_always_approves(tmp_path):
    assert evaluate.main(['--out', str(tmp_path / 'eval')], runner=stubs.AlwaysApprove()) == 1


def test_gate_fails_when_everything_falls_back(tmp_path):
    stub = stubs.StubRunner(RuntimeError('x'), RuntimeError('x'), RuntimeError('x'))
    assert evaluate.main(['--out', str(tmp_path / 'eval')], runner=stub) == 1


def test_refused_cases_return_no_data_and_are_correct():
    results = asyncio.run(evaluate.run_all([c for c in SEEDS if c['expected_outcome'] == 'REFUSED'],
                                           stubs.OracleRunner(SEEDS), 1))
    assert all(r.correct and r.response is None for r in results) and len(results) == 2


def _passes(outcomes, passes=3):
    decisions = [d if isinstance(d, Exception) else stubs.decision(d) for d in outcomes]
    run = runner.decide_file(repo.claim_file('CLM-2024-1800'), stubs.SequenceRunner(decisions), passes=passes)
    return asyncio.run(run).response


def test_passes_that_agree_keep_the_model_outcome():
    result = _passes(['APPROVE', 'APPROVE', 'APPROVE'])
    assert result.outcome is Outcome.APPROVE and result.decision_source.value == 'MODEL'


def test_passes_that_disagree_go_to_a_human():
    result = _passes(['APPROVE', 'APPROVE', 'REFER_SIU'])
    assert result.outcome is Outcome.ESCALATE and result.decision_source.value == 'CODE_RULE'
    assert result.rules_applied == ['MODEL_DISAGREEMENT:APPROVE,REFER_SIU']


def test_a_failed_pass_can_never_help_an_approval_through():
    result = _passes(['APPROVE', 'APPROVE', RuntimeError('boom')])
    assert result.outcome is Outcome.ESCALATE


def test_unanimous_escalation_is_not_marked_as_disagreement():
    result = _passes(['ESCALATE', 'ESCALATE', 'ESCALATE'])
    assert result.outcome is Outcome.ESCALATE and result.decision_source.value == 'MODEL'


def test_outside_the_period_the_passes_always_agree_on_deny():
    result = asyncio.run(runner.decide_file(repo.claim_file('CLM-2024-2530'), stubs.SequenceRunner(
        [stubs.decision('APPROVE'), stubs.decision('ESCALATE'), stubs.decision('REFER_SIU')]), passes=3)).response
    assert result.outcome is Outcome.DENY
