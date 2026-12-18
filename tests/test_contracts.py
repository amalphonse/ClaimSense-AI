import csv
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from contracts.adapters import claim_from_row, document_from_row, policy_from_row
from contracts.claims import AdjusterReview, DraftDecisionWrite, idempotency_key
from contracts.decision import CodeFacts, DecisionResponse, ModelFindings
from contracts.documents import DocumentContent
from contracts.policy import Clause
from scripts.export_data_shapes import OUT, render

DATA = Path(__file__).resolve().parent.parent / 'data'


def rows(name):
    with open(DATA / f'claimsense_{name}.csv', encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def jsonl(name):
    return [json.loads(line) for line in (DATA / 'generated' / name).read_text(encoding='utf-8').splitlines()]


def test_all_example_data_fits_the_contracts():
    assert len([claim_from_row(r) for r in rows('claims')]) == 20
    assert len([policy_from_row(r) for r in rows('policies')]) == 15
    assert len([Clause(**r) for r in jsonl('policy_clauses.jsonl')]) == 10
    records = {r['document_id']: document_from_row(r) for r in rows('documents')}
    texts = {r['document_id']: r['text'] for r in jsonl('documents.jsonl')}
    assert len([DocumentContent(record=rec, text=texts.get(i)) for i, rec in records.items()]) == 74


def test_unknown_fields_are_rejected():
    with pytest.raises(ValidationError):
        claim_from_row(dict(rows('claims')[0], surprise='x'))


def test_idempotency_key_depends_on_every_part():
    base = ('CLM-2024-1800', 'v1', 'p1')
    assert idempotency_key(*base) == idempotency_key(*base)
    changed = [('CLM-2024-1873', 'v1', 'p1'), ('CLM-2024-1800', 'v2', 'p1'), ('CLM-2024-1800', 'v1', 'p2')]
    assert len({idempotency_key(*k) for k in changed + [base]}) == 4


def test_draft_write_has_no_way_to_finalise():
    assert 'status' not in DraftDecisionWrite.model_fields


def test_override_needs_a_reason():
    with pytest.raises(ValidationError):
        AdjusterReview(draft_id='d1', action='OVERRIDE', final_outcome='DENY')


def facts(**changes):
    values = dict(in_policy_period=True, estimate_percent_of_value=13, total_loss_threshold_met=False,
                  injury_reported=False, vehicle_history_flag=False)
    return CodeFacts(**{**values, **changes})


def response(outcome='APPROVE', source='MODEL', code_facts=None, cited='CL-COL-01', **changes):
    findings = ModelFindings(model_name='m', draft_outcome=outcome, reasoning='r',
                             evidence=[{'kind': 'CLAUSE', 'ref': cited}])
    values = dict(claim_id='CLM-2024-1800', outcome=outcome, decision_source=source,
                  code_facts=code_facts or facts(), model_findings=findings, retrieved_clause_ids=['CL-COL-01'])
    return DecisionResponse(**{**values, **changes})


def test_a_valid_response_is_pending():
    assert response().status == 'PENDING_ADJUSTER_CONFIRMATION'


@pytest.mark.parametrize('bad', [
    dict(cited='CL-CMP-01'),                                  # clause not retrieved
    dict(code_facts=facts(in_policy_period=False)),           # approve outside the period
    dict(code_facts=facts(injury_reported=True)),             # approve with injury
    dict(source='FALLBACK'),                                  # fallback that approves
    dict(status='FINALISED'),
])
def test_guardrails_reject(bad):
    with pytest.raises(ValidationError):
        response(**bad)


def test_code_rule_needs_no_model_for_a_period_denial():
    result = DecisionResponse(claim_id='CLM-2024-2530', outcome='DENY', decision_source='CODE_RULE',
                              code_facts=facts(in_policy_period=False), retrieved_clause_ids=[],
                              rules_applied=['POLICY_PERIOD'])
    assert result.model_findings is None


def test_code_rule_must_name_its_rule():
    with pytest.raises(ValidationError):
        DecisionResponse(claim_id='CLM-2024-2530', outcome='DENY', decision_source='CODE_RULE',
                         code_facts=facts(in_policy_period=False), retrieved_clause_ids=[])


def test_fallback_escalates_without_findings():
    result = DecisionResponse(claim_id='CLM-2024-1800', outcome='ESCALATE', decision_source='FALLBACK',
                              code_facts=facts(), retrieved_clause_ids=[])
    assert result.model_findings is None


def test_data_shapes_document_is_current():
    assert OUT.read_text(encoding='utf-8') == render()


def test_holdout_data_fits_the_contracts_and_labels_follow_the_rules():
    hold = DATA / 'holdout'

    def read(name):
        with open(hold / f'claimsense_{name}.csv', encoding='utf-8', newline='') as f:
            return list(csv.DictReader(f))
    claims = {r['claim_id']: claim_from_row(r) for r in read('claims')}
    policies = {r['policy_id']: policy_from_row(r) for r in read('policies')}
    docs = {r['document_id']: document_from_row(r) for r in read('documents')}
    texts = {r['document_id'] for r in map(json.loads, (hold / 'generated' / 'documents.jsonl').read_text().splitlines())}
    assert len(claims) == 8 and set(texts) == set(docs)
    cases = [json.loads(line) for line in (DATA.parent / 'evals' / 'holdout_cases.jsonl').read_text().splitlines()]
    assert sorted(c['expected_outcome'] for c in cases) == ['APPROVE'] * 2 + ['DENY'] * 2 + ['ESCALATE'] * 2 + ['REFER_SIU'] * 2
    for case in cases:
        claim = claims[case['claim']['claim_id']]
        policy = policies[claim.policy_id]
        for ref in case['must_cite']:
            assert not ref.startswith('DOC-') or docs[ref].claim_id == claim.claim_id, case['id']
        outside = not policy.policy_start <= claim.incident_date <= policy.policy_end
        liability_only = policy.coverage_type.value == 'Liability Only'
        escalate = claim.injuries_reported or claim.repair_estimate_usd * 100 >= claim.vehicle_acv_usd * 70
        if outside or (liability_only and not claim.injuries_reported):
            assert case['expected_outcome'] == 'DENY', case['id']
        elif case['expected_outcome'] != 'REFER_SIU':
            assert (case['expected_outcome'] == 'ESCALATE') == escalate, case['id']
