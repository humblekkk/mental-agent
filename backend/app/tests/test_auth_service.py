"""Unit tests for auth_service."""

import pytest
from sqlalchemy.orm import Session

from app.services.auth_service import (
    create_user,
    get_user_by_username,
    serialize_user,
    update_profile,
    verify_password,
)


class TestUserCreation:
    def test_create_user_success(self, db: Session):
        user = create_user(db, username="alice", password="secret123", nickname="Alice")
        assert user.id is not None
        assert user.username == "alice"
        assert user.nickname == "Alice"
        assert user.password_hash != "secret123"  # hashed, not plaintext

    def test_create_user_default_nickname(self, db: Session):
        user = create_user(db, username="bob", password="secret123")
        # When nickname is None, it defaults to username
        assert user.nickname == "bob"

    def test_get_by_username_found(self, db: Session):
        create_user(db, username="carol", password="pass1234")
        found = get_user_by_username(db, "carol")
        assert found is not None
        assert found.username == "carol"

    def test_get_by_username_not_found(self, db: Session):
        found = get_user_by_username(db, "nonexistent")
        assert found is None


class TestPasswordVerification:
    def test_verify_correct_password(self, db: Session):
        user = create_user(db, username="dave", password="mypassword")
        assert verify_password("mypassword", user.password_hash) is True

    def test_verify_wrong_password(self, db: Session):
        user = create_user(db, username="eve", password="correct")
        assert verify_password("wrong", user.password_hash) is False


class TestSerializeUser:
    def test_serialize_includes_expected_fields(self, db: Session):
        user = create_user(db, username="frank", password="pw123456", nickname="Frank")
        data = serialize_user(user)
        assert data["username"] == "frank"
        assert data["nickname"] == "Frank"
        assert "token" in data
        assert data["token_type"] == "bearer"

    def test_serialize_fields(self, db: Session):
        user = create_user(db, username="grace", password="pw123456", nickname="Grace")
        data = serialize_user(user)
        assert data["nickname"] == "Grace"
        assert data["avatar_url"] is None


class TestUpdateProfile:
    def test_update_nickname(self, db: Session):
        user = create_user(db, username="hank", password="pw123456", nickname="Old")
        updated = update_profile(db, user=user, nickname="NewName")
        assert updated.nickname == "NewName"

    def test_update_avatar(self, db: Session):
        user = create_user(db, username="iris", password="pw123456")
        updated = update_profile(db, user=user, avatar_url="https://example.com/avatar.png")
        assert updated.avatar_url == "https://example.com/avatar.png"

    def test_update_none_fields_no_change(self, db: Session):
        user = create_user(db, username="jack", password="pw123456", nickname="Jack")
        updated = update_profile(db, user=user)  # no fields to update
        assert updated.nickname == "Jack"  # unchanged
