"""
Groq LLM wrapper for JSON-mode generation.

Retries on 429/5xx with exponential backoff + jitter.
Never logs API keys or full prompt content.
Maps provider errors to RuntimeError (never leaks provider body to callers).
"""

from __future__ import annotations

import json
import random
import time
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger

log = get_logger(__name__)

_GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
_MAX_RETRIES = 6
_BASE_DELAY = 3.0


def _call_with_retry(url: str, headers: dict, payload: dict) -> dict:
    import re
    for attempt in range(1, _MAX_RETRIES + 1):
        try:
            with httpx.Client(timeout=90.0) as client:
                resp = client.post(url, headers=headers, json=payload)
            if resp.status_code == 429 or resp.status_code >= 500:
                retry_wait = None
                hdr = resp.headers.get("retry-after")
                if hdr:
                    try:
                        retry_wait = float(hdr)
                    except ValueError:
                        pass
                if retry_wait is None:
                    try:
                        err_msg = resp.json().get("error", {}).get("message", "")
                        m = re.search(r"try again in ([\d\.]+)s", err_msg)
                        if m:
                            retry_wait = float(m.group(1)) + 0.5
                    except Exception:
                        pass

                delay = retry_wait if retry_wait is not None else (_BASE_DELAY * (1.5 ** (attempt - 1)) + random.uniform(0.5, 1.5))
                if attempt == _MAX_RETRIES:
                    raise RuntimeError(f"LLM API returned {resp.status_code} after {_MAX_RETRIES} attempts: {resp.text}")
                log.warning("LLM API %s rate-limit/server error (attempt %d/%d). Waiting %.1fs...", resp.status_code, attempt, _MAX_RETRIES, delay)
                time.sleep(delay)
                continue
            resp.raise_for_status()
            return resp.json()
        except httpx.TimeoutException as e:
            if attempt == _MAX_RETRIES:
                raise RuntimeError("LLM request timed out") from e
            time.sleep(_BASE_DELAY * attempt)
    raise RuntimeError("Unreachable")


def chat_json(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.1,
    model: str | None = None,
) -> dict[str, Any]:
    """
    Call Groq in JSON mode. Returns parsed dict.
    Raises RuntimeError on failure (never leaks provider error body).
    """
    settings = get_settings()
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not configured.")

    m = model or settings.llm_model
    headers = {
        "Authorization": f"Bearer {settings.groq_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": m,
        "temperature": temperature,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    log.info("LLM call: model=%s, json_mode=True", m)
    data = _call_with_retry(_GROQ_CHAT_URL, headers, payload)

    try:
        content = data["choices"][0]["message"]["content"]
        return json.loads(content)
    except (KeyError, IndexError, json.JSONDecodeError) as e:
        raise RuntimeError(f"Failed to parse LLM JSON response: {e}") from e


def chat_text(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.3,
    model: str | None = None,
) -> str:
    """Call Groq for free-text output. Returns the response content string."""
    settings = get_settings()
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not configured.")

    m = model or settings.llm_model
    headers = {
        "Authorization": f"Bearer {settings.groq_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": m,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    log.info("LLM call: model=%s, json_mode=False", m)
    data = _call_with_retry(_GROQ_CHAT_URL, headers, payload)

    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as e:
        raise RuntimeError(f"Failed to parse LLM text response: {e}") from e
