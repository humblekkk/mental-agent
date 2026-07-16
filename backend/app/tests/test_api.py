"""API integration tests via FastAPI TestClient."""

from fastapi.testclient import TestClient


class TestHealthAPI:
    def test_health_returns_ok(self, client: TestClient):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert data["data"]["status"] == "ok"

    def test_health_includes_db_status(self, client: TestClient):
        resp = client.get("/api/health")
        data = resp.json()
        assert data["data"]["db"] == "connected"


class TestAuthAPI:
    def test_register_success(self, client: TestClient):
        resp = client.post(
            "/api/auth/register",
            json={"username": "newuser", "password": "pass123456", "nickname": "New"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert data["data"]["username"] == "newuser"

    def test_register_duplicate_rejected(self, client: TestClient):
        client.post(
            "/api/auth/register",
            json={"username": "dup", "password": "pass123456"},
        )
        resp = client.post(
            "/api/auth/register",
            json={"username": "dup", "password": "pass123456"},
        )
        assert resp.status_code == 409

    def test_register_short_password_rejected(self, client: TestClient):
        resp = client.post(
            "/api/auth/register",
            json={"username": "user", "password": "12345", "nickname": "Test"},
        )
        assert resp.status_code == 422  # Validation error

    def test_login_success(self, client: TestClient):
        client.post(
            "/api/auth/register",
            json={"username": "loginuser", "password": "pass123456"},
        )
        resp = client.post(
            "/api/auth/login",
            json={"username": "loginuser", "password": "pass123456"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "token" in data["data"]
        assert data["data"]["token_type"] == "bearer"

    def test_login_wrong_password(self, client: TestClient):
        client.post(
            "/api/auth/register",
            json={"username": "wrongpw", "password": "correctpw"},
        )
        resp = client.post(
            "/api/auth/login",
            json={"username": "wrongpw", "password": "wrongpw"},
        )
        assert resp.status_code == 401


class TestMemoryAPI:
    def test_list_memories_empty(self, client: TestClient, auth_headers: dict):
        resp = client.get("/api/memory", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["data"]["items"] == []

    def test_create_and_list_memory(self, client: TestClient, auth_headers: dict):
        resp = client.post(
            "/api/memory",
            json={
                "type": "experience",
                "content": "用户曾在上海工作",
                "importance": 3,
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        mem_id = data["data"]["id"]

        # List should include it
        list_resp = client.get("/api/memory", headers=auth_headers)
        items = list_resp.json()["data"]["items"]
        assert len(items) == 1
        assert items[0]["content"] == "用户曾在上海工作"

    def test_update_memory(self, client: TestClient, auth_headers: dict):
        create_resp = client.post(
            "/api/memory",
            json={"type": "experience", "content": "original"},
            headers=auth_headers,
        )
        mem_id = create_resp.json()["data"]["id"]

        update_resp = client.put(
            f"/api/memory/{mem_id}",
            json={"content": "updated"},
            headers=auth_headers,
        )
        assert update_resp.status_code == 200
        assert update_resp.json()["data"]["content"] == "updated"

    def test_delete_memory(self, client: TestClient, auth_headers: dict):
        create_resp = client.post(
            "/api/memory",
            json={"type": "experience", "content": "to delete"},
            headers=auth_headers,
        )
        mem_id = create_resp.json()["data"]["id"]

        del_resp = client.delete(f"/api/memory/{mem_id}", headers=auth_headers)
        assert del_resp.status_code == 200

        # Should not appear in list anymore
        list_resp = client.get("/api/memory", headers=auth_headers)
        assert list_resp.json()["data"]["items"] == []

    def test_get_nonexistent_memory_404(self, client: TestClient, auth_headers: dict):
        resp = client.put("/api/memory/99999", json={"content": "nope"}, headers=auth_headers)
        assert resp.status_code == 404

    def test_memory_requires_auth(self, client: TestClient):
        """Memory endpoints should reject unauthenticated requests."""
        resp = client.get("/api/memory")
        assert resp.status_code in (401, 403)


class TestVoiceAPI:
    def test_list_voices(self, client: TestClient):
        resp = client.get("/api/voice/voices")
        assert resp.status_code == 200
        voices = resp.json()["data"]
        assert len(voices) >= 4


class TestProfileAPI:
    def test_update_profile_requires_auth(self, client: TestClient):
        resp = client.put(
            "/api/auth/profile",
            json={"nickname": "NoAuth"},
        )
        # Should be rejected — no auth header
        assert resp.status_code in (401, 403)

    def test_update_profile_with_auth(self, client: TestClient, auth_headers: dict):
        resp = client.put(
            "/api/auth/profile",
            json={"nickname": "Authed User"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["nickname"] == "Authed User"


class TestFeedbackAPI:
    def test_submit_feedback(self, client: TestClient, auth_headers: dict):
        """Submit a thumbs-up rating for an assistant message."""
        # Create a conversation via chat endpoint so we have an assistant message
        chat_resp = client.post(
            "/api/chat",
            json={"message": "hello", "voice_input": False},
            headers=auth_headers,
        )
        assert chat_resp.status_code == 200
        messages = chat_resp.json()["data"]["messages"]
        assistant_msg = next(m for m in messages if m["role"] == "assistant")

        resp = client.post(
            "/api/feedback",
            json={
                "conversation_id": assistant_msg["id"],
                "rating": 1,
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert data["data"]["rating"] == 1
        assert data["data"]["conversation_id"] == assistant_msg["id"]

    def test_submit_feedback_negative(self, client: TestClient, auth_headers: dict):
        """Submit a thumbs-down rating."""
        chat_resp = client.post(
            "/api/chat",
            json={"message": "test", "voice_input": False},
            headers=auth_headers,
        )
        messages = chat_resp.json()["data"]["messages"]
        assistant_msg = next(m for m in messages if m["role"] == "assistant")

        resp = client.post(
            "/api/feedback",
            json={
                "conversation_id": assistant_msg["id"],
                "rating": -1,
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["rating"] == -1

    def test_get_feedback_summary(self, client: TestClient, auth_headers: dict):
        """Feedback summary endpoint returns aggregated stats."""
        # Create two conversations and rate them
        chat1 = client.post(
            "/api/chat",
            json={"message": "msg1", "voice_input": False},
            headers=auth_headers,
        )
        assistant1 = next(
            m for m in chat1.json()["data"]["messages"] if m["role"] == "assistant"
        )
        client.post(
            "/api/feedback",
            json={"conversation_id": assistant1["id"], "rating": 1},
            headers=auth_headers,
        )

        chat2 = client.post(
            "/api/chat",
            json={"message": "msg2", "voice_input": False},
            headers=auth_headers,
        )
        assistant2 = next(
            m for m in chat2.json()["data"]["messages"] if m["role"] == "assistant"
        )
        client.post(
            "/api/feedback",
            json={"conversation_id": assistant2["id"], "rating": -1},
            headers=auth_headers,
        )

        resp = client.get("/api/feedback/summary", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["total"] == 2
        assert data["thumbs_up"] == 1
        assert data["thumbs_down"] == 1

    def test_submit_feedback_invalid_rating(self, client: TestClient, auth_headers: dict):
        """Rating outside [-1, 1] range is rejected."""
        resp = client.post(
            "/api/feedback",
            json={"conversation_id": 1, "rating": 5},
            headers=auth_headers,
        )
        assert resp.status_code == 422

    def test_feedback_requires_auth(self, client: TestClient):
        """Feedback endpoints should reject unauthenticated requests."""
        resp = client.post(
            "/api/feedback",
            json={"conversation_id": 1, "rating": 1},
        )
        assert resp.status_code in (401, 403)

    def test_get_and_reset_agent_preferences(self, client: TestClient, auth_headers: dict):
        resp = client.get("/api/feedback/preferences", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["question_frequency"] == "balanced"

        reset_resp = client.delete("/api/feedback/preferences", headers=auth_headers)
        assert reset_resp.status_code == 200
        assert reset_resp.json()["data"]["strategy_weights"] == {}

    def test_feedback_reason_requires_thumbs_down(self, client: TestClient, auth_headers: dict):
        resp = client.post(
            "/api/feedback",
            json={"conversation_id": 1, "rating": 1, "reason": "too_long"},
            headers=auth_headers,
        )
        assert resp.status_code == 422

