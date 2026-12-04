# Milestone 2: statement of work, pricing and architecture

| # | Deliverable (from the brief) | Where | Status |
|---|---|---|---|
| 1 | Statement of work | [statement-of-work.md](statement-of-work.md) | draft |
| 2 | Architecture diagram | [architecture.md](architecture.md) | draft |
| 3 | Pricing model | [pricing.md](pricing.md) | draft |
| 4 | Risk register | [risk-register.md](risk-register.md) | draft |
| 5 | Typed contracts for the three systems | [contracts.md](contracts.md), `contracts/` | draft, tested |
| 6 | Synthetic data shapes | [data-shapes.md](data-shapes.md) | generated, tested |
| 7 | Cloud account provisioned, resources evidenced | none | **not started** |

## Proposed decisions, not yet in `DECISIONS.md`

These wait for the author's review before they are logged.

| Proposed ID | Decision | Main rejected alternative |
|---|---|---|
| ADR-011 | Agents get no tools that read client systems; code passes them one entitled claim file | Lookup tools guarded by a prompt rule |
| ADR-012 | The model drafts; code applies hard rules and marks MODEL, CODE_RULE or FALLBACK; a fallback only escalates | The model applies every rule itself |
| ADR-013 | Contracts are Pydantic models; the draft write is idempotent on claim ID, claim version and pipeline version | Keying on the request body |
| ADR-014 | Host as a Lambda container with S3, DynamoDB, ECR and CloudWatch | ECS Fargate with a load balancer |
| ADR-015 | Fixed build fee plus a monthly run charge | Per-claim pricing |
