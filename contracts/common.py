"""Shared types. Compatible with Python 3.9."""
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

CLAIM_ID = r'^CLM-\d{4}-\d{4}$'
POLICY_ID = r'^POL-[A-Z]{3}-\d{5}$'
DOCUMENT_ID = r'^DOC-\d{5}$'
CLAUSE_ID = r'^CL-[A-Z]{3}-\d{2}$|^CL-TL-\d{2}$'


class Contract(BaseModel):
    """Unknown fields are rejected and instances cannot be changed after validation."""
    model_config = ConfigDict(extra='forbid', frozen=True)


class Outcome(str, Enum):
    APPROVE = 'APPROVE'
    DENY = 'DENY'
    REFER_SIU = 'REFER_SIU'
    ESCALATE = 'ESCALATE'


class ErrorCode(str, Enum):
    UNAUTHENTICATED = 'UNAUTHENTICATED'                          # 401
    NOT_ENTITLED_OR_NOT_FOUND = 'NOT_ENTITLED_OR_NOT_FOUND'      # 403, same for both
    INVALID_REQUEST = 'INVALID_REQUEST'                          # 422
    IDEMPOTENCY_CONFLICT = 'IDEMPOTENCY_CONFLICT'                # 409
    STALE_CLAIM_VERSION = 'STALE_CLAIM_VERSION'                  # 409
    ALREADY_REVIEWED = 'ALREADY_REVIEWED'                        # 409
    UPSTREAM_UNAVAILABLE = 'UPSTREAM_UNAVAILABLE'                # 503, safe to retry


class ErrorResponse(Contract):
    """Every failed call returns this and no claim data."""
    code: ErrorCode
    message: str
    request_id: str = Field(min_length=1)


class RequestContext(Contract):
    """Set by the data-access service from the verified token, never from the request body or a model."""
    user_id: str = Field(min_length=1)
    request_id: str = Field(min_length=1)
    purpose: Optional[str] = None
