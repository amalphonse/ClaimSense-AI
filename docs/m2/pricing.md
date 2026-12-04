# Pricing model

*Proposed, 2026-12-03. All figures in USD, excluding tax. Computed by `scripts/pricing.py`.*

## Commercial shape
A **fixed fee** for the five-week build, then a **monthly run charge** for hosting, model usage and support.
A fixed fee puts delivery risk on us and gives the client a known number. Model and hosting usage are passed
through at cost, with a monthly cap agreed in advance.

| Item | Price |
|---|---|
| Five-week build (fixed) | **43,125** (25 days x 1,500, plus 15% contingency) |
| Monthly run, base case of 2,000 claims | **about 6,466** |

Suggested payment: 40% on signature, 30% at the end of week 3, 30% on acceptance.

## Monthly run cost, base case

| Component | Per month |
|---|---|
| Model usage, live claims | 194 |
| Model usage, evaluation runs | 243 |
| Compute (AWS Lambda) | 4 |
| Other AWS services | 25 |
| Support (4 days) | 6,000 |
| **Total** | **6,466** |

Model usage is about 0.08 per claim. **Support dominates**, so the price is far more sensitive to support days
than to the choice of model or to volume.

## Sensitivity

| Claims per month | Run charge | Per claim | Break-even minutes saved per claim |
|---|---|---|---|
| 500 | 6,318 | 12.64 | 13.8 |
| 2,000 | 6,466 | 3.23 | 3.5 |
| 8,000 | 7,062 | 0.88 | 1.0 |

| Model (2,000 claims) | Run charge |
|---|---|
| gpt-6-luna | 6,051 |
| gpt-6.2-sol (base) | 6,466 |
| gpt-6.2-astra | 7,779 |

The model is chosen in week 3 by evaluation results, not by price.

## Value, illustrative only
If the co-pilot saves 45 minutes per claim and an adjuster costs 55 an hour, 2,000 claims are worth 82,500 a
month in adjuster time. First-year cost is about 120,722 against 990,000 of time. **Neither the 45 minutes nor
the hourly cost has been measured.** Time is only a saving if it is redeployed. Replace both after the
discovery time study; the break-even column shows how little must be saved to cover the run charge.

## Assumptions

| Assumption | Value | Basis |
|---|---|---|
| Claims per month | 2,000 | assumed; confirm with the client |
| Model calls per claim | 3 (coverage, fraud, draft decision) | architecture |
| Tokens per call | 6,000 in, 1,500 out (including reasoning) | assumed; measure in week 3 |
| Retry allowance | 20% | assumed |
| Evaluation | 150 cases, 20 runs a month | assumed run frequency |
| Model prices per 1M tokens (in / out) | luna 0.10 / 0.50; sol 2 / 10; astra 8 / 40 | [OpenAI pricing page](https://developers.openai.com/api/docs/pricing), read 2026-12-03 |
| Compute | 60 s at 2 GB per claim, 0.0000166667 per GB-second | search results, to confirm on the [AWS pricing page](https://aws.amazon.com/lambda/pricing/); free tier ignored |
| Other AWS services | 25 a month | allowance, not itemised |
| Day rate | 1,500 | assumed |
| Support | 4 days a month | assumed |

Long-context rates, caching discounts and data-residency premiums are not modelled.

## Not included
Client staff time, changes to the three client systems, penetration testing, and any work on real data.
