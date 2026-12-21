# Two-user access test

*Recorded 2026-12-21 21:54 UTC against `http://127.0.0.1:8001`. Synthetic data. Tokens show only their first characters and long text is shortened.*

Claim `CLM-2024-1800` is assigned to **alice**. Bob is a different adjuster. Both ask for the same claim.

## 1. alice signs in

**Request**

```http
POST /token

{"user": "alice"}
```

**Response: 200**

```json
{
  "token": "eyJhbGciOiJIUz…",
  "user": "alice",
  "role": "adjuster",
  "expires_in": 900
}
```

## 2. bob signs in

**Request**

```http
POST /token

{"user": "bob"}
```

**Response: 200**

```json
{
  "token": "eyJhbGciOiJIUz…",
  "user": "bob",
  "role": "adjuster",
  "expires_in": 900
}
```

## 3. auditor signs in

**Request**

```http
POST /token

{"user": "avery"}
```

**Response: 200**

```json
{
  "token": "eyJhbGciOiJIUz…",
  "user": "avery",
  "role": "auditor",
  "expires_in": 900
}
```

## 4. alice requests her own claim

**Request**

```http
GET /claims/CLM-2024-1800
Authorization: Bearer eyJhbGciOiJIUz…
```

**Response: 200**

```json
{
  "claim": {
    "claim_id": "CLM-2024-1800",
    "policy_id": "POL-TXA-88000",
    "vehicle_vin": "4T1BF1FK5MU500123",
    "vehicle_year": "2021",
    "vehicle_make": "Toyota",
    "vehicle_model": "Camry",
    "vehicle_acv_usd": "24500",
    "incident_date": "2024-02-14",
    "incident_type": "Parking lot collision",
    "incident_description": "Claimant reversed out of space; struck by another vehicle. Other driver admitted fault at scene.",
    "damage_description": "Rear bumper assembly, trunk lid, rear parking sensors",
    "repair_estimate_usd": "3200",
    "injuries_reported": "No",
    "police_report_filed": "Yes",
    "assigned_adjuster": "alice",
    "prior_claims_12mo": "0",
    "fraud_risk_score": "0.05",
    "claim_status": "Approved",
    "created_at": "2024-02-14T08:00:00Z"
  },
  "policy": {
    "policy_id": "POL-TXA-88000",
    "holder_first": "James",
    "holder_last": "Morrison",
    "vehicle_vin": "4T1BF1FK5MU500123",
    "vehicle_year": "2021",
    "vehicle_make": "Toyota",
    "vehicle_model": "Camry",
    "vehicle_acv_usd": "24500",
    "coverage_type": "Full Coverage",
    "collision_coverage": "Yes",
    "comprehensive_coverage": "Yes",
    "collision_deductible_usd": "500",
    "comprehensive_deductible_usd": "500",
    "liability_limit": "300000/100000",
    "medpay_limit_usd": "5000",
    "policy_status": "Active",
    "policy_start": "2023-04-25",
    "policy_end": "2024-04-25"
  },
  "documents": [
    {
      "document_id": "DOC-00001",
      "claim_id": "CLM-2024-1800",
      "document_type": "FNOL_FORM",
      "description": "First Notice of Loss — claimant intake form",
      "upload_date": "2024-02-14",
      "page_count": "2",
      "ocr_status": "Completed",
      "uploaded_by": "alice",
      "text": "First Notice of Loss — claimant intake form. Claim CLM-2024-1800, policy POL-TXA-88000. Policyholder: James Morrison. Vehicle: 2021 Toyota C …[shortened in this record]"
    },
    {
      "document_id": "DOC-00002",
      "claim_id": "CLM-2024-1800",
      "document_type": "WITNESS_STATEMENT",
      "description": "Written statement from third-party witness",
      "upload_date": "2024-02-14",
      "page_count": "2",
      "ocr_status": "Completed",
      "uploaded_by": "alice",
      "text": "Written statement from third-party witness. Claim CLM-2024-1800, policy POL-TXA-88000. Policyholder: James Morrison. Vehicle: 2021 Toyota Ca …[shortened in this record]"
    },
    {
      "document_id": "DOC-00074",
      "claim_id": "CLM-2024-1800",
      "document_type": "DAMAGE_PHOTOS",
      "description": "Claimant photographs of rear-end damage",
      "upload_date": "2024-02-14",
      "page_count": "8",
      "ocr_status": "Completed",
      "uploaded_by": "alice",
      "text": "Claimant photographs of rear-end damage. Claim CLM-2024-1800, policy POL-TXA-88000. Policyholder: James Morrison. Vehicle: 2021 Toyota Camry …[shortened in this record]"
    },
    {
      "document_id": "DOC-00072",
      "claim_id": "CLM-2024-1800",
      "document_type": "POLICE_REPORT",
      "description": "Municipal police report for parking-lot collision",
      "upload_date": "2024-02-15",
      "page_count": "3",
      "ocr_status": "Completed",
      "uploaded_by": "alice",
      "text": "Municipal police report for parking-lot collision. Claim CLM-2024-1800, policy POL-TXA-88000. Policyholder: James Morrison. Vehicle: 2021 To …[shortened in this record]"
    },
    {
      "document_id": "DOC-00073",
      "claim_id": "CLM-2024-1800",
      "document_type": "REPAIR_ESTIMATE",
      "description": "Licensed body shop estimate — rear bumper and trunk lid",
      "upload_date": "2024-02-16",
      "page_count": "4",
      "ocr_status": "Completed",
      "uploaded_by": "alice",
      "text": "Licensed body shop estimate — rear bumper and trunk lid. Claim CLM-2024-1800, policy POL-TXA-88000. Policyholder: James Morrison. Vehicle: 2 …[shortened in this record]"
    }
  ],
  "clauses": [
    {
      "clause_id": "CL-PER-01",
      "title": "Policy period",
      "applies_to": [
        "Full Coverage",
        "Liability Only"
      ],
      "text": "We cover a loss only if it happens on or between the policy start date and the policy end date shown in the schedule."
    },
    {
      "clause_id": "CL-LIA-01",
      "title": "Liability to others",
      "applies_to": [
        "Full Coverage",
        "Liability Only"
      ],
      "text": "We pay for bodily injury and property damage to others for which an insured person is legally responsible, up to the liability limit shown i …[shortened in this record]"
    },
    {
      "clause_id": "CL-COL-01",
      "title": "Collision",
      "applies_to": [
        "Full Coverage"
      ],
      "text": "We pay for direct damage to the insured vehicle caused by collision with another vehicle or object, or by overturning. This includes parked- …[shortened in this record]"
    },
    {
      "clause_id": "CL-CMP-01",
      "title": "Comprehensive (other than collision)",
      "applies_to": [
        "Full Coverage"
      ],
      "text": "We pay for direct damage to or loss of the insured vehicle caused by theft, carjacking, vandalism, fire, hail, windstorm, flood, falling obj …[shortened in this record]"
    },
    {
      "clause_id": "CL-DED-01",
      "title": "Deductible",
      "applies_to": [
        "Full Coverage"
      ],
      "text": "Each collision or comprehensive payment is reduced by the matching deductible shown in the schedule."
    },
    {
      "clause_id": "CL-TL-01",
      "title": "Total loss review",
      "applies_to": [
        "Full Coverage"
      ],
      "text": "Where the repair estimate is 70% or more of the actual cash value of the vehicle, the claim goes to total loss review before any repair is a …[shortened in this record]"
    },
    {
      "clause_id": "CL-MED-01",
      "title": "Medical payments",
      "applies_to": [
        "Full Coverage"
      ],
      "text": "We pay reasonable medical expenses for occupants of the insured vehicle injured in an accident, up to the medical payments limit shown in th …[shortened in this record]"
    },
    {
      "clause_id": "CL-POL-01",
      "title": "Police reporting",
      "applies_to": [
        "Full Coverage",
        "Liability Only"
      ],
      "text": "Theft and carjacking must be reported to the police promptly and the report reference given to us. For other losses a police report supports …[shortened in this record]"
    },
    {
      "clause_id": "CL-FRD-01",
      "title": "Accurate account and cooperation",
      "applies_to": [
        "Full Coverage",
        "Liability Only"
      ],
      "text": "The insured must give a truthful and complete account of the loss and cooperate with our enquiries. Material inconsistencies may be referred …[shortened in this record]"
    }
  ],
  "facts": {
    "in_period": true,
    "estimate_percent": 13,
    "high_value": false,
    "threshold": 70,
    "history": [
      {
        "claim_id": "CLM-2024-2895",
        "incident_date": "2024-01-27",
        "days_before": 18,
        "flagged": false
      }
    ]
  }
}
```

## 5. bob requests the same claim

**Request**

```http
GET /claims/CLM-2024-1800
Authorization: Bearer eyJhbGciOiJIUz…
```

**Response: 403**

```json
{
  "detail": "Access refused."
}
```

## 6. bob requests a claim that does not exist

**Request**

```http
GET /claims/CLM-0000-0000
Authorization: Bearer eyJhbGciOiJIUz…
```

**Response: 403**

```json
{
  "detail": "Access refused."
}
```

## 7. no token requests the same claim

**Request**

```http
GET /claims/CLM-2024-1800
```

**Response: 401**

```json
{
  "detail": "Authentication required."
}
```

## Audit trail for this run

Read by the auditor. Every call above appears once, granted or denied, with user, action and resource. No claim contents are recorded.

| Time | User | Role | Action | Resource | Result | Reason |
|---|---|---|---|---|---|---|
| 21:54:53.322 | alice | adjuster | view_claim | CLM-2024-1800 | GRANTED | OK |
| 21:54:53.324 | bob | adjuster | view_claim | CLM-2024-1800 | DENIED | NOT_ENTITLED |
| 21:54:53.326 | bob | adjuster | view_claim | CLM-0000-0000 | DENIED | NOT_ENTITLED |
| 21:54:53.327 | unknown |  | view_claim | CLM-2024-1800 | DENIED | NO_TOKEN |
