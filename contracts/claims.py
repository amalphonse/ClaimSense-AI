"""Claims management: read a claim, write a draft decision, record the adjuster's review."""
import hashlib
from datetime import date, datetime
from enum import Enum
from typing import List, Optional

from pydantic import Field, model_validator

from contracts.common import CLAIM_ID, POLICY_ID, Contract, Outcome
from contracts.decision import DecisionSource, Evidence


class ClaimStatus(str, Enum):
    APPROVED = 'Approved'
    UNDER_INVESTIGATION = 'Under Investigation'
    PENDING_REVIEW = 'Pending Review'
    ESCALATED = 'Escalated'


class GetClaimRequest(Contract):
    claim_id: str = Field(pattern=CLAIM_ID)


class ClaimRecord(Contract):
    claim_id: str = Field(pattern=CLAIM_ID)
    policy_id: str = Field(pattern=POLICY_ID)
    vehicle_vin: str = Field(min_length=17, max_length=17)
    vehicle_year: int = Field(ge=1980, le=2100)
    vehicle_make: str
    vehicle_model: str
    vehicle_acv_usd: int = Field(gt=0)
    incident_date: date
    incident_type: str
    incident_description: str
    damage_description: str
    repair_estimate_usd: int = Field(ge=0)
    injuries_reported: bool
    police_report_filed: bool
    assigned_adjuster: str
    prior_claims_12mo: int = Field(ge=0, description='Unreliable; history is computed from claim records')
    fraud_risk_score: float = Field(ge=0, le=1)
    claim_status: ClaimStatus
    created_at: datetime


class VehicleHistoryEntry(Contract):
    """All that is disclosed about another claim on the same vehicle (ADR-010)."""
    claim_id: str = Field(pattern=CLAIM_ID)
    incident_date: date
    days_before: int = Field(gt=0)
    flagged: bool


class GetClaimResponse(Contract):
    claim: ClaimRecord
    claim_version: str = Field(description='Hash of the claim, policy and document inputs')
    vehicle_history: List[VehicleHistoryEntry]


class DraftStatus(str, Enum):
    PENDING = 'PENDING_ADJUSTER_CONFIRMATION'
    SUPERSEDED = 'SUPERSEDED'
    REVIEWED = 'REVIEWED'


def idempotency_key(claim_id: str, claim_version: str, pipeline_version: str) -> str:
    """The same inputs run through the same pipeline give the same key."""
    joined = '\x1f'.join((claim_id, claim_version, pipeline_version))
    return hashlib.sha256(joined.encode('utf-8')).hexdigest()


class DraftDecisionWrite(Contract):
    """The only write into claims management. It cannot finalise a claim."""
    claim_id: str = Field(pattern=CLAIM_ID)
    claim_version: str = Field(min_length=1)
    pipeline_version: str = Field(min_length=1)
    outcome: Outcome
    decision_source: DecisionSource
    reasoning: str = Field(min_length=1)
    evidence: List[Evidence] = Field(min_length=1)

    def key(self) -> str:
        return idempotency_key(self.claim_id, self.claim_version, self.pipeline_version)


class DraftDecisionAck(Contract):
    draft_id: str
    idempotency_key: str
    created: bool = Field(description='False when this was a replay and nothing new was written')
    status: DraftStatus


class ReviewAction(str, Enum):
    CONFIRM = 'CONFIRM'
    OVERRIDE = 'OVERRIDE'


class AdjusterReview(Contract):
    """Recorded only from a signed-in adjuster. The pipeline has no permission to call this."""
    draft_id: str = Field(min_length=1)
    action: ReviewAction
    final_outcome: Outcome
    override_reason: Optional[str] = None

    @model_validator(mode='after')
    def override_needs_reason(self):
        if self.action is ReviewAction.OVERRIDE and not (self.override_reason or '').strip():
            raise ValueError('an override needs a reason')
        return self


class AdjusterReviewAck(Contract):
    draft_id: str
    reviewed_by: str
    reviewed_at: datetime
    created: bool
