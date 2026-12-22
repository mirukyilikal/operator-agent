# model_gateway.py
"""
Model Gateway for the Verified Delivery Operator.

Three model routes (architecture §5):
  - Gemini  (primary)   : gemini-3.1-flash-lite
  - Groq    (secondary) : openai/gpt-oss-120b
  - OpenRouter (free)   : openrouter/free

Every call returns text + usage + estimated cost so the caller can
write those fields into the trace record (architecture §18).
"""

import os
from google import genai
from groq import Groq
from openai import OpenAI

# ---------------------------------------------------------------------------
# Pricing constants (USD per 1M tokens, verified against provider pages)
# ---------------------------------------------------------------------------
GEMINI_INPUT_PRICE = 0.25    # Google AI Studio paid tier
GEMINI_OUTPUT_PRICE = 1.50   # thinking tokens count toward output billing

GROQ_INPUT_PRICE = 0.33      # Groq official pricing
GROQ_OUTPUT_PRICE = 0.71

# OpenRouter openrouter/free is $0; we read usage.cost directly when present
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# ---------------------------------------------------------------------------
# Gemini
# ---------------------------------------------------------------------------
def call_gemini(prompt: str, model: str = "gemini-3.1-flash-lite") -> dict:
    """Call Gemini and return response + usage + cost."""
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = client.models.generate_content(
        model=model,
        contents=prompt,
    )

    usage = response.usage_metadata
    input_tokens = usage.prompt_token_count or 0
    output_tokens = usage.candidates_token_count or 0
    thought_tokens = usage.thoughts_token_count or 0

    # Thinking tokens count toward output billing
    billable_output = output_tokens + thought_tokens

    cost = (
        (input_tokens / 1_000_000) * GEMINI_INPUT_PRICE
        + (billable_output / 1_000_000) * GEMINI_OUTPUT_PRICE
    )

    return {
        "text": response.text,
        "model_provider": "gemini",
        "model_id": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "thought_tokens": thought_tokens,
        "estimated_cost_usd": cost,
    }


# ---------------------------------------------------------------------------
# Groq
# ---------------------------------------------------------------------------
def call_groq(messages: list, model: str = "openai/gpt-oss-120b") -> dict:
    """Call Groq and return response + usage + cost."""
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    response = client.chat.completions.create(
        model=model,
        messages=messages,
    )

    usage = response.usage
    input_tokens = usage.prompt_tokens
    output_tokens = usage.completion_tokens

    cost = (
        (input_tokens / 1_000_000) * GROQ_INPUT_PRICE
        + (output_tokens / 1_000_000) * GROQ_OUTPUT_PRICE
    )

    return {
        "text": response.choices[0].message.content,
        "model_provider": "groq",
        "model_id": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "estimated_cost_usd": cost,
    }


# ---------------------------------------------------------------------------
# OpenRouter (free fallback)
# ---------------------------------------------------------------------------
def call_openrouter(messages: list, model: str = "openrouter/free") -> dict:
    """Call OpenRouter free router and return response + usage + cost."""
    client = OpenAI(
        base_url=OPENROUTER_BASE_URL,
        api_key=os.environ["OPENROUTER_API_KEY"],
    )
    response = client.chat.completions.create(
        model=model,
        messages=messages,
    )

    usage = response.usage
    input_tokens = getattr(usage, "prompt_tokens", 0) or 0
    output_tokens = getattr(usage, "completion_tokens", 0) or 0

    # OpenRouter may return usage.cost directly (USD). Fall back to 0.
    cost = getattr(usage, "cost", 0.0) or 0.0
    if cost == 0.0:
        # openrouter/free is priced at $0 per token; keep explicit 0.
        cost = 0.0

    return {
        "text": response.choices[0].message.content,
        "model_provider": "openrouter",
        "model_id": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "estimated_cost_usd": cost,
    }


# ---------------------------------------------------------------------------
# Routing table (architecture §5.5)
# ---------------------------------------------------------------------------
# task_type -> (preferred, fallback)
ROUTING_TABLE = {
    "lead_planning":          ("gemini", "groq"),
    "company_research_summary": ("gemini", "openrouter"),
    "prospect_qualification": ("gemini", "groq"),
    "customer_response_drafting": ("groq", "gemini"),
    "objection_analysis":     ("groq", "gemini"),
    "simple_classification":  ("openrouter", "gemini"),
    "short_summary":          ("openrouter", "gemini"),
}


def call_model(task_type: str, prompt: str = None, messages: list = None) -> dict:
    """
    Route a task to its preferred model, falling back on error.

    Either `prompt` (string, for Gemini) or `messages` (list, for Groq /
    OpenRouter) must be supplied. If the preferred provider raises, the
    fallback is tried once (MAX_MODEL_RETRIES is a caller concern).
    """
    if task_type not in ROUTING_TABLE:
        raise ValueError(f"Unknown task_type: {task_type!r}")

    preferred, fallback = ROUTING_TABLE[task_type]
    order = [preferred, fallback]

    last_error = None
    for provider in order:
        try:
            if provider == "gemini":
                # Gemini expects a single string prompt
                if prompt is None and messages is not None:
                    prompt = "\n".join(
                        f"{m['role']}: {m['content']}" for m in messages
                    )
                return call_gemini(prompt)
            elif provider == "groq":
                if messages is None:
                    messages = [{"role": "user", "content": prompt}]
                return call_groq(messages)
            elif provider == "openrouter":
                if messages is None:
                    messages = [{"role": "user", "content": prompt}]
                return call_openrouter(messages)
        except Exception as exc:  # noqa: BLE001 - fallback on any provider error
            last_error = exc
            continue

    raise RuntimeError(
        f"All model routes failed for task {task_type!r}: {last_error}"
    ) from last_error