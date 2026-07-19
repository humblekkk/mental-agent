"""Cache service — Redis-backed with graceful fallback.

Caches hot memories and style preferences with TTL.
Redis is optional — if unavailable, all operations become safe no-ops.
"""

import json
import logging
from typing import Any

import redis

from app.core.config import settings

logger = logging.getLogger(__name__)

DEFAULT_TTL_MEMORIES = 300   # 5 minutes
DEFAULT_TTL_STYLES = 600     # 10 minutes


class CacheService:
    """Redis cache with graceful degradation.

    Follows the same optional-service pattern as EmbeddingService and VectorStore:
    - ``available`` property checks connectivity lazily
    - All operations silently return None/False on failure
    """

    def __init__(self) -> None:
        self._client: redis.Redis | None = None
        self._available: bool | None = None

    @property
    def available(self) -> bool:
        if self._available is None:
            if not getattr(settings, "redis_enabled", True):
                self._available = False
                return False
            try:
                self._client = redis.Redis.from_url(
                    settings.redis_url,
                    socket_connect_timeout=2,
                    socket_timeout=2,
                    decode_responses=True,
                )
                self._client.ping()
                self._available = True
                logger.info("Redis connected")
            except Exception as exc:
                logger.warning("Redis unavailable, caching disabled: %s", exc)
                self._available = False
        return self._available

    def _get_client(self) -> redis.Redis | None:
        if self.available:
            return self._client
        return None

    # ── Generic cache operations ──────────────────────────────────

    def get(self, key: str) -> Any | None:
        client = self._get_client()
        if client is None:
            return None
        try:
            value = client.get(key)
            return json.loads(value) if value else None
        except Exception as exc:
            logger.warning("Cache get failed for key '%s': %s", key, exc)
            return None

    def set(self, key: str, value: Any, ttl: int = 300) -> bool:
        client = self._get_client()
        if client is None:
            return False
        try:
            client.setex(key, ttl, json.dumps(value, default=str))
            return True
        except Exception as exc:
            logger.warning("Cache set failed for key '%s': %s", key, exc)
            return False

    def delete(self, key: str) -> bool:
        client = self._get_client()
        if client is None:
            return False
        try:
            client.delete(key)
            return True
        except Exception as exc:
            logger.warning("Cache delete failed for key '%s': %s", key, exc)
            return False

    def delete_pattern(self, pattern: str) -> bool:
        client = self._get_client()
        if client is None:
            return False
        try:
            keys = list(client.scan_iter(match=pattern, count=100))
            if keys:
                client.delete(*keys)
            return True
        except Exception as exc:
            logger.warning("Cache delete pattern failed for '%s': %s", pattern, exc)
            return False

    # ── Domain-specific helpers ───────────────────────────────────

    def get_memories(self, user_id: int, query_key: str = "") -> list | None:
        suffix = f":{query_key}" if query_key else ""
        return self.get(f"memories:{user_id}{suffix}")

    def set_memories(self, user_id: int, memories: list, query_key: str = "") -> bool:
        suffix = f":{query_key}" if query_key else ""
        return self.set(f"memories:{user_id}{suffix}", memories, DEFAULT_TTL_MEMORIES)

    def get_styles(self, user_id: int) -> list | None:
        return self.get(f"styles:{user_id}")

    def set_styles(self, user_id: int, styles: list) -> bool:
        return self.set(f"styles:{user_id}", styles, DEFAULT_TTL_STYLES)

    def invalidate_user(self, user_id: int) -> None:
        """Clear all cached data for a user (call after memory/style mutations)."""
        self.delete(f"memories:{user_id}")
        self.delete_pattern(f"memories:{user_id}:*")
        self.delete(f"styles:{user_id}")


# Module-level singleton
cache_service = CacheService()
