# Synthetic data shapes

Generated from `contracts/` by `scripts/export_data_shapes.py`. Do not edit by hand.

All data is synthetic. Money is in whole US dollars. Unknown fields are rejected.

## Claims

Source: `data/claimsense_claims.csv`

### ClaimRecord

| Field | Type | Required | Constraints |
|---|---|---|---|
| `claim_id` | string | yes | pattern `^CLM-\d{4}-\d{4}$` |
| `policy_id` | string | yes | pattern `^POL-[A-Z]{3}-\d{5}$` |
| `vehicle_vin` | string | yes | min length `17`, max length `17` |
| `vehicle_year` | integer | yes | >= `1980`, <= `2100` |
| `vehicle_make` | string | yes |  |
| `vehicle_model` | string | yes |  |
| `vehicle_acv_usd` | integer | yes | > `0` |
| `incident_date` | date | yes |  |
| `incident_type` | string | yes |  |
| `incident_description` | string | yes |  |
| `damage_description` | string | yes |  |
| `repair_estimate_usd` | integer | yes | >= `0` |
| `injuries_reported` | boolean | yes |  |
| `police_report_filed` | boolean | yes |  |
| `assigned_adjuster` | string | yes |  |
| `prior_claims_12mo` | integer | yes | >= `0`, Unreliable; history is computed from claim records |
| `fraud_risk_score` | number | yes | >= `0`, <= `1` |
| `claim_status` | ClaimStatus | yes |  |
| `created_at` | date-time | yes |  |

### VehicleHistoryEntry

| Field | Type | Required | Constraints |
|---|---|---|---|
| `claim_id` | string | yes | pattern `^CLM-\d{4}-\d{4}$` |
| `incident_date` | date | yes |  |
| `days_before` | integer | yes | > `0` |
| `flagged` | boolean | yes |  |

- **ClaimStatus:** `Approved`, `Under Investigation`, `Pending Review`, `Escalated`

## Policies

Source: `data/claimsense_policies.csv, data/generated/policy_clauses.jsonl`

### PolicyRecord

| Field | Type | Required | Constraints |
|---|---|---|---|
| `policy_id` | string | yes | pattern `^POL-[A-Z]{3}-\d{5}$` |
| `holder_first` | string | yes |  |
| `holder_last` | string | yes |  |
| `vehicle_vin` | string | yes | min length `17`, max length `17` |
| `vehicle_year` | integer | yes |  |
| `vehicle_make` | string | yes |  |
| `vehicle_model` | string | yes |  |
| `vehicle_acv_usd` | integer | yes | > `0` |
| `coverage_type` | CoverageType | yes |  |
| `collision_coverage` | boolean | yes |  |
| `comprehensive_coverage` | boolean | yes |  |
| `collision_deductible_usd` | integer or null | no | >= `0` |
| `comprehensive_deductible_usd` | integer or null | no | >= `0` |
| `liability_limit` | string | yes | As supplied, for example 300000/100000; not interpreted |
| `medpay_limit_usd` | integer | yes | >= `0` |
| `policy_status` | PolicyStatus | yes |  |
| `policy_start` | date | yes |  |
| `policy_end` | date | yes |  |

### Clause

| Field | Type | Required | Constraints |
|---|---|---|---|
| `clause_id` | string | yes | pattern `^CL-[A-Z]{3}-\d{2}$\|^CL-TL-\d{2}$` |
| `title` | string | yes |  |
| `applies_to` | list of CoverageType | yes |  |
| `text` | string | yes |  |

- **CoverageType:** `Full Coverage`, `Liability Only`
- **PolicyStatus:** `Active`, `Expired`

## Documents

Source: `data/claimsense_documents.csv, data/generated/documents.jsonl`

### DocumentRecord

| Field | Type | Required | Constraints |
|---|---|---|---|
| `document_id` | string | yes | pattern `^DOC-\d{5}$` |
| `claim_id` | string | yes | pattern `^CLM-\d{4}-\d{4}$` |
| `document_type` | DocumentType | yes |  |
| `description` | string | yes |  |
| `upload_date` | date | yes |  |
| `page_count` | integer | yes | >= `1` |
| `ocr_status` | OcrStatus | yes |  |
| `uploaded_by` | string | yes |  |

### DocumentContent

| Field | Type | Required | Constraints |
|---|---|---|---|
| `record` | DocumentRecord | yes |  |
| `text` | string or null | no |  |

- **DocumentType:** `FNOL_FORM`, `DAMAGE_PHOTOS`, `REPAIR_ESTIMATE`, `WITNESS_STATEMENT`, `POLICE_REPORT`, `MEDICAL_REPORT`, `RENTAL_RECEIPT`
- **OcrStatus:** `Completed`, `Pending`
