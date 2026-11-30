"""Groq client wrapper for the gpt-oss models: JSON mode, rate-limit-aware fallback.

Groq's free tier allows ~8k tokens/minute *per model*; one grounded answer costs ~5k tokens.
Policy on a rate limit (HTTP 429):
  * answers: wait for gpt-oss-120b if the wait is short (it reads complex report layouts better),
    otherwise fall back to gpt-oss-20b, which has its own quota
  * guard classifier: switch to the other model immediately
"""
import json
import logging
import time
from functools import lru_cache

from groq import Groq, RateLimitError

from .config import settings

log = logging.getLogger("uvicorn.error")
MAX_SHORT_WAIT = 15.0


@lru_cache(maxsize=1)
def client() -> Groq:
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY missing - copy .env.example to .env")
    return Groq(api_key=settings.groq_api_key, timeout=45, max_retries=0)


def _retry_after(e: RateLimitError) -> float:
    try:
        return min(30.0, float(e.response.headers.get("retry-after", 3)))
    except Exception:
        return 3.0


def chat_json(system: str, user: str, model: str = "answer", max_tokens: int = 1500) -> dict:
    primary = settings.answer_model if model == "answer" else settings.guard_model
    fallback = settings.guard_model if model == "answer" else settings.answer_model
    current, last = primary, None
    for _ in range(6):
        try:
            r = client().chat.completions.create(
                model=current,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                response_format={"type": "json_object"},
                temperature=0,
                reasoning_effort="low" if model == "guard" else "medium",
                max_completion_tokens=max_tokens,   # counts toward the per-minute token budget
            )
            if current != primary:
                log.info("LLM answered by fallback model")
            return json.loads(r.choices[0].message.content)
        except RateLimitError as e:
            last, wait = e, _retry_after(e)
            if current == primary and model == "answer" and wait <= MAX_SHORT_WAIT:
                time.sleep(wait)                 # short wait: keep the stronger model
            elif current == primary:
                current = fallback               # long wait: use the other quota now
            else:
                time.sleep(wait)                 # both limited: wait, then back to primary
                current = primary
        except Exception as e:                   # transient error / invalid JSON
            last = e
            time.sleep(1.0)
    raise RuntimeError(f"LLM call failed: {last}")
