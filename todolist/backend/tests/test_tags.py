"""Tests for the Tags CRUD API.

Each test creates a fresh FastAPI app with an isolated in-memory SQLite database
backed by a StaticPool, ensuring cross-test isolation without relying on
conftest's engine (which creates per-thread in-memory DBs).
"""

import pytest
from fastapi import FastAPI, status
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from models import Tag, Todo, todo_tags
from routers.tags import router as tags_router


@pytest.fixture
def db_session():
    """Create a fresh in-memory SQLite database for each test.

    StaticPool ensures the same in-memory DB is used across all threads
    (TestClient runs the ASGI app in a worker thread).
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


def _build_test_client(db_session):
    """Create a FastAPI app with the tags router using the given DB session."""

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app = FastAPI()
    app.include_router(tags_router)
    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


# ── Tests ─────────────────────────────────────────────────────────────────────


class TestListTags:
    def test_list_empty(self, db_session):
        client = _build_test_client(db_session)
        resp = client.get("/api/v1/tags")
        assert resp.status_code == status.HTTP_200_OK
        assert resp.json() == []

    def test_list_after_create(self, db_session):
        client = _build_test_client(db_session)
        client.post("/api/v1/tags", json={"name": "urgent"})
        client.post("/api/v1/tags", json={"name": "chore"})
        resp = client.get("/api/v1/tags")
        assert resp.status_code == status.HTTP_200_OK
        data = resp.json()
        assert len(data) == 2
        names = {t["name"] for t in data}
        assert names == {"urgent", "chore"}


class TestCreateTag:
    def test_create_success(self, db_session):
        client = _build_test_client(db_session)
        resp = client.post("/api/v1/tags", json={"name": "urgent"})
        assert resp.status_code == status.HTTP_201_CREATED
        data = resp.json()
        assert data["name"] == "urgent"
        assert data["id"] == 1

    def test_create_duplicate_name_returns_409(self, db_session):
        client = _build_test_client(db_session)
        client.post("/api/v1/tags", json={"name": "urgent"})
        resp = client.post("/api/v1/tags", json={"name": "urgent"})
        assert resp.status_code == status.HTTP_409_CONFLICT

    def test_create_empty_name_returns_422(self, db_session):
        client = _build_test_client(db_session)
        resp = client.post("/api/v1/tags", json={"name": ""})
        assert resp.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


class TestDeleteTag:
    def test_delete_success(self, db_session):
        client = _build_test_client(db_session)
        # Create a tag first
        client.post("/api/v1/tags", json={"name": "delete-me"})
        # Delete it
        resp = client.delete("/api/v1/tags/1")
        assert resp.status_code == status.HTTP_204_NO_CONTENT
        # Verify it's gone
        get_resp = client.get("/api/v1/tags")
        assert get_resp.json() == []

    def test_delete_not_found_returns_404(self, db_session):
        client = _build_test_client(db_session)
        resp = client.delete("/api/v1/tags/999")
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_cascades_junction_table(self, db_session):
        """Deleting a tag must remove its rows from the junction table."""
        client = _build_test_client(db_session)
        # Create a tag and a todo, then associate them
        client.post("/api/v1/tags", json={"name": "chore"})

        todo = Todo(title="Wash dishes")
        tag = db_session.get(Tag, 1)
        todo.tags.append(tag)
        db_session.add(todo)
        db_session.commit()

        # Sanity — junction has one row
        rows_before = db_session.execute(todo_tags.select()).fetchall()
        assert len(rows_before) == 1

        # Delete the tag
        resp = client.delete("/api/v1/tags/1")
        assert resp.status_code == status.HTTP_204_NO_CONTENT

        # Junction table should be empty for that tag
        rows_after = db_session.execute(todo_tags.select()).fetchall()
        assert len(rows_after) == 0

        # The todo should still exist (CASCADE only removes junction rows)
        remaining = db_session.get(Todo, todo.id)
        assert remaining is not None
