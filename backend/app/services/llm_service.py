"""Unified LLM Client for 小陪 Emotion Companion AI.

Supports DeepSeek / Qwen / OpenAI via OpenAI-compatible SDK.
Uses a bounded timeout and deterministic fallback for provider failures.
"""

import json
import logging
import time
from contextvars import ContextVar
from typing import Any

from openai import (
    APIConnectionError,
    APITimeoutError,
    APIStatusError,
    OpenAI,
    RateLimitError,
)

from app.core.config import settings

logger = logging.getLogger(__name__)

_llm_call_count_ctx: ContextVar[int] = ContextVar("llm_call_count", default=0)
_llm_call_limit_ctx: ContextVar[int | None] = ContextVar("llm_call_limit", default=None)


def start_llm_call_tracking(limit: int) -> None:
    """Reset the request-local logical LLM operation counter."""
    _llm_call_count_ctx.set(0)
    _llm_call_limit_ctx.set(max(0, limit))


def get_llm_call_count() -> int:
    return _llm_call_count_ctx.get()


def _consume_llm_call() -> bool:
    count = _llm_call_count_ctx.get()
    limit = _llm_call_limit_ctx.get()
    if limit is not None and count >= limit:
        logger.warning("LLM logical call budget exhausted: %d/%d", count, limit)
        return False
    _llm_call_count_ctx.set(count + 1)
    return True

# ── Fallback replies when LLM is unavailable ──────────────────

FALLBACK_REPLIES = [
    "我在。你可以慢慢说，我会先陪你把这部分感受理清楚。",
    "我听到了。你愿意从最让你放不下的那一小部分开始说吗？",
    "嗯，我在听。不需要急着说清楚，就这样慢慢聊就好。",
    "谢谢你和我说这些。我想多了解一点你的感受。",
    "我在这里。你可以想到什么就说什么。",
]

FALLBACK_EMOTION_RESULT = {
    "emotion": "neutral",
    "emotion_score": 0.35,
    "risk_level": 0,
    "risk_reason": None,
}


class LLMClient:
    """Unified wrapper over OpenAI-compatible chat completions."""

    MAX_RETRIES = 0
    RETRY_BASE_DELAY = 1.0  # seconds

    def __init__(self) -> None:
        self.provider = settings.llm_provider
        self.model = settings.llm_model
        self._client: OpenAI | None = None

    @property
    def client(self) -> OpenAI:
        if self._client is None:
            self._client = OpenAI(
                api_key=settings.llm_api_key or "sk-placeholder",
                base_url=settings.llm_base_url,
                timeout=settings.llm_timeout_seconds,
                max_retries=0,  # We handle retries ourselves
            )
        return self._client

    @property
    def available(self) -> bool:
        api_key = settings.llm_api_key.strip()
        placeholders = {"your-api-key-here", "sk-placeholder", "change-me"}
        return bool(api_key and api_key.lower() not in placeholders)

    # ── Retry helpers ──────────────────────────────────────────

    def _should_retry(self, exc: Exception) -> bool:
        """Return True for transient errors that warrant a retry."""
        if isinstance(exc, (APIConnectionError, APITimeoutError)):
            return True
        if isinstance(exc, RateLimitError):  # 429
            return True
        if isinstance(exc, APIStatusError):
            # Retry 5xx (server errors), not 4xx (client errors)
            return 500 <= exc.status_code < 600
        return False

    # ── Public API ────────────────────────────────────────────

    def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        """Send a chat completion request, return the reply text.

        Falls back to a pre-written reply when the provider fails or times out.
        """
        if not self.available:
            logger.warning("LLM not configured — using fallback reply")
            return self._fallback_reply()
        if not _consume_llm_call():
            return self._fallback_reply()

        for attempt in range(self.MAX_RETRIES + 1):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=kwargs.get("temperature", 0.8),
                    max_tokens=kwargs.get("max_tokens", 512),
                )
                content = response.choices[0].message.content
                return content.strip() if content else self._fallback_reply()
            except Exception as exc:
                if attempt < self.MAX_RETRIES and self._should_retry(exc):
                    delay = self.RETRY_BASE_DELAY * (2 ** attempt)
                    logger.warning(
                        "LLM chat attempt %d/%d failed, retrying in %.1fs: %s",
                        attempt + 1, self.MAX_RETRIES + 1, delay, exc,
                    )
                    time.sleep(delay)
                    continue
                logger.error("LLM chat failed (attempt %d/%d): %s", attempt + 1, self.MAX_RETRIES + 1, exc)
                return self._fallback_reply()
        return self._fallback_reply()

    def json_chat(
        self,
        messages: list[dict[str, str]],
        **kwargs: Any,
    ) -> dict[str, object]:
        """Send a chat completion with structured JSON output expectation.

        Tries to parse the response as JSON and falls back gracefully.
        """
        if not self.available:
            logger.warning("LLM not configured — returning fallback analysis")
            return dict(FALLBACK_EMOTION_RESULT)
        if not _consume_llm_call():
            return dict(FALLBACK_EMOTION_RESULT)

        for attempt in range(self.MAX_RETRIES + 1):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=kwargs.get("temperature", 0.3),
                    max_tokens=kwargs.get("max_tokens", 256),
                    response_format={"type": "json_object"},
                )
                content = response.choices[0].message.content
                if content:
                    return json.loads(content)
            except json.JSONDecodeError as exc:
                logger.error("LLM returned invalid JSON: %s", exc)
                return dict(FALLBACK_EMOTION_RESULT)
            except Exception as exc:
                if attempt < self.MAX_RETRIES and self._should_retry(exc):
                    delay = self.RETRY_BASE_DELAY * (2 ** attempt)
                    logger.warning(
                        "LLM json_chat attempt %d/%d failed, retrying in %.1fs: %s",
                        attempt + 1, self.MAX_RETRIES + 1, delay, exc,
                    )
                    time.sleep(delay)
                    continue
                logger.error("LLM json_chat failed (attempt %d/%d): %s", attempt + 1, self.MAX_RETRIES + 1, exc)

        return dict(FALLBACK_EMOTION_RESULT)

    # ── Helpers ────────────────────────────────────────────────

    def _fallback_reply(self) -> str:
        import random
        return random.choice(FALLBACK_REPLIES)


# ── Module-level singleton ────────────────────────────────────

llm_client = LLMClient()
