"""Check what the models returned and apply the hard rules (ADR-012).

The final outcome is one of:
  MODEL      the model's draft stands
  CODE_RULE  a deterministic rule produced or changed the outcome
  FALLBACK   no usable model output; always ESCALATE
The model's own draft is kept beside the final outcome so reviewers can see where code intervened.
"""
from app import repository as repo
from contracts.common import Outcome
from contracts.decision import (DecisionResponse, DecisionSource, Evidence, EvidenceKind, ModelFindings)
from pipeline.schemas import Covered

ALLOWED_CODE_CHECKS = {'policy_period', 'estimate_to_value_ratio', 'vehicle_history', 'injury'}


def _dedupe(items):
    seen, out = set(), []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def checked_evidence(draft, retrieved_ids, readable_doc_ids):
    """Keep only evidence that is real: retrieved clauses, readable documents on this claim, known code checks."""
    kept, removed = [], []
    for item in draft.evidence:
        kind, ref = item.kind.value, item.ref.strip()
        valid = ((kind == 'CLAUSE' and ref in retrieved_ids)
                 or (kind == 'DOCUMENT' and ref in readable_doc_ids)
                 or (kind == 'CODE_CHECK' and ref in ALLOWED_CODE_CHECKS))
        if valid:
            kept.append(Evidence(kind=EvidenceKind(kind), ref=ref))
        else:
            removed.append(f'{kind}:{ref}')
    return _dedupe(kept), removed


def grounded_inconsistencies(fraud, readable_doc_ids):
    """Inconsistencies that cite at least one readable document; the rest are dropped as ungrounded."""
    texts = []
    if fraud is None:
        return texts
    for item in fraud.inconsistencies:
        docs = [d for d in _dedupe(item.document_ids) if d in readable_doc_ids]
        if docs:
            texts.append(f"{item.description.strip()} ({', '.join(docs)})")
    return texts


def build_response(file, retrieved_ids, coverage, fraud, draft, model_name):
    claim_id = file['claim']['claim_id']
    readable = {d['document_id'] for d in file['documents'] if d['text']}
    section = coverage.section.value if coverage else None
    rules, findings, draft_outcome = [], None, None

    if draft is not None:
        evidence, removed = checked_evidence(draft, retrieved_ids, readable)
        rules += [f'CITATION_REMOVED:{r}' for r in removed]
        if evidence and draft.reasoning.strip():
            draft_outcome = draft.outcome
            missing = _dedupe(draft.missing_evidence + (coverage.missing_evidence if coverage else [])
                              + (fraud.missing_evidence if fraud else []))
            findings = ModelFindings(model_name=model_name, draft_outcome=draft.outcome,
                                     reasoning=draft.reasoning.strip(), evidence=evidence,
                                     fraud_inconsistencies=grounded_inconsistencies(fraud, readable),
                                     missing_evidence=missing)
        else:
            rules.append('DRAFT_UNUSABLE')

    facts = repo.code_facts(file)
    escalation_fact = facts.injury_reported or facts.total_loss_threshold_met or facts.vehicle_history_flag

    if not facts.in_policy_period:
        outcome = Outcome.DENY
        if draft_outcome is Outcome.DENY:
            source = DecisionSource.MODEL
        else:
            source = DecisionSource.CODE_RULE
            rules.append('POLICY_PERIOD')
    elif draft_outcome is None:
        outcome, source, findings = Outcome.ESCALATE, DecisionSource.FALLBACK, None
    else:
        outcome, source = draft_outcome, DecisionSource.MODEL
        if outcome is Outcome.APPROVE and escalation_fact:
            outcome, source = Outcome.ESCALATE, DecisionSource.CODE_RULE
            rules.append('NO_APPROVE_WITH_ESCALATION_FACT')
        elif outcome is Outcome.APPROVE and (coverage is None or coverage.covered is not Covered.YES):
            outcome, source = Outcome.ESCALATE, DecisionSource.CODE_RULE
            rules.append('APPROVE_REQUIRES_COVERAGE')

    facts = repo.code_facts(file, section if outcome is Outcome.APPROVE else None)
    return DecisionResponse(claim_id=claim_id, outcome=outcome, decision_source=source, code_facts=facts,
                            model_findings=findings if source is not DecisionSource.FALLBACK else None,
                            retrieved_clause_ids=sorted(retrieved_ids), rules_applied=rules)
