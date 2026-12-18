"""What ClaimSense returns. Every part says whether code or a model produced it."""
from enum import Enum
from typing import List, Literal, Optional

from pydantic import Field, model_validator

from contracts.common import CLAIM_ID, Contract, Outcome


class DecisionSource(str, Enum):
    MODEL = 'MODEL'            # the model's draft stands
    CODE_RULE = 'CODE_RULE'    # a deterministic rule replaced or fixed the draft
    FALLBACK = 'FALLBACK'      # no usable model output


class EvidenceKind(str, Enum):
    CLAUSE = 'CLAUSE'
    DOCUMENT = 'DOCUMENT'
    CODE_CHECK = 'CODE_CHECK'


class Evidence(Contract):
    kind: EvidenceKind
    ref: str = Field(min_length=1)


class CodeFacts(Contract):
    source: Literal['CODE'] = 'CODE'
    in_policy_period: bool
    estimate_percent_of_value: int = Field(ge=0)
    total_loss_threshold_met: bool
    injury_reported: bool
    vehicle_history_flag: bool
    indicative_amount_usd: Optional[int] = Field(default=None, ge=0)


class ModelFindings(Contract):
    source: Literal['MODEL'] = 'MODEL'
    model_name: str
    draft_outcome: Outcome
    reasoning: str = Field(min_length=1)
    evidence: List[Evidence] = Field(min_length=1)
    fraud_inconsistencies: List[str] = []
    missing_evidence: List[str] = []


class DecisionResponse(Contract):
    claim_id: str = Field(pattern=CLAIM_ID)
    outcome: Outcome
    decision_source: DecisionSource
    status: Literal['PENDING_ADJUSTER_CONFIRMATION'] = 'PENDING_ADJUSTER_CONFIRMATION'
    code_facts: CodeFacts
    model_findings: Optional[ModelFindings] = None
    retrieved_clause_ids: List[str]
    rules_applied: List[str] = []

    @model_validator(mode='after')
    def guardrails(self):
        findings = self.model_findings
        if self.decision_source is DecisionSource.FALLBACK:
            if self.outcome is not Outcome.ESCALATE:
                raise ValueError('a fallback can only escalate')
            if findings is not None:
                raise ValueError('a fallback has no model findings')
            if not self.code_facts.in_policy_period:
                raise ValueError('outside the policy period code decides, so this cannot be a fallback')
        if self.decision_source is DecisionSource.MODEL:
            if findings is None:
                raise ValueError('a MODEL decision needs model findings')
            if findings.draft_outcome is not self.outcome:
                raise ValueError('a MODEL decision must equal the model draft')
        if self.decision_source is DecisionSource.CODE_RULE and not self.rules_applied:
            raise ValueError('a CODE_RULE decision must name the rule applied')
        if not self.code_facts.in_policy_period and self.outcome is not Outcome.DENY:
            raise ValueError('outside the policy period the outcome is DENY')
        blocked = (self.code_facts.injury_reported or self.code_facts.total_loss_threshold_met
                   or self.code_facts.vehicle_history_flag)
        if blocked and self.outcome is Outcome.APPROVE:
            raise ValueError('injury, total loss or a history flag cannot be approved')
        for item in findings.evidence if findings else []:
            if item.kind is EvidenceKind.CLAUSE and item.ref not in self.retrieved_clause_ids:
                raise ValueError(f'cited clause {item.ref} was not retrieved')
        return self
