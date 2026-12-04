"""Policy administration: read a policy and search its clause wording. Read only."""
from datetime import date
from enum import Enum
from typing import List, Optional

from pydantic import Field, model_validator

from contracts.common import CLAUSE_ID, POLICY_ID, Contract


class CoverageType(str, Enum):
    FULL = 'Full Coverage'
    LIABILITY = 'Liability Only'


class PolicyStatus(str, Enum):
    ACTIVE = 'Active'
    EXPIRED = 'Expired'


class GetPolicyRequest(Contract):
    policy_id: str = Field(pattern=POLICY_ID)


class PolicyRecord(Contract):
    policy_id: str = Field(pattern=POLICY_ID)
    holder_first: str
    holder_last: str
    vehicle_vin: str = Field(min_length=17, max_length=17)
    vehicle_year: int
    vehicle_make: str
    vehicle_model: str
    vehicle_acv_usd: int = Field(gt=0)
    coverage_type: CoverageType
    collision_coverage: bool
    comprehensive_coverage: bool
    collision_deductible_usd: Optional[int] = Field(default=None, ge=0)
    comprehensive_deductible_usd: Optional[int] = Field(default=None, ge=0)
    liability_limit: str = Field(description='As supplied, for example 300000/100000; not interpreted')
    medpay_limit_usd: int = Field(ge=0)
    policy_status: PolicyStatus
    policy_start: date
    policy_end: date

    @model_validator(mode='after')
    def consistent(self):
        if self.policy_end < self.policy_start:
            raise ValueError('policy ends before it starts')
        if self.collision_coverage != (self.collision_deductible_usd is not None):
            raise ValueError('collision deductible must be present exactly when collision is covered')
        if self.comprehensive_coverage != (self.comprehensive_deductible_usd is not None):
            raise ValueError('comprehensive deductible must be present exactly when comprehensive is covered')
        return self


class Clause(Contract):
    clause_id: str = Field(pattern=CLAUSE_ID)
    title: str
    applies_to: List[CoverageType] = Field(min_length=1)
    text: str


class ClauseSearchRequest(Contract):
    coverage_type: CoverageType
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


class ClauseSearchResponse(Contract):
    """The clause IDs here are the only ones a coverage finding may cite (ADR-006)."""
    retrieval_id: str
    clauses: List[Clause]
