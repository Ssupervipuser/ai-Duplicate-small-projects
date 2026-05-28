"""Test infrastructure: shared fixtures and database setup for pytest."""

import sys
from pathlib import Path

# Ensure backend/ is on sys.path so we can import database, models, etc.
# When running `pytest backend/tests/` from the project root, this makes
# `from database import Base` etc. work without package ceremony.
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base

# ── Test database engine ──────────────────────────────────────────────────────
# In-memory SQLite — fresh per-test-suite engine, data is discarded after each
# test function via the autouse _setup_db fixture.
engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def _setup_db():
    """Create all tables before each test; drop them after.

    This gives every test function a clean slate without cross-test pollution.
    """
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session():
    """Provide a SQLAlchemy session scoped to a single test.

    The session is closed (and its connection returned to the pool) when the
    test finishes. No commit/rollback is performed — the :memory: DB will be
    dropped by _setup_db before the next test anyway.
    """
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
