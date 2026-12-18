# Pricing model

*Proposed 2026-12-03; model and figures updated 2026-12-12 for the model chosen in Milestone 3. All figures in USD, excluding tax. Computed by `scripts/pricing.py`.*

## Commercial shape
A **fixed fee** for the five-week build, then a **monthly run charge** for hosting, model usage and support.
A fixed fee puts delivery risk on us and gives the client a known number. Model and hosting usage are passed
through at cost, with a monthly cap agreed in advance.

| Item | Price |
|---|---|
| Five-week build (fixed) | **43,125** (25 days x 1,500, plus 15% contingency) |
| Monthly run, base case of 2,000 claims | **about 6,262** |

Suggested payment: 40% on signature, 30% at the end of week 3, 30% on acceptance.

## Monthly run cost, base case

| Component | Per month |
|---|---|
| Model usage, live claims | 104 |
| Model usage, evaluation runs | 130 |
| Compute (AWS Lambda) | 4 |
| Other AWS services | 25 |
| Support (4 days) | 6,000 |
| **Total** | **6,262** |

Model usage is about 0.043 per claim (three agreeing passes of three calls). **Support dominates**, so the price is far more sensitive to support days
than to the choice of model or to volume.

## Sensitivity

| Claims per month | Run charge | Per claim | Break-even minutes saved per claim |
|---|---|---|---|
| 500 | 6,182 | 12.36 | 13.5 |
| 2,000 | 6,262 | 3.13 | 3.4 |
| 8,000 | 6,585 | 0.82 | 0.9 |

| Model (2,000 claims) | Run charge |
|---|---|
| gpt-4.1-mini (chosen, base) | 6,262 |
| gpt-6-luna (failed the gate, 71%) | 6,095 |
| gpt-6.2-sol (blocked for our key) | 7,341 |
| gpt-6.2-astra (not tried) | 11,278 |

The model was chosen in week 3 by evaluation results, not by price (ADR-018). The gpt-6 rows are list prices and have not been run here.

## Value, illustrative only
If the co-pilot saves 45 minutes per claim and an adjuster costs 55 an hour, 2,000 claims are worth 82,500 a
month in adjuster time. First-year cost is about 118,272 against 990,000 of time. **Neither the 45 minutes nor
the hourly cost has been measured.** Time is only a saving if it is redeployed. Replace both after the
discovery time study; the break-even column shows how little must be saved to cover the run charge.

## Assumptions

| Assumption | Value | Basis |
|---|---|---|
| Claims per month | 2,000 | assumed; confirm with the client |
| Model calls per claim | 9 (coverage, fraud, draft decision, in three passes that must agree) | ADR-019 |
| Tokens per call | 6,000 in, 1,500 out (including reasoning) | assumed; measure in week 3 |
| Retry allowance | 20% | assumed |
| Evaluation | 150 cases, 20 runs a month | assumed run frequency |
| Model prices per 1M tokens (in / out) | gpt-4.1-mini 0.40 / 1.60 (OpenRouter list, read 2026-12-12); luna 0.10 / 0.50; sol 2 / 10; astra 8 / 40 ([OpenAI pricing page](https://developers.openai.com/api/docs/pricing), read 2026-12-03) | the course key reaches models through OpenRouter; direct OpenAI prices may differ |
| Compute | 60 s at 2 GB per claim, 0.0000166667 per GB-second | search results, to confirm on the [AWS pricing page](https://aws.amazon.com/lambda/pricing/); free tier ignored |
| Other AWS services | 25 a month | allowance, not itemised |
| Day rate | 1,500 | assumed |
| Support | 4 days a month | assumed |

Long-context rates, caching discounts and data-residency premiums are not modelled.

## Not included
Client staff time, changes to the three client systems, penetration testing, and any work on real data.
