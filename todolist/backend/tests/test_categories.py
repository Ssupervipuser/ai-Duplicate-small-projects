"""Tests for the Categories CRUD API.

NOTE: This test file creates its own SQLite engine with StaticPool to avoid
the per-connection in-memory database issue that causes "no such table" errors
after db.commit() releases the connection.
"""

import pytest
from fastapi.testclient import TestClient
from fastapi import FastAPI
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from routers.categories import router as categories_router
from database import get_db, Base


@pytest.fixture
def db_session():
    """Create an isolated in-memory database for each test.

    Uses StaticPool so that all operations (including refresh() after commit())
    go through the same connection and see the same database.
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)

    TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db_session):
    """Create a TestClient with the database dependency overridden to use the
    test db_session."""
    app = FastAPI()
    app.include_router(categories_router)

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


# ── GET / —— list ──────────────────────────────────────────────────────────────

class TestListCategories:
    def test_empty_list(self, client):
        """GET /categories/ returns [] when no categories exist."""
        response = client.get("/api/v1/categories/")
        assert response.status_code == 200
        assert response.json() == []

    def test_list_after_create(self, client):
        """GET /categories/ returns created categories."""
        client.post("/api/v1/categories/", json={"name": "Work"})
        response = client.get("/api/v1/categories/")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["name"] == "Work"


# ── POST / —— create ──────────────────────────────────────────────────────────

class TestCreateCategory:
    def test_create_success(self, client):
        """POST /categories/ with valid name returns 201 + CategoryResponse."""
        response = client.post("/api/v1/categories/", json={"name": "Personal"})
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Personal"
        assert "id" in data
        assert isinstance(data["id"], int)

    def test_create_duplicate_name_returns_409(self, client):
        """POST /categories/ with duplicate name returns 409."""
        client.post("/api/v1/categories/", json={"name": "Work"})
        response = client.post("/api/v1/categories/", json={"name": "Work"})
        assert response.status_code == 409

    def test_create_empty_name_returns_422(self, client):
        """POST /categories/ with empty name returns 422 (Pydantic validation)."""
        response = client.post("/api/v1/categories/", json={"name": ""})
        assert response.status_code == 422


# ── GET /{id} —— read one ──────────────────────────────────────────────────────

class TestGetCategory:
    def test_get_success(self, client):
        """GET /categories/{id} returns the category."""
        create_resp = client.post("/api/v1/categories/", json={"name": "Work"})
        cat_id = create_resp.json()["id"]

        response = client.get(f"/api/v1/categories/{cat_id}")
        assert response.status_code == 200
        assert response.json()["name"] == "Work"

    def test_get_not_found_returns_404(self, client):
        """GET /categories/{id} for non-existent id returns 404."""
        response = client.get("/api/v1/categories/999")
        assert response.status_code == 404
        assert "detail" in response.json()


# ── PUT /{id} —— update ───────────────────────────────────────────────────────

class TestUpdateCategory:
    def test_update_success(self, client):
        """PUT /categories/{id} with new name returns updated category."""
        create_resp = client.post("/api/v1/categories/", json={"name": "Work"})
        cat_id = create_resp.json()["id"]

        response = client.put(f"/api/v1/categories/{cat_id}", json={"name": "Office"})
        assert response.status_code == 200
        assert response.json()["name"] == "Office"

    def test_update_not_found_returns_404(self, client):
        """PUT /categories/{id} for non-existent id returns 404 with detail."""
        response = client.put("/api/v1/categories/999", json={"name": "Ghost"})
        assert response.status_code == 404
        assert "detail" in response.json()

    def test_update_duplicate_name_returns_409(self, client):
        """PUT /categories/{id} with a name that belongs to another category returns 409."""
        client.post("/api/v1/categories/", json={"name": "Work"})
        create_resp = client.post("/api/v1/categories/", json={"name": "Personal"})
        other_id = create_resp.json()["id"]

        response = client.put(
            f"/api/v1/categories/{other_id}", json={"name": "Work"}
        )
        assert response.status_code == 409
        assert "detail" in response.json()

    def test_update_empty_name_returns_422(self, client):
        """PUT /categories/{id} with empty name returns 422 (Pydantic validation)."""
        create_resp = client.post("/api/v1/categories/", json={"name": "Work"})
        cat_id = create_resp.json()["id"]

        response = client.put(f"/api/v1/categories/{cat_id}", json={"name": ""})
        assert response.status_code == 422


# ── DELETE /{id} —— delete ────────────────────────────────────────────────────

class TestDeleteCategory:
    def test_delete_success(self, client):
        """DELETE /categories/{id} returns 204 and removes the category."""
        create_resp = client.post("/api/v1/categories/", json={"name": "Work"})
        cat_id = create_resp.json()["id"]

        response = client.delete(f"/api/v1/categories/{cat_id}")
        assert response.status_code == 204

        # Verify it is gone
        get_resp = client.get(f"/api/v1/categories/{cat_id}")
        assert get_resp.status_code == 404

    def test_delete_not_found_returns_404(self, client):
        """DELETE /categories/{id} for non-existent id returns 404."""
        response = client.delete("/api/v1/categories/999")
        assert response.status_code == 404
        assert "detail" in response.json()

    def test_delete_sets_null_on_associated_todos(self, client, db_session):
        """Deleting a category sets category_id = None on its todos."""
        from models import Todo

        # Create a category via API
        create_resp = client.post("/api/v1/categories/", json={"name": "Work"})
        cat_id = create_resp.json()["id"]

        # Create a todo linked to that category (direct DB insert)
        todo = Todo(title="Test task", category_id=cat_id)
        db_session.add(todo)
        db_session.commit()
        db_session.refresh(todo)
        assert todo.category_id == cat_id

        # Delete the category via API
        del_resp = client.delete(f"/api/v1/categories/{cat_id}")
        assert del_resp.status_code == 204

        # Refresh the todo — category_id should be None
        db_session.refresh(todo)
        assert todo.category_id is None
