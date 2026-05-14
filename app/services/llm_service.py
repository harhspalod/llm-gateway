import asyncio
import time
import litellm
from app.core.logging import get_logger
import os
os.environ["OPENAI_API_KEY"] = "fake-key"

logger = get_logger(__name__)


# Keep LiteLLM quiet — we do our own logging
litellm.set_verbose = False
os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"  # add this


def detect_provider(model: str) -> str:
    """Infer provider name from the model string."""
    m = model.lower()
    if m.startswith("claude"):
        return "anthropic"
    if any(m.startswith(p) for p in ("gpt-", "o1-", "o3-", "text-davinci")):
        return "openai"
    if m.startswith("openrouter/") or (
        "/" in m and not m.startswith("claude") and not m.startswith("gpt")
    ):
        return "openrouter"
    return "unknown"

# async def call_llm(model, messages, max_tokens=1000, temperature=0.7):
#     # MOCK — remove this when you have real API keys
#     await asyncio.sleep(0.1)
#     return {
#         "id": "mock-id-123",
#         "content": f"This is a mock response from {model}.",
#         "prompt_tokens": 20,
#         "completion_tokens": 15,
#         "total_tokens": 35,
#         "cost_usd": 0.000105,
#         "latency_ms": 100,
#         "provider": detect_provider(model),
#     }
async def call_llm(
    model: str,
    messages: list[dict],
    max_tokens: int = 1000,
    temperature: float = 0.7,
) -> dict:
    """
    Call any LLM via LiteLLM.
    Returns a dict with response content, usage, cost, and latency.
    Raises RuntimeError on provider errors.
    """
    start = time.perf_counter()

    try:
        response = await litellm.acompletion(
            model=model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
    except litellm.exceptions.AuthenticationError as e:
        logger.error("Auth error for model %s: %s", model, e)
        raise RuntimeError(f"Invalid API key for provider. Check your .env file. ({e})")
    except litellm.exceptions.NotFoundError as e:
        logger.error("Model not found %s: %s", model, e)
        raise RuntimeError(f"Model '{model}' not found. Check the model name.")
    except litellm.exceptions.RateLimitError as e:
        logger.warning("Rate limit hit for model %s", model)
        raise RuntimeError(f"Provider rate limit reached for '{model}'. Try again shortly.")
    except Exception as e:
        logger.error("Unexpected error calling %s: %s", model, e)
        raise RuntimeError(str(e))

    latency_ms = int((time.perf_counter() - start) * 1000)

    usage = response.usage
    prompt_tokens     = usage.prompt_tokens     if usage else 0
    completion_tokens = usage.completion_tokens if usage else 0
    total_tokens      = usage.total_tokens      if usage else 0

    # LiteLLM maintains pricing tables for all major models
    cost = litellm.completion_cost(completion_response=response) or 0.0

    content = response.choices[0].message.content or ""

    logger.info(
        "LLM call | model=%s | tokens=%d | cost=$%.6f | latency=%dms",
        model, total_tokens, cost, latency_ms,
    )

    return {
        "id": response.id,
        "content": content,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "cost_usd": round(cost, 8),
        "latency_ms": latency_ms,
        "provider": detect_provider(model),
    }