import json
import time
from functools import lru_cache

import openai

import config

USAGE = {"calls": 0, "cache_hits": 0, "input_tokens": 0, "output_tokens": 0}


@lru_cache(maxsize=1)
def client() -> openai.OpenAI:
    return openai.OpenAI(api_key=config.LLM_API_KEY, base_url=config.LLM_BASE_URL)

def _retry_after(e) -> float | None:
    try:
        return min(60.0, float(e.response.headers.get("retry-after")))
    except Exception:
        return None


def chat(messages, model=None, json_mode=False, max_tokens=800,
         temperature=0.0, reasoning_effort="low", retries=6) -> str:
    kwargs = dict(
        model=model or config.LLM_MODEL,
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
        reasoning_effort=reasoning_effort,
    )
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    last = None
    for attempt in range(retries):
        try:
            r = client().chat.completions.create(**kwargs)
            USAGE["calls"] += 1
            if getattr(r, "usage", None):
                USAGE["input_tokens"] += r.usage.prompt_tokens or 0
                USAGE["output_tokens"] += r.usage.completion_tokens or 0
            return r.choices[0].message.content or ""
        except openai.RateLimitError as e:
            last = e
            time.sleep(_retry_after(e) or min(60, 2 ** (attempt + 1)))
        except (openai.APIConnectionError, openai.APITimeoutError) as e:
            last = e
            time.sleep(2 ** attempt)
        except openai.APIStatusError as e:
            if e.status_code >= 500:
                last = e
                time.sleep(2 ** attempt)
            else:
                raise
    raise RuntimeError(f"LLM call failed after retries: {last!r}")


def chat_json(messages, **kw) -> dict:
    return json.loads(chat(messages, json_mode=True, **kw))