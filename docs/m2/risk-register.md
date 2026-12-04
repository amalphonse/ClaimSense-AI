# Risk register

*2026-12-03. Likelihood and impact: Low, Medium, High. Reviewed at the end of each week.*

| # | Risk | Likelihood | Impact | Mitigation | Early warning | Owner |
|---|---|---|---|---|---|---|
| R1 | **Prompt injection** in a claimant document changes the outcome or asks for other records | High | High | Agents get no data-access tools; document text is passed as data; strict typed output; code rules override the draft (proposed ADR-011, ADR-012); injection cases in the CI gate | An injection case changes outcome or wording | FDE |
| R2 | **Unentitled data exposure** through an unguarded route, a log line or vehicle history | Medium | High | One data-access service; entitlement before any read; a test that calls every route without and with the wrong token; limited history fields (ADR-010); no document text in logs | A route without an entitlement test; claim text found in logs | FDE, CISO |
| R3 | **Source records are incomplete or contradict each other**, so drafts are confidently wrong. Already seen: approvals outside the policy period, missing police reports, 10 documents awaiting OCR | High | High | Dates and history computed in code; missing and pending evidence stated in every response; conflicts escalate; open questions raised with the client | Rising override rate; findings citing absent documents | Head of Claims |
| R4 | **Evaluation overstates quality.** All 20 claims are in the eval set and the fraud clues were written by us | High | High | Hold out new cases the prompts never see; a second author for fraud cases; report results per class; adjusters review a pilot sample; never tune prompts to a clue | Held-out score well below suite score | FDE, Claims QA Lead |
| R5 | **Environment and schedule slip.** AWS account, API key and quota are not yet set up; the local machine has Python 3.9 where 3.12 is required | High | Medium | Provision account with a budget alarm now; install Python 3.12 and AWS CLI; run in containers; deploy a hello-world service before agent work | No deployed endpoint by the start of week 3 | FDE |

**Residual position.** R1 and R2 are controlled by structure, not by instructions to the model. R4 cannot be
removed with the example data alone, and should be stated to the client with any accuracy figure.
