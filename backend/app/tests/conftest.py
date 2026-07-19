"""Shared test fixtures for Emotion Companion backend tests.

Uses SQLite in-memory for speed — no external DB needed for unit tests.
Tables are created once per session and cleaned between tests.
"""

from collections.abc import Generator
from datetime import datetime
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import Base, get_db
from app.core.limiter import limiter
from app.main import app

# ── Test database engine (SQLite in-memory) ─────────────────────

TEST_DATABASE_URL = "sqlite:///./test_data.db"

engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_connection, _connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# ── SQLite compatibility: strip MySQL-specific defaults ──────────

def _sqlite_safe_default(col):
    """Replace MySQL-specific 'ON UPDATE CURRENT_TIMESTAMP' with plain CURRENT_TIMESTAMP.

    Preserves the DefaultClause wrapper so SQLAlchemy mapper doesn't choke on __bool__.
    """
    if col.server_default is None:
        return
    import re

    # DefaultClause wraps the actual text value; extract and potentially rewrite it
    raw = str(col.server_default.arg) if hasattr(col.server_default, "arg") else str(col.server_default)
    if "ON UPDATE CURRENT_TIMESTAMP" in raw.upper():
        fixed = re.sub(r"\s+ON UPDATE CURRENT_TIMESTAMP", "", raw, flags=re.IGNORECASE)
        from sqlalchemy import DefaultClause

        col.server_default = DefaultClause(text(fixed))


# ── Module-level table creation ─────────────────────────────────

# Import models to register them with Base
from app.models.agent_preference import AgentPreference  # noqa: E402,F401
from app.models.conversation import Conversation  # noqa: E402,F401
from app.models.conversation_session import ConversationSession  # noqa: E402,F401
from app.models.emotion_pattern import EmotionPattern  # noqa: E402,F401
from app.models.feedback import Feedback  # noqa: E402,F401
from app.models.memory import Memory  # noqa: E402,F401
from app.models.style_log import StyleLog  # noqa: E402,F401
from app.models.user import User  # noqa: E402,F401

# Patch columns for SQLite before creating tables
from sqlalchemy import BigInteger, Index, Integer  # noqa: E402

for table in Base.metadata.tables.values():
    for col in table.columns:
        _sqlite_safe_default(col)
        # SQLite autoincrement only works with INTEGER PRIMARY KEY, not BIGINT
        if isinstance(col.type, BigInteger) and col.primary_key:
            col.type = Integer()
    # Drop MySQL-specific FULLTEXT indexes (SQLite doesn't support them)
    for idx in list(table.indexes):
        if getattr(idx, "kwt", {}).get("mysql_prefix") == "FULLTEXT":
            table.indexes.discard(idx)

# Create all tables once
Base.metadata.create_all(bind=engine)


# ── Cleanup after all tests ──────────────────────────────────────

import atexit  # noqa: E402
import os     # noqa: E402

DB_FILE = "test_data.db"


@atexit.register
def _cleanup_test_db():
    """Delete the test SQLite file when the test process exits."""
    engine.dispose()
    try:
        os.remove(DB_FILE)
    except FileNotFoundError:
        pass


# ── Fixtures ────────────────────────────────────────────────────


@pytest.fixture(autouse=True)
def clean_tables():
    """Truncate all tables before each test to ensure isolation."""
    # Import models
    from app.models.agent_preference import AgentPreference  # noqa: F401
    from app.models.conversation import Conversation  # noqa: F401
    from app.models.conversation_session import ConversationSession  # noqa: F401
    from app.models.emotion_pattern import EmotionPattern  # noqa: F401
    from app.models.feedback import Feedback  # noqa: F401
    from app.models.memory import Memory  # noqa: F401
    from app.models.style_log import StyleLog  # noqa: F401
    from app.models.user import User  # noqa: F401

    # Delete all data before each test
    session = TestingSessionLocal()
    try:
        for table in reversed(Base.metadata.sorted_tables):
            session.execute(table.delete())
        session.commit()
    finally:
        session.close()

    # Reset rate limiter between tests to avoid spurious 429 errors
    try:
        from slowapi.storage import MemoryStorage
        if hasattr(limiter, "_storage") and isinstance(limiter._storage, MemoryStorage):
            limiter._storage.clear()
    except Exception:
        pass


@pytest.fixture
def db() -> Generator[Session, None, None]:
    """Provide a clean database session with rollback after each test."""
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def client(db: Session) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient with the test DB injected."""

    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers() -> dict[str, str]:
    """Create a test user in DB and return an auth header (bypasses API rate limits)."""
    from app.models.user import User
    from app.services.auth_service import create_access_token, hash_password

    session = TestingSessionLocal()
    user = User(
        username="authtest",
        password_hash=hash_password("test123456"),
        nickname="AuthTest",
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    token = create_access_token(user_id=user.id)
    session.close()
    return {"Authorization": f"Bearer {token}"}
