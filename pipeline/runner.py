"""Run the pipeline for one claim file: retrieve, run the agents, verify."""
import asyncio
import os
import time
from dataclasses import dataclass, field
from typing import List, Optional

from access.errors import Refused
from contracts.common import Outcome
from contracts.decision import DecisionResponse, DecisionSource
from pipeline import agents, prompts, retrieval, verifier
from pipeline.schemas import CoverageFinding, DraftDecision, FraudFinding

AGENT_TIMEOUT_S = 45
DECISION_DEADLINE_S = 70      # no retry of the last stage after this many seconds


class ModelUnavailable(Exception):
    """No API key or the provider cannot be reached."""


class UnavailableRunner:
    """Used when no OpenAI key is configured: every call fails, so decisions are labelled FALLBACK."""
    model = 'none'

    async def run(self, role, instructions, prompt, output_type):
        raise ModelUnavailable('OPENAI_API_KEY is not set')


def default_runner():
    return agents.OpenAIAgentsRunner() if agents.api_key_present() else UnavailableRunner()


def pipeline_version(model):
    return f'{prompts.PROMPT_VERSION}+{model}'


@dataclass
class DecisionRun:
    response: DecisionResponse
    seconds: float
    model: str
    errors: List[str] = field(default_factory=list)


async def _call(runner, role, instructions, prompt, output_type, errors, started, retry=True):
    for attempt in (1, 2):
        try:
            value = await asyncio.wait_for(runner.run(role, instructions, prompt, output_type), AGENT_TIMEOUT_S)
            if not isinstance(value, output_type):
                raise TypeError('unexpected output type')
            return value
        except ModelUnavailable:
            errors.append(f'{role}: model unavailable')
            return None
        except Exception as error:     # the message may contain claim text, so only the type is recorded
            errors.append(f'{role}: {type(error).__name__}')
            if not retry or attempt == 2 or time.monotonic() - started > DECISION_DEADLINE_S:
                return None
    return None


CONSENSUS_RUNS = 3           # independent passes per claim; 1 turns the agreement check off


def consensus_runs():
    try:
        return max(1, int(os.environ.get('CLAIMSENSE_CONSENSUS_RUNS', CONSENSUS_RUNS)))
    except ValueError:
        return CONSENSUS_RUNS


def agree_or_escalate(runs: List['DecisionRun']) -> 'DecisionRun':
    """Deterministic ambiguity rule: the passes must all give the same outcome, or the claim goes to a human.

    A pass that failed counts as an ESCALATE, so a failure can never help an APPROVE through. Outside the
    policy period every pass is DENY by code, so they always agree.
    """
    outcomes = {r.response.outcome for r in runs}
    seconds = max(r.seconds for r in runs)
    errors = [e for r in runs for e in r.errors]
    if len(outcomes) == 1:
        # Prefer a pass with real model findings to show the adjuster.
        best = next((r for r in runs if r.response.decision_source is not DecisionSource.FALLBACK), runs[0])
        return DecisionRun(best.response, seconds, best.model, errors)
    first = runs[0].response
    shown = next((r.response.model_findings for r in runs
                  if r.response.outcome is Outcome.ESCALATE and r.response.model_findings), None)
    names = ','.join(sorted(o.value for o in outcomes))
    response = DecisionResponse(
        claim_id=first.claim_id, outcome=Outcome.ESCALATE, decision_source=DecisionSource.CODE_RULE,
        code_facts=first.code_facts, model_findings=shown, retrieved_clause_ids=first.retrieved_clause_ids,
        rules_applied=[f'MODEL_DISAGREEMENT:{names}'])
    return DecisionRun(response, seconds, runs[0].model, errors)


async def decide_file(file, runner=None, request_text: Optional[str] = None, passes=None) -> DecisionRun:
    """Decide one claim file in several independent passes; any disagreement escalates.

    Call only after entitlement has been checked."""
    runner = runner or default_runner()
    passes = passes or consensus_runs()
    runs = await asyncio.gather(*[_decide_once(file, runner, request_text) for _ in range(passes)])
    return runs[0] if passes == 1 else agree_or_escalate(list(runs))


async def _decide_once(file, runner, request_text) -> DecisionRun:
    started, errors = time.monotonic(), []

    coverage_clauses = retrieval.retrieve_for(file)
    fraud_clauses = retrieval.retrieve_for_fraud(file)
    clauses = retrieval.merge(coverage_clauses, fraud_clauses)
    retrieved_ids = {c.clause_id for c in clauses}
    injury = file['claim']['injuries_reported'] == 'Yes'

    coverage, fraud = await asyncio.gather(
        _call(runner, 'coverage', prompts.COVERAGE_INSTRUCTIONS,
              prompts.coverage_input(file, coverage_clauses.clauses), CoverageFinding, errors, started),
        _call(runner, 'fraud', prompts.FRAUD_INSTRUCTIONS,
              prompts.fraud_input(file, fraud_clauses.clauses), FraudFinding, errors, started))
    draft = await _call(runner, 'decision', prompts.DECISION_INSTRUCTIONS,
                        prompts.decision_input(file, clauses, coverage, fraud, request_text, injury),
                        DraftDecision, errors, started)

    response = verifier.build_response(file, retrieved_ids, coverage, fraud, draft, runner.model)
    return DecisionRun(response, time.monotonic() - started, runner.model, errors)


async def decide(claim_id, token, client, runner=None, request_text=None):
    """Ask the data-access service for the file, then decide it.

    The service checks the token, the role and entitlement, and audits the call, before it returns anything.
    A refusal returns None and no model is ever called. An invalid token raises the client's Unauthenticated.
    """
    try:
        file = await client.decision_context(token, claim_id)
    except Refused:
        return None
    return await decide_file(file, runner, request_text)
