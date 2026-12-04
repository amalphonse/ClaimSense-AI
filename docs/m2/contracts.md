# System contracts

*2026-12-03. The code in `contracts/` is the contract; this page explains it. Field tables are in
[data-shapes.md](data-shapes.md). These are proposed interfaces, to confirm with the system owners.*

Every call carries a bearer token. The data-access service derives the user from it, checks entitlement on the
claim, and audits the result. Failures return `ErrorResponse` and no claim data.

## Claims management (read, plus the only write)
| Operation | Input | Output |
|---|---|---|
| `GET /claims/{claim_id}` | `GetClaimRequest` | `GetClaimResponse` |
| `PUT /claims/{claim_id}/draft-decision` | header `Idempotency-Key`, body `DraftDecisionWrite` | `DraftDecisionAck` |
| `PUT /drafts/{draft_id}/review` (adjuster only) | `AdjusterReview` | `AdjusterReviewAck` |

## Policy administration (read only)
| Operation | Input | Output |
|---|---|---|
| `GET /policies/{policy_id}` | `GetPolicyRequest` | `PolicyRecord` |
| `POST /clauses/search` | `ClauseSearchRequest` | `ClauseSearchResponse` |

A policy is readable only through a claim the user is entitled to.

## Document store (read only)
| Operation | Input | Output |
|---|---|---|
| `GET /claims/{claim_id}/documents` | `ListDocumentsRequest` | `ListDocumentsResponse` |
| `GET /claims/{claim_id}/documents/{document_id}` | `GetDocumentRequest` | `DocumentContent` |

A document that does not belong to the claim is refused. A `Pending` document returns no text.

## Idempotency rules: draft decision
The key is `sha256(claim_id, claim_version, pipeline_version)`. `claim_version` is a hash of the inputs.

| Situation | Result |
|---|---|
| New key | 201, `created: true` |
| Same key, same body | 200, `created: false`, same `draft_id`, nothing written |
| Same key, different body | 409 `IDEMPOTENCY_CONFLICT`; the first draft stands |
| New key while a draft is pending | new draft stored; the old one becomes `SUPERSEDED` |
| `claim_version` no longer current | 409 `STALE_CLAIM_VERSION`; re-read and re-run |
| Claim already reviewed | 409 `ALREADY_REVIEWED` |
| Timeout or 503 | safe to retry with the same key and body |

Model output can differ between runs, so a retry must resend the stored body, not generate a new one.

## Idempotency rules: adjuster review
One review per draft, keyed on `draft_id`. Resending the same review returns `created: false`. A different
review of the same draft is a 409 `ALREADY_REVIEWED`. An override requires a reason.

The pipeline's credentials cannot call the review operation, and no operation sets a claim to a final status.

## Decision response
`DecisionResponse` tags code facts and model findings separately, keeps status at
`PENDING_ADJUSTER_CONFIRMATION`, and rejects unretrieved clause citations and hard-rule breaches.
