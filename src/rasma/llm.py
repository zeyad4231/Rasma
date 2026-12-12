"""Small wrapper around the OpenAI Responses API: structured output, optional image, cost."""

import base64
import time
from dataclasses import dataclass
from typing import Any

import openai
from pydantic import BaseModel, ValidationError

from rasma.config import PRICES, Settings, get_settings

ATTEMPTS = 2  # first try + 1 retry


class LLMError(RuntimeError):
    pass


@dataclass
class LLMResult[T: BaseModel]:
    parsed: T
    input_tokens: int
    cached_tokens: int
    output_tokens: int
    cost_usd: float
    latency_ms: int
    model: str


def cost_usd(model: str, input_tokens: int, output_tokens: int, cached_tokens: int = 0) -> float:
    """Cost of one call. `input_tokens` includes `cached_tokens`, as the API reports it."""
    price = PRICES[model]
    total = (
        (input_tokens - cached_tokens) * price.input
        + cached_tokens * price.cached_input
        + output_tokens * price.output
    )
    return total / 1_000_000


class LLM:
    def __init__(self, client: Any = None, settings: Settings | None = None):
        self.settings = settings or get_settings()
        if client is None:
            key = self.settings.openai_api_key.get_secret_value()
            if not key:
                raise LLMError("OPENAI_API_KEY is not set: add it to your .env file")
            # Retries are done below, so they also cover outputs that fail validation.
            client = openai.OpenAI(api_key=key, timeout=self.settings.llm_timeout_s, max_retries=0)
        self.client = client

    def parse[T: BaseModel](
        self,
        *,
        model: str,
        instructions: str,
        text: str,
        schema: type[T],
        image_png: bytes | None = None,
    ) -> LLMResult[T]:
        content: list[dict] = [{"type": "input_text", "text": text}]
        if image_png is not None:
            b64 = base64.b64encode(image_png).decode()
            content.append({"type": "input_image", "image_url": f"data:image/png;base64,{b64}"})

        last_error: Exception | None = None
        for _ in range(ATTEMPTS):
            start = time.perf_counter()
            try:
                response = self.client.responses.parse(
                    model=model,
                    instructions=instructions,
                    input=[{"role": "user", "content": content}],
                    text_format=schema,
                )
                parsed = response.output_parsed
                if parsed is None:
                    raise LLMError("the model returned no parsed output (refusal or empty)")
            except (openai.OpenAIError, ValidationError, LLMError) as e:
                last_error = e
                continue
            latency_ms = round((time.perf_counter() - start) * 1000)
            usage = response.usage
            details = getattr(usage, "input_tokens_details", None)
            cached = getattr(details, "cached_tokens", 0) or 0
            return LLMResult(
                parsed=parsed,
                input_tokens=usage.input_tokens,
                cached_tokens=cached,
                output_tokens=usage.output_tokens,
                cost_usd=cost_usd(model, usage.input_tokens, usage.output_tokens, cached),
                latency_ms=latency_ms,
                model=getattr(response, "model", None) or model,
            )
        raise LLMError(f"LLM call failed after {ATTEMPTS} attempts: {last_error}")
