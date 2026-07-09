"""Unified LLM Client for 小陪 Emotion Companion AI.

Supports DeepSeek / Qwen / OpenAI via OpenAI-compatible SDK.
"""

import json
import logging
from typing import Any

from openai import OpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)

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
            )
        return self._client

    @property
    def available(self) -> bool:
        return bool(settings.llm_api_key)

    # ── Public API ────────────────────────────────────────────

    def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        """Send a chat completion request, return the reply text.

        Falls back to a random pre-written reply on failure.
        """
        if not self.available:
            logger.warning("LLM not configured — using fallback reply")
            return self._fallback_reply()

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
            logger.error("LLM chat failed: %s", exc)
            return self._fallback_reply()

    def json_chat(
        self,
        messages: list[dict[str, str]],
        **kwargs: Any,
    ) -> dict[str, object]:
        """Send a chat completion with structured JSON output expectation.

        Tries to parse the response as JSON; falls back gracefully.
        """
        if not self.available:
            logger.warning("LLM not configured — returning fallback analysis")
            return dict(FALLBACK_EMOTION_RESULT)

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
        except Exception as exc:
            logger.error("LLM json_chat failed: %s", exc)

        return dict(FALLBACK_EMOTION_RESULT)

    # ── Helpers ────────────────────────────────────────────────

    def _fallback_reply(self) -> str:
        import random
        return random.choice(FALLBACK_REPLIES)


# ── Module-level singleton ────────────────────────────────────

llm_client = LLMClient()
