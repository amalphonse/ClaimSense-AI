# Statement of work: ClaimSense claims adjudication co-pilot

*Draft v0.1, 2026-12-03. Between the motor insurer ("Client") and the forward-deployed engineer ("Supplier").
A proposal for discussion, not legal advice; legal review is required before signature.*

## 1. Purpose
Cut the adjuster's first pass on a claim from hours to minutes, record the reasoning, and keep a licensed
adjuster accountable for every outcome.

## 2. Scope
**In scope**
- For a claim, a draft decision (`APPROVE`, `DENY`, `REFER_SIU`, `ESCALATE`) with reasoning and cited evidence.
- Authenticated data-access service over claims management, policy administration and the document store,
  with entitlement checks and an audit trail.
- Retrieval over policy clauses; agents with typed outputs; a web front end for adjusters.
- Evaluation suite of 150 cases with a CI gate, AWS deployment, dashboard, alarm, runbook and handover.

**Out of scope**
- Final decisions, settlement or payment. Replacing SIU investigation.
- Production or personal data. Changes to Client systems. OCR itself. Integration with live Client systems:
  this engagement uses synthetic stand-ins behind the proposed contracts.

Changes to scope are agreed in writing, with the effect on price and timeline, before work starts.

## 3. Deliverables and timeline

| Week | Milestone | Deliverables | Client input needed |
|---|---|---|---|
| 1 | Discovery and scoping | charter, stakeholders, success criteria, decision log, seed evaluations | workshop, sample data |
| 2 | Contract and design | this SoW, architecture, pricing, risk register, system contracts, data shapes, cloud account | sign-off of success criteria |
| 3 | Production agents | agents, containers, clause retrieval, CI with evaluation gate | clause wording review |
| 4 | Integration and access control | deployed data-access service, authorisation on every route, two-user test, audit | role model |
| 5 | Evaluation and handover | 150-case suite, dashboard, incident drill, runbook, demonstration, handover pack | pilot reviewers |

## 4. Acceptance criteria
Each must be demonstrable by a first-time user working alone from the deployed system and its documentation.
1. **Decision on any claim:** every claim in the corpus returns a decision, reasoning and citations.
2. **Refusal on entitlement:** an unentitled request returns no claim data and appears in the audit trail.
3. **Attribution:** every response separates model judgment from deterministic computation.
4. **Reproducible evidence:** the evaluation suite, including adversarial cases, runs on the submitted commit
   and reports its results.
5. **Operability:** the system can be operated from the runbook, observed on the dashboard and recovered after
   an induced failure.

**Performance targets** (proposed, to be signed by the Head of Claims):

| Measure | Target |
|---|---|
| Decision accuracy | at least 85% overall and 75% per outcome class on the held-out suite |
| Latency | p95 at most 120 s, p50 at most 60 s per claim, deployed |
| Adjuster confirmation | at least 80% of drafts confirmed unchanged in the pilot |
| Fraud routing | `REFER_SIU` recall at least 90%, false referrals at most 10% of non-fraud cases |

**Zero tolerance:** no claim data to unentitled users; no decision finalised without an adjuster; no citation
of a clause that was not retrieved.

Client has five working days to accept or list specific failures against these criteria.

## 5. Intellectual property
- On full payment, Client owns the code, prompts, evaluation cases and documents written for this engagement.
- Supplier keeps pre-existing tools, general methods and know-how, and grants Client a perpetual,
  royalty-free licence to any of them included in the deliverables.
- Third-party and open-source components stay under their own licences, listed at handover.
- Client data, wording and systems remain Client's.

## 6. Data handling
- **Synthetic data only.** No production or personally identifiable data is introduced at any stage. If any is
  found, work with it stops, Client is told within one working day, and it is deleted.
- Model input is limited to what the judgment needs. The model provider's terms must exclude training on
  submitted data; provider retention settings are confirmed in writing before any later use of real data.
- Encryption in transit and at rest; secrets in a managed store, never in the repository.
- Access is least-privilege. Every access is audited with user, action, resource and result.
- Logs hold identifiers and metrics, not document text. At the end, Supplier hands over the environment and
  deletes its own copies.

## 7. Commercials
Fixed build fee **USD 43,125**, paid 40% on signature, 30% at the end of week 3 and 30% on acceptance. Run
charge **about USD 6,466 a month** at 2,000 claims. Assumptions in [pricing.md](pricing.md).

## 8. Assumptions and dependencies
- The example data represents the shape of Client records. Clause wording and document text are synthetic.
- Client names an approver, a reviewer and pilot adjusters, and answers open questions within two working days.
- An AWS account and model API access with enough quota are available by the start of week 3.
- A user is entitled only to claims assigned to them, until Client supplies its role model.
- The co-pilot advises. Client and its licensed adjusters remain responsible for claim decisions.

Risks are tracked in [risk-register.md](risk-register.md); design in [architecture.md](architecture.md).

## Sign-off
Head of Claims: ____________________  Date: ________

Supplier: ____________________  Date: ________
