# ClaimSense AI

A claims adjudication co-pilot for a motor insurer, built as a five-week forward-deployed engineering
course capstone. The brief and grading rubric are in `CLAIMSENSE-CAPSTONE.pdf`; read it before planning
a milestone. Milestone 1 (discovery) is done and a development claims viewer exists. The decision pipeline (`pipeline/`) is built and tested offline.

## Fixed constraints (from the brief, not open to design)

- Identity, access control, policy dates and money are plain code. A model never handles them.
- Judgment (coverage wording, fraud reading, draft decision) comes from a model and cites its evidence.
- Synthetic data only.
- The co-pilot recommends `APPROVE`, `DENY`, `REFER_SIU` or `ESCALATE`. A licensed adjuster confirms; it never finalises.

Required stack for later milestones: OpenAI Agents SDK, a searchable policy-clause corpus, an authenticated
data-access service, containers, CI with an evaluation gate, AWS. Python 3.12+.

## Commands

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/uvicorn access.service:app --port 8001   # data-access service (the only reader of claim data)
ACCESS_URL=http://127.0.0.1:8001 .venv/bin/uvicorn app.main:app --reload   # viewer on http://127.0.0.1:8000
python3 scripts/two_user_test.py                   # records the two-user access test (service must be running)
.venv/bin/python -m pytest -q                      # offline: a stand-in model, no key needed
docker compose up --build                          # the whole stack, http://127.0.0.1:8000
.venv/bin/python -m pipeline.evaluate              # evaluation gate; live model, needs OPENAI_API_KEY in .env
python3 scripts/generate_synthetic.py            # rebuild data/generated/
jupyter notebook notebooks/ClaimSense_M1_Discovery.ipynb   # Run All: rebuilds M1 documents and evals
```

The venv is Python 3.12 (Homebrew). Jupyter is not installed.

## Layout

| Path | What it is |
|---|---|
| `data/claimsense_*.csv` | Course example data: 20 claims, 15 policies, 74 document records |
| `data/generated/` | Clause wording and document text, output of `scripts/generate_synthetic.py` |
| `access/` | The data-access boundary: token check, roles, entitlement, audit and the only code that reads claim data |
| `app/` | FastAPI viewer. Holds no claim data; calls `access/` over HTTP with the user's token |
| `pipeline/` | Retrieval, three agents, verifier, runner and the evaluation gate |
| `contracts/` | Typed models for the client systems and the decision response |
| `tests/` | Offline tests; `tests/stubs.py` holds the stand-in models |
| `data/holdout/`, `evals/holdout_cases.jsonl` | Held-out claims and cases, run only after prompts are frozen |
| `evals/m1_seed_cases.jsonl` | 28 seed eval cases with proposed gold labels |
| `docs/charter/`, `DECISIONS.md` | Milestone 1 documents and decision log |
| `notebooks/` | Source of the Milestone 1 documents and evals |

## Editing rules

- **Never edit the three CSVs.** Inconsistencies in them are deliberate test material; record new ones in the open questions.
- **Do not hand-edit generated files.** `DECISIONS.md`, `docs/charter/*.md` and `evals/m1_seed_cases.jsonl` are
  written by the notebook; `data/generated/` by the generator. Change the source and re-run, or the next run
  overwrites your edit. `README.md` and this file are edited by hand.
- New design decisions go in the notebook's `decisions` list (newest last there, newest first in the file),
  dated, with rejected alternatives. Supersede old entries; do not rewrite them.
- Do not change an eval label or `must_not` to make the system pass. Labels follow `ADR-009`.
- The system must never read `evals/` at run time, and prompts must not be tuned to the planted clues.
- Never tune prompts or rules to the held-out cases. Freeze first (`PROMPT_VERSION`), run, report the result.
- Keep `.env` and API keys out of the repo, logs and chat. Never print or read a `.env`.
- Model input is redacted (names, VINs) and agents have no tools. Model output is untrusted until the verifier passes it.

## Access rules (ADR-004, ADR-010, ADR-021 to 023)

- Every route except `/healthz` and the development login needs a valid token. Order on every call: token, role,
  entitlement, audit record, then data. A model is never asked whether a user may see a claim.
- An `adjuster` is entitled to a claim only if they are its `assigned_adjuster`. A `qa_reviewer` reads any claim,
  read-only, with names and VINs masked. An `auditor` reads the audit trail and no claim contents. Any other role
  or user gets nothing (default deny; ADR-022).
- Only `access/` reads claim data. Do not import `access.repository` from `app/` or the agent code
  (`pipeline/evaluate.py`, the offline harness, is the one exception).
- Audit every call, granted or denied, with user, role, action, resource and reason. Never put claim contents
  in the audit trail.
- "Not yours" and "does not exist" give the same response.
- About another claim on the same vehicle, disclose only claim ID, date, days before and the flag.
- Compute vehicle history from the claim records; `prior_claims_12mo` is unreliable.

## Data traps

- `claim_status` and `policy_status` are not ground truth: two claims outside their policy period show Approved.
- 10 documents are `Pending` OCR and have no text.
- The fraud contradictions behind the `REFER_SIU` labels were written into the generated text, so passing
  them does not show general fraud detection.

## Not part of this project

`codebase-*.zip` and `notebook.ipynb` are course reference material for a different client ("Meridian").
`executed.ipynb` is an old copy of the Milestone 1 notebook.

## Viewer limits

Sign-in is a development stand-in: the access service issues a 15 minute signed token for any listed user, with no
password (`CLAIMSENSE_DEV_LOGIN=0` turns it off). Run it on localhost only and replace the issuer with a real
identity provider before any deployment. The audit log is a local file, `logs/audit.jsonl`, written by the access service.

## Git

Work on a branch. Commit or push only when asked.
