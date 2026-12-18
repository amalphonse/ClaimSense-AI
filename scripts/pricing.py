#!/usr/bin/env python3
"""Pricing model for docs/m2/pricing.md. Change an assumption here, re-run, and copy the tables across."""

# Model list prices, USD per 1M tokens (input, output), standard tier.
# gpt-6 prices read from https://developers.openai.com/api/docs/pricing on 2026-12-03; gpt-4.1-mini from the
# OpenRouter model list on 2026-12-12 (the program key reaches models through OpenRouter, not OpenAI directly).
MODEL_PRICES = {'gpt-4.1-mini': (0.40, 1.60), 'gpt-6-luna': (0.10, 0.50), 'gpt-6.2-sol': (2.00, 10.00), 'gpt-6.2-astra': (8.00, 40.00)}
BASE_MODEL = 'gpt-4.1-mini'
LAMBDA_GB_SECOND = 0.0000166667   # x86, us-east-1, from search results; free tier ignored

# Assumptions
CLAIMS_PER_MONTH = 2000
CALLS_PER_CLAIM = 9               # coverage, fraud, draft decision, three agreeing passes (ADR-019)
INPUT_TOKENS, OUTPUT_TOKENS = 6000, 1500   # per call, output includes reasoning tokens
RETRY_FACTOR = 1.2
EVAL_CASES, EVAL_RUNS_PER_MONTH = 150, 20
SECONDS_PER_CLAIM, MEMORY_GB = 60, 2
OTHER_AWS_PER_MONTH = 25          # storage, audit table, logs, alarms, registry, secrets
DAY_RATE = 1500
BUILD_DAYS = 25
CONTINGENCY = 0.15
SUPPORT_DAYS_PER_MONTH = 4
MINUTES_SAVED_PER_CLAIM = 45      # hypothetical until the time study
ADJUSTER_COST_PER_HOUR = 55


def model_cost_per_claim(model):
    price_in, price_out = MODEL_PRICES[model]
    return CALLS_PER_CLAIM * (INPUT_TOKENS * price_in + OUTPUT_TOKENS * price_out) / 1_000_000


def monthly(model=BASE_MODEL, claims=CLAIMS_PER_MONTH):
    per_claim = model_cost_per_claim(model)
    items = {
        'Model usage, live claims': per_claim * claims * RETRY_FACTOR,
        'Model usage, evaluation runs': per_claim * EVAL_CASES * EVAL_RUNS_PER_MONTH,
        'Compute (Lambda)': claims * SECONDS_PER_CLAIM * MEMORY_GB * LAMBDA_GB_SECOND,
        'Other AWS services': OTHER_AWS_PER_MONTH,
        'Support': SUPPORT_DAYS_PER_MONTH * DAY_RATE,
    }
    items['Total'] = sum(items.values())
    return items


def build_fee():
    return BUILD_DAYS * DAY_RATE * (1 + CONTINGENCY)


def monthly_value(claims=CLAIMS_PER_MONTH, minutes=MINUTES_SAVED_PER_CLAIM):
    return claims * minutes / 60 * ADJUSTER_COST_PER_HOUR


if __name__ == '__main__':
    print(f'Build fee: {build_fee():,.0f}')
    print(f'Model cost per claim: {model_cost_per_claim(BASE_MODEL):.3f}')
    for name, value in monthly().items():
        print(f'  {name}: {value:,.0f}')
    print('By model:', {m: f'{monthly(m)["Total"]:,.0f}' for m in MODEL_PRICES})
    for claims in (500, 2000, 8000):
        total = monthly(claims=claims)['Total']
        print(f'claims={claims}: run={total:,.0f} per_claim={total / claims:.2f} value={monthly_value(claims):,.0f} '
              f'breakeven_minutes={total / (claims / 60 * ADJUSTER_COST_PER_HOUR):.1f}')
    print(f'First year cost: {build_fee() + 12 * monthly()["Total"]:,.0f}')
    print(f'First year value: {12 * monthly_value():,.0f}')
