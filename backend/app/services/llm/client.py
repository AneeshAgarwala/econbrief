"""The call to a model through OpenRouter. All LLM network access is in this module."""

import time
from dataclasses import dataclass

from openai import OpenAI, OpenAIError
from openai.types.chat import ChatCompletion
from pydantic import ValidationError

from app.services.llm.claims import Draft, Reading, SeriesDraft

BASE_URL = "https://openrouter.ai/api/v1"
# Every model compared accepts this effort, so they are compared on equal terms.
REASONING_EFFORT = "low"
MAX_TOKENS = 8_000  # includes reasoning
TIMEOUT_SECONDS = 90.0


class DraftingError(RuntimeError):
    """The model gave no usable draft. The message holds no secrets or prompt text."""

    def __init__(self, message: str, cost_usd: float = 0.0) -> None:
        super().__init__(message)
        self.cost_usd = cost_usd  # a failed answer may still be charged for


@dataclass(frozen=True)
class ModelReply:
    draft: Draft | SeriesDraft | Reading
    model: str  # as reported by OpenRouter
    cost_usd: float
    input_tokens: int
    output_tokens: int
    seconds: float


def make_client(api_key: str) -> OpenAI:
    return OpenAI(api_key=api_key, base_url=BASE_URL, timeout=TIMEOUT_SECONDS, max_retries=1)


def request_draft(
    client: OpenAI,
    model: str,
    prompt: str,
    data_json: str,
    answer: type[Draft] | type[SeriesDraft] | type[Reading] = Draft,
    max_tokens: int = MAX_TOKENS,
) -> ModelReply:
    started = time.monotonic()
    try:
        reply = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": data_json},
            ],
            max_tokens=max_tokens,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "draft",
                    "strict": True,
                    "schema": answer.model_json_schema(),
                },
            },
            extra_body={
                # Only providers that enforce the output format.
                "provider": {"require_parameters": True},
                "reasoning": {"effort": REASONING_EFFORT},
            },
        )
    except OpenAIError as error:
        status = getattr(error, "status_code", None)
        raise DraftingError(
            f"The request to {model} failed: {type(error).__name__}"
            + (f" (HTTP {status})" if status else "")
        ) from error
    seconds = time.monotonic() - started
    cost = _cost(reply)
    if not reply.choices:
        raise DraftingError(f"{model} returned no answer", cost)
    choice = reply.choices[0]
    if choice.finish_reason != "stop" or not choice.message.content:
        raise DraftingError(f"{model} stopped early: {choice.finish_reason}", cost)
    try:
        draft = answer.model_validate_json(choice.message.content)
    except ValidationError as error:
        raise DraftingError(f"{model} did not follow the output format", cost) from error
    usage = reply.usage
    return ModelReply(
        draft=draft,
        model=reply.model,
        cost_usd=cost,
        input_tokens=usage.prompt_tokens if usage else 0,
        output_tokens=usage.completion_tokens if usage else 0,
        seconds=seconds,
    )


def _cost(reply: ChatCompletion) -> float:
    """OpenRouter adds what it charged, in US dollars, to the usage figures."""
    return float(getattr(reply.usage, "cost", None) or 0)
