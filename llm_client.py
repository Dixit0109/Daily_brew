"""Shared Gemini API client and token cost utilities for Daily Brew."""

import os
import time
from typing import Optional, Tuple

from google import genai
from google.genai import types

import config


class MissingAPIKeyError(ValueError):
    """Raised when GEMINI_API_KEY is missing or still set to a placeholder."""


def get_api_key() -> str:
    """Return a configured Gemini API key or raise MissingAPIKeyError."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        raise MissingAPIKeyError(
            "GEMINI_API_KEY is not configured. Copy .env.example to .env and set your Gemini API key."
        )
    return api_key


def call_gemini(
    system: str,
    user: str,
    model: Optional[str] = None,
) -> Tuple[str, int, int]:
    """Call Gemini API and return (answer_text, input_tokens, output_tokens)."""
    api_key = get_api_key()
    selected_model = model or config.GEMINI_MODEL

    client = genai.Client(api_key=api_key)
    last_exc = None
    response = None
    for attempt in range(4):
        try:
            response = client.models.generate_content(
                model=selected_model,
                contents=user,
                config=types.GenerateContentConfig(
                    system_instruction=system,
                    temperature=0.2,
                ),
            )
            break
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            msg = str(exc)
            is_transient = "429" in msg or "RESOURCE_EXHAUSTED" in msg or "503" in msg
            if is_transient and attempt < 3:
                time.sleep(2 ** (attempt + 1))
                continue
            raise

    if response is None and last_exc is not None:
        raise last_exc

    answer_text = (response.text or "").strip()
    usage = getattr(response, "usage_metadata", None)
    input_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
    candidates_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)
    thoughts_tokens = int(getattr(usage, "thoughts_token_count", 0) or 0)
    output_tokens = candidates_tokens + thoughts_tokens
    return answer_text, input_tokens, output_tokens


def calculate_cost(
    input_tokens: int,
    output_tokens: int,
    input_price_per_1m_usd: Optional[float] = None,
    output_price_per_1m_usd: Optional[float] = None,
    usd_to_inr: Optional[float] = None,
) -> dict:
    """Calculate USD and INR API cost from token counts.

    Formula:
      cost_usd = (input_tokens / 1_000_000) * input_price_per_1m_usd
               + (output_tokens / 1_000_000) * output_price_per_1m_usd
      cost_inr = cost_usd * usd_to_inr
    """
    in_price = config.INPUT_PRICE_PER_1M_USD if input_price_per_1m_usd is None else input_price_per_1m_usd
    out_price = config.OUTPUT_PRICE_PER_1M_USD if output_price_per_1m_usd is None else output_price_per_1m_usd
    rate = config.USD_TO_INR if usd_to_inr is None else usd_to_inr

    cost_usd = (input_tokens / 1_000_000) * in_price + (output_tokens / 1_000_000) * out_price
    cost_inr = cost_usd * rate
    return {
        "cost_usd": round(cost_usd, 8),
        "cost_inr": round(cost_inr, 6),
    }
