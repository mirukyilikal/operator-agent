import os

from dotenv import load_dotenv
from google import genai
from google.genai import types
from groq import Groq
from openai import OpenAI

load_dotenv()

GEMINI_INPUT_PRICE = 0.25
GEMINI_OUTPUT_PRICE = 1.50
GROQ_INPUT_PRICE = 0.33
GROQ_OUTPUT_PRICE = 0.71

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


def _setting(name: str, default: str) -> str:
    return os.getenv(name, default).strip()


def _timeout_seconds() -> float:
    try:
        return max(1.0, float(_setting("MODEL_TIMEOUT", "25")))
    except ValueError:
        return 25.0


def _max_retries() -> int:
    try:
        return max(0, int(_setting("MAX_MODEL_RETRIES", "0")))
    except ValueError:
        return 0


def call_gemini(prompt: str, model: str | None = None) -> dict:
    model = model or _setting("GEMINI_MODEL", "gemini-3.1-flash-lite")
    timeout_ms = int(_timeout_seconds() * 1000)

    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"],
        http_options=types.HttpOptions(timeout=timeout_ms),
    )

    response = client.models.generate_content(
        model=model,
        contents=prompt,
    )

    usage = response.usage_metadata
    input_tokens = usage.prompt_token_count or 0
    output_tokens = usage.candidates_token_count or 0
    thought_tokens = usage.thoughts_token_count or 0

    cost = (
        input_tokens / 1_000_000 * GEMINI_INPUT_PRICE
        + (output_tokens + thought_tokens) / 1_000_000 * GEMINI_OUTPUT_PRICE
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


def call_groq(messages: list, model: str | None = None) -> dict:
    model = model or _setting("GROQ_MODEL", "openai/gpt-oss-120b")

    client = Groq(
        api_key=os.environ["GROQ_API_KEY"],
        timeout=_timeout_seconds(),
        max_retries=0,
    )

    response = client.chat.completions.create(
        model=model,
        messages=messages,
    )

    usage = response.usage
    input_tokens = usage.prompt_tokens or 0
    output_tokens = usage.completion_tokens or 0

    cost = (
        input_tokens / 1_000_000 * GROQ_INPUT_PRICE
        + output_tokens / 1_000_000 * GROQ_OUTPUT_PRICE
    )

    return {
        "text": response.choices[0].message.content,
        "model_provider": "groq",
        "model_id": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "estimated_cost_usd": cost,
    }


def call_openrouter(messages: list, model: str | None = None) -> dict:
    model = model or _setting("OPENROUTER_MODEL", "openrouter/free")

    client = OpenAI(
        base_url=OPENROUTER_BASE_URL,
        api_key=os.environ["OPENROUTER_API_KEY"],
        timeout=_timeout_seconds(),
        max_retries=0,
    )

    response = client.chat.completions.create(
        model=model,
        messages=messages,
    )

    usage = response.usage
    input_tokens = getattr(usage, "prompt_tokens", 0) or 0
    output_tokens = getattr(usage, "completion_tokens", 0) or 0
    cost = getattr(usage, "cost", 0.0) or 0.0

    return {
        "text": response.choices[0].message.content,
        "model_provider": "openrouter",
        "model_id": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "estimated_cost_usd": cost,
    }


ROUTING_TABLE = {
    "lead_planning": ("gemini", "openrouter"),
    "company_research_summary": ("gemini", "openrouter"),
    "prospect_qualification": ("gemini", "groq"),
    "customer_response_drafting": ("groq", "gemini"),
    "objection_analysis": ("groq", "gemini"),
    "simple_classification": ("openrouter", "gemini"),
    "short_summary": ("openrouter", "gemini"),
}


def call_model(
    task_type: str,
    prompt: str | None = None,
    messages: list | None = None,
) -> dict:
    if task_type not in ROUTING_TABLE:
        raise ValueError(f"Unknown task_type: {task_type!r}")

    if prompt is None and messages is None:
        raise ValueError("Supply either prompt or messages")

    preferred, fallback = ROUTING_TABLE[task_type]

    if messages is None:
        messages = [{"role": "user", "content": prompt}]

    if prompt is None:
        prompt = "\n".join(
            f"{m['role']}: {m['content']}" for m in messages
        )

    providers = [preferred]
    if _setting("ENABLE_MODEL_FALLBACK", "true").lower() in ("1", "true", "yes"):
        providers.append(fallback)

    errors = []

    for provider in providers:
        attempts = 1 + _max_retries()

        for attempt in range(attempts):
            try:
                if provider == "gemini":
                    return call_gemini(prompt)
                if provider == "groq":
                    return call_groq(messages)
                if provider == "openrouter":
                    return call_openrouter(messages)

                raise ValueError(f"Unknown provider: {provider}")

            except Exception as exc:
                errors.append(
                    f"{provider} attempt {attempt + 1}: "
                    f"{type(exc).__name__}: {exc}"
                )

    raise RuntimeError(
        f"All model routes failed for {task_type!r}: "
        + " | ".join(errors)
    )
