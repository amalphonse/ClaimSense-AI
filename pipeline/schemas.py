"""What the models are asked to return.

These are deliberately plain: every field is required and there are no defaults or patterns, which
OpenAI strict structured output needs. The verifier checks the content and maps it into `contracts/`.
"""
from enum import Enum
from typing import List

from pydantic import BaseModel, ConfigDict

from contracts.common import Outcome


class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Section(str, Enum):
    COLLISION = 'COLLISION'
    COMPREHENSIVE = 'COMPREHENSIVE'
    LIABILITY = 'LIABILITY'
    NONE = 'NONE'          # no section of the policy responds to this loss


class Covered(str, Enum):
    YES = 'YES'
    NO = 'NO'
    UNCLEAR = 'UNCLEAR'


class CoverageFinding(Strict):
    section: Section
    covered: Covered
    clause_ids: List[str]          # only IDs from the retrieved clauses
    reasoning: str
    missing_evidence: List[str]


class Inconsistency(Strict):
    description: str
    document_ids: List[str]        # the documents that show it


class FraudFinding(Strict):
    inconsistencies: List[Inconsistency]
    referral_warranted: bool
    reasoning: str
    missing_evidence: List[str]


class EvidenceKind(str, Enum):
    CLAUSE = 'CLAUSE'
    DOCUMENT = 'DOCUMENT'
    CODE_CHECK = 'CODE_CHECK'


class EvidenceRef(Strict):
    kind: EvidenceKind
    ref: str


class DraftDecision(Strict):
    outcome: Outcome
    reasoning: str
    evidence: List[EvidenceRef]
    missing_evidence: List[str]
