"""Unit tests for Redis cache service (graceful degradation)."""

from unittest.mock import MagicMock, patch

import pytest

from app.services.cache_service import CacheService


class TestCacheServiceUnavailable:
    """When Redis is not available, all operations are safe no-ops."""

    def test_get_returns_none_when_unavailable(self):
        svc = CacheService()
        svc._available = False
        assert svc.get("any_key") is None

    def test_set_returns_false_when_unavailable(self):
        svc = CacheService()
        svc._available = False
        assert svc.set("any_key", "value") is False

    def test_delete_returns_false_when_unavailable(self):
        svc = CacheService()
        svc._available = False
        assert svc.delete("any_key") is False

    def test_available_property_cached_on_failure(self):
        """Once checked and found unavailable, stays unavailable."""
        svc = CacheService()
        svc._available = False
        assert not svc.available

    def test_domain_methods_graceful(self):
        svc = CacheService()
        svc._available = False
        assert svc.get_memories(1) is None
        assert svc.get_styles(1) is None
        assert svc.set_memories(1, []) is False
        assert svc.set_styles(1, []) is False
        svc.invalidate_user(1)  # should not raise


class TestCacheServiceWithMockRedis:
    """Test cache logic with a mocked Redis client."""

    @pytest.fixture
    def mock_redis(self):
        with patch("redis.Redis") as mock:
            client = MagicMock()
            client.ping.return_value = True
            mock.from_url.return_value = client
            yield client

    def test_cache_set_and_get(self, mock_redis):
        import json

        mock_redis.get.return_value = json.dumps({"hello": "world"})

        svc = CacheService()
        svc._client = mock_redis
        svc._available = True

        result = svc.get("test_key")
        assert result == {"hello": "world"}
        mock_redis.get.assert_called_once_with("test_key")

    def test_cache_miss_returns_none(self, mock_redis):
        mock_redis.get.return_value = None

        svc = CacheService()
        svc._client = mock_redis
        svc._available = True

        result = svc.get("missing_key")
        assert result is None

    def test_cache_set_calls_setex(self, mock_redis):
        svc = CacheService()
        svc._client = mock_redis
        svc._available = True

        svc.set("key", {"data": 1}, ttl=60)
        mock_redis.setex.assert_called_once()

    def test_cache_get_handles_json_error(self, mock_redis):
        mock_redis.get.return_value = "not valid json{{{"

        svc = CacheService()
        svc._client = mock_redis
        svc._available = True

        result = svc.get("bad_key")
        assert result is None

    def test_invalidate_user_clears_both_keys(self, mock_redis):
        svc = CacheService()
        svc._client = mock_redis
        svc._available = True

        svc.invalidate_user(42)
        assert mock_redis.delete.call_count == 2
