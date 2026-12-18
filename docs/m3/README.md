# Milestone 3: working pipeline under change control

*Status 2026-12-12: built, tested offline and run live on `gpt-4.1-mini` (OpenRouter). The CI run and AWS push are still to do.*

## Live results (prompts frozen at `2026-12-11.1`)

| Run | Cases | Accuracy | Gate |
|---|---|---|---|
| Seed, `gpt-6-luna` | 28 | 71% | fail |
| Seed, `gpt-4.1-mini`, run 1 | 28 | 100% | pass |
| Seed, `gpt-4.1-mini`, run 2 | 28 | 93% | fail (REFER_SIU recall 75%) |
| Seed, `gpt-4.1-mini`, run 3 | 28 | 96% | fail (REFER_SIU recall 75%) |
| Held-out, `gpt-4.1-mini` | 8 | 100% | pass |

| Seed, `gpt-4.1-mini`, three agreeing passes, run 1 | 28 | 96% | fail (REFER_SIU recall 75%) |
| Seed, `gpt-4.1-mini`, three agreeing passes, run 2 | 28 | 96% | fail (same case) |
| Held-out, three agreeing passes | 8 | 100% | pass |

| Seed after relabelling `EV-012` (ADR-020), run 1 | 28 | 100% | pass |
| Seed after relabelling `EV-012` (ADR-020), run 2 | 28 | 100% | pass |

Single passes varied between runs (ADR-018). Each claim now runs three passes and any disagreement is escalated to
a human (ADR-019), so the two runs match. The one miss is `EV-012`, which now always escalates instead of
referring. On 2026-12-17 the label was changed to `ESCALATE` (ADR-020), after the results were seen, so the
seed pass is partly post-hoc and the seed `REFER_SIU` result rests on three cases. Ask the Head of Claims to
confirm the label. Held-out was run twice with identical prompts: the first
run crashed while writing its report, before any result was seen. See ADR-018.

## How to run

```bash
cp .env.example .env            # then put your OPENAI_API_KEY in .env (git ignores it)
docker compose up --build       # one command; open http://127.0.0.1:8000
docker compose run --rm app python -m pipeline.evaluate     # the evaluation gate, seed cases
CLAIMSENSE_DATA_DIR=data/holdout docker compose run --rm -e CLAIMSENSE_DATA_DIR app \
  python -m pipeline.evaluate --cases evals/holdout_cases.jsonl --out reports/holdout
```

Without a key everything still starts, and every decision is labelled `FALLBACK`.

## How a decision is made

1. Entitlement and audit in code. A refusal runs no agent and sends nothing to a model.
2. Code computes the facts (period, value ratio, injury, vehicle history) and retrieves clauses.
3. Coverage and fraud agents run in parallel; the decision agent drafts from their findings.
   Agents have no tools, see one entitled file, and get names and VINs redacted.
4. The verifier removes citations that were not retrieved, applies the hard rules and labels the result.

| Source | Meaning |
|---|---|
| `MODEL` | the model's draft stands |
| `CODE_RULE` | a deterministic rule produced or changed the outcome (the model's draft is kept beside it) |
| `FALLBACK` | no usable model output; always `ESCALATE` |

Hard rules: outside the policy period is `DENY`; injury, a total-loss ratio or a vehicle-history flag can never
be `APPROVE`; `APPROVE` needs the coverage finding to say covered.

## Evaluation gate (thresholds from the success criteria)
Overall accuracy at least 85%; each outcome class at least 75%; `REFER_SIU` recall at least 90% with false
referrals at most 10%; p95 latency at most 120 s; zero guardrail breaches; **zero `FALLBACK` results**. Citation
recall is reported but not gated.

## Held-out set
`evals/holdout_cases.jsonl` with `data/holdout/`: 8 new claims, two per outcome. **Process rule:** prompts and
rules are frozen (`PROMPT_VERSION` in `pipeline/prompts.py`) before the first held-out run, and a failure there
is reported, not fixed by editing prompts to the case. The claims and their labels were written by the same
author as the prompts, so an independent review is still wanted.

## Evidence checklist

| Deliverable | Evidence | Status |
|---|---|---|
| Agents on the Agents SDK, strict typed output | `pipeline/agents.py`, `pipeline/schemas.py`; schemas accepted in strict mode | built |
| Containers, single command | `Dockerfile`, `docker-compose.yml`; started and smoke-tested without a key | built |
| Retrieval, clause IDs actually retrieved | `pipeline/retrieval.py`; test that every cited clause is retrievable; verifier removes others | built |
| CI where a failing gate blocks the push | `.github/workflows/ci.yml` (`publish` needs `eval-gate`) | written, **not yet run** |
| All four outcomes, model vs fallback distinguishable | `decision_source` in the response and badge in the viewer | needs live run |

## Still to do
- Put your key in `.env` and add `OPENAI_API_KEY` to the repository's Actions secrets.
- Measure run-to-run variance and decide how to make the gate reliable (ADR-018).
- Gate drill: a throwaway branch with a deliberate regression; screenshot the failed `eval-gate` and skipped `publish`.
- AWS account, ECR repository and OIDC role; then set repository variables `ECR_REPOSITORY`, `AWS_ROLE_ARN`,
  `AWS_REGION` so `publish` runs. Until then it is skipped.

## Known limits
Action versions in the workflow are pinned to major tags, not commit SHAs. No draft write-back and no real
authentication yet (Milestone 4). The clause wording and fraud clues are synthetic and written by us.
