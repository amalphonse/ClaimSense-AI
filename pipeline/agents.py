"""The three agents on the OpenAI Agents SDK, behind a small interface so tests can use a stand-in model.

The agents have no tools. They are given one entitled claim file and return strictly typed findings.
"""
import os
from typing import Protocol

from agents import Agent, AgentOutputSchema, ModelSettings, OpenAIChatCompletionsModel, RunConfig, Runner
from openai import AsyncOpenAI

DEFAULT_MODEL = 'gpt-4.1-mini'


def model_name():
    return os.environ.get('CLAIMSENSE_MODEL') or DEFAULT_MODEL


OPENROUTER_URL = 'https://openrouter.ai/api/v1'


def base_url():
    """OpenRouter is used when OPENAI_BASE_URL is set or the key is an OpenRouter key (sk-or-...)."""
    explicit = os.environ.get('OPENAI_BASE_URL')
    if explicit:
        return explicit
    return OPENROUTER_URL if os.environ.get('OPENAI_API_KEY', '').startswith('sk-or-') else None


def api_key_present():
    return bool(os.environ.get('OPENAI_API_KEY'))


class AgentRunner(Protocol):
    model: str

    async def run(self, role: str, instructions: str, prompt: str, output_type):
        """Return an instance of output_type, or raise."""


class OpenAIAgentsRunner:
    def __init__(self, model=None):
        self.model = model or model_name()

    async def run(self, role, instructions, prompt, output_type):
        url = base_url()
        if url:
            # OpenAI-compatible provider (OpenRouter): model ids carry a vendor prefix, e.g. openai/gpt-4.1-mini.
            name = self.model if '/' in self.model else (
                f'anthropic/{self.model}' if self.model.startswith('claude') else f'openai/{self.model}')
            model = OpenAIChatCompletionsModel(
                model=name, openai_client=AsyncOpenAI(base_url=url, api_key=os.environ['OPENAI_API_KEY']))
        else:
            model = self.model
        agent = Agent(name=role, instructions=instructions, model=model,
                      output_type=AgentOutputSchema(output_type, strict_json_schema=True))
        # Tracing is off so nothing beyond the model call itself is sent to the provider.
        result = await Runner.run(agent, prompt, run_config=RunConfig(tracing_disabled=True))
        return result.final_output
