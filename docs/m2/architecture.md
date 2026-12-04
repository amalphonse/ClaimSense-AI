# Solution architecture

*2026-12-03. Design for weeks 3 to 5. Only the claims viewer exists today.*

**Reading the diagram:** blue boxes are deterministic code, orange boxes are model judgment, grey boxes are
client systems and people. Only the orange boxes can be wrong in ways code cannot test exactly.

## Runtime data flow

```mermaid
flowchart TB
  adj([Licensed adjuster]):::ext
  cms[(Claims management)]:::ext
  pas[(Policy administration)]:::ext
  docs[(Document store)]:::ext

  subgraph CODE["DETERMINISTIC CODE"]
    api["Web app and API<br/>authentication"]:::code
    das["Data-access service<br/>entitlement, vehicle history"]:::code
    facts["Fact engine<br/>dates, ratios, money"]:::code
    ret["Clause retrieval"]:::code
    ver["Verifier<br/>schema, citations, rules, fallback"]:::code
    audit[("Audit trail")]:::code
  end

  subgraph MODEL["MODEL JUDGMENT (OpenAI Agents SDK)"]
    cov["Coverage agent"]:::model
    frd["Fraud agent"]:::model
    dec["Decision agent"]:::model
  end

  adj -->|"1 claim ID and token"| api
  api -->|"2 verified user and claim ID"| das
  das -->|"3 read claim by ID"| cms
  das -->|"4 read policy by ID"| pas
  das -->|"5 list and fetch documents"| docs
  das -->|"6 user, action, resource, result"| audit
  das -->|"7 entitled claim file"| facts
  pas -->|"8 clause wording export"| ret
  ret -->|"9 retrieved clauses with IDs"| cov
  facts -->|"10 loss description, cover type"| cov
  facts -->|"11 narrative, documents, fraud score"| frd
  facts -->|"12 code facts"| dec
  cov -->|"13 coverage finding with clause IDs"| dec
  frd -->|"14 inconsistencies with document IDs"| dec
  dec -->|"15 typed draft decision"| ver
  facts -->|"16 facts that constrain the outcome"| ver
  ret -->|"17 retrieved clause IDs"| ver
  ver -->|"18 checked decision"| api
  ver -->|"19 idempotent draft write"| das
  das -->|"20 draft, pending confirmation"| cms
  api -->|"21 decision, reasoning, evidence"| adj
  adj -->|"22 confirm or override"| api
  api -->|"23 review and reason"| das

  classDef code fill:#dbeafe,stroke:#1d4ed8,color:#111
  classDef model fill:#ffedd5,stroke:#c2410c,color:#111
  classDef ext fill:#f3f4f6,stroke:#6b7280,color:#111
```

Flows 6 and 19 to 23 also cover refusals: an unentitled request stops at step 2, returns no claim data and is
audited. No agent is invoked.

## The boundary

| Step | Code | Model |
|---|---|---|
| Identity, entitlement, audit | all | none |
| Policy period, value ratio, vehicle history, amounts | all | none |
| Coverage | retrieves clauses; rejects unretrieved citations | reads the wording against the loss; names the cover section |
| Fraud | passes the score as one input | reads the account across documents and cites them |
| Injury and total loss | injury flag and ratio | reads injury indicators in documents |
| Draft decision | applies hard rules and fallback | drafts outcome and reasoning |
| Money | picks the deductible for the named section and subtracts | none |
| Finalisation | none; only the adjuster's review | none |

Hard rules (proposed ADR-012): outside the policy period is `DENY`; injury, a total-loss ratio or a history flag can
never be `APPROVE`; if the model is unavailable or its output fails a check, the result is `ESCALATE` marked
`FALLBACK`. The response records `MODEL`, `CODE_RULE` or `FALLBACK` and keeps the model's draft.

## Controls on model input
- Agents have **no tools that read client systems**. They receive one entitled claim file (proposed ADR-011).
- Document text is delimited and treated as data, never as instructions.
- Policyholder names, VINs and other claims are left out of model input where judgment does not need them.

## Deployment and change control

```mermaid
flowchart LR
  dev["Developer commit"] -->|"A push"| ci["CI: tests and evaluation gate"]
  ci -->|"B image, only if gate passes"| ecr["Container registry (ECR)"]
  ecr -->|"C deploy a numbered version"| fn["Lambda container: web app and pipeline"]
  user([Adjuster browser]) -->|"D HTTPS"| fn
  fn -->|"E minimised claim file"| llm["OpenAI API"]
  llm -->|"F typed output"| fn
  fn -->|"G read synthetic records"| s3[("S3")]
  fn -->|"H audit records and drafts"| ddb[("DynamoDB")]
  sec["Secrets Manager"] -->|"I API key at start"| fn
  fn -->|"J logs and metrics"| cw["CloudWatch dashboard and alarm"]
  cw -->|"K alarm notification"| ops([Operator])
  ops -->|"L roll back to previous version"| fn
```

For the capstone, S3 stands in for the three client systems behind the data-access service. The service is a
separate module with its own authorisation so it can later be deployed on its own.

| Concern | Choice |
|---|---|
| Hosting | Lambda container behind an HTTPS function URL (proposed ADR-014) |
| Retrieval | keyword search filtered by cover type; 10 clauses do not need a vector database |
| Observability | error rate, call volume, p95 latency; alarm on error rate |
| Recovery | point the live alias back to the previous version |
| Latency budget | p95 120 s: gather under 5 s, coverage and fraud in parallel, then decision |
