import json
import time
from functools import lru_cache

import openai

import config


@lru_cache(maxsize=1)
def client() -> openai.OpenAI:
    return openai.OpenAI(api_key=config.LLM_API_KEY, base_url=config.LLM_BASE_URL)


def chat(messages, model=None, json_mode=False, max_tokens=2000,
         temperature=0.0, reasoning_effort="low", retries=4) -> str:
    kwargs = dict(
        model=model or config.LLM_MODEL,
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
        reasoning_effort=reasoning_effort,
    )
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    for attempt in range(retries):
        try:
            r = client().chat.completions.create(**kwargs)
            return r.choices[0].message.content or ""
        except openai.RateLimitError:
            time.sleep(2 ** attempt)
        except openai.APIStatusError as e:
            if e.status_code >= 500:
                time.sleep(2 ** attempt)
            else:
                raise
    raise RuntimeError("LLM call failed after retries")


def chat_json(messages, **kw) -> dict:
    return json.loads(chat(messages, json_mode=True, **kw))