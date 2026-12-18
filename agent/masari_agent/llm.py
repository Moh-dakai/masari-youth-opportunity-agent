"""Optional LLM client (any OpenAI-compatible endpoint).

Masari works fully offline. If LLM_API_KEY is set, essay drafting and some
agent narration are upgraded with an LLM; everything else stays deterministic.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

from . import config


def available() -> bool:
    return bool(config.llm_settings()["api_key"])


def chat(messages: list[dict], temperature: float = 0.5, max_tokens: int = 900, timeout: int = 45) -> str | None:
    settings = config.llm_settings()
    if not settings["api_key"]:
        return None
    payload = {
        "model": settings["model"],
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    req = urllib.request.Request(
        settings["base_url"] + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings['api_key']}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return body["choices"][0]["message"]["content"].strip()
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, OSError):
        return None
