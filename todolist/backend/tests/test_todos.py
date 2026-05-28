"""Tests for the Todos CRUD router — ≥19 test cases covering all paths."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from models import Category, Tag
from routers.todos import router


def _make_app_and_client():
    """Create a fresh FastAPI app + TestClient with an isolated in-memory DB.

    Uses StaticPool so that SQLite :memory: connection is shared across
    threads (TestClient runs the ASGI app on a background thread).
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = override_get_db
    return app, TestClient(app), TestSession


# ── Happy path tests ───────────────────────────────────────────────────────────


def test_create_todo():
    """POST /api/v1/todos — create a basic todo."""
    _, client, _ = _make_app_and_client()

    resp = client.post("/api/v1/todos", json={"title": "Buy milk"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "Buy milk"
    assert data["completed"] is False
    assert data["category_id"] is None
    assert data["tags"] == []
    assert "id" in data
    assert "created_at" in data


def test_list_todos_empty():
    """GET /api/v1/todos — returns empty list when no todos exist."""
    _, client, _ = _make_app_and_client()

    resp = client.get("/api/v1/todos")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_todos_with_items():
    """GET /api/v1/todos — returns todos ordered by created_at DESC."""
    _, client, _ = _make_app_and_client()

    client.post("/api/v1/todos", json={"title": "First"})
    client.post("/api/v1/todos", json={"title": "Second"})
    client.post("/api/v1/todos", json={"title": "Third"})

    resp = client.get("/api/v1/todos")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 3
    # Most recent first
    assert data[0]["title"] == "Third"
    assert data[2]["title"] == "First"


def test_get_todo_by_id():
    """GET /api/v1/todos/{id} — returns the correct todo."""
    _, client, _ = _make_app_and_client()

    create_resp = client.post("/api/v1/todos", json={"title": "My todo"})
    todo_id = create_resp.json()["id"]

    resp = client.get(f"/api/v1/todos/{todo_id}")
    assert resp.status_code == 200
    assert resp.json()["title"] == "My todo"


def test_update_todo_title():
    """PUT /api/v1/todos/{id} — updates the title."""
    _, client, _ = _make_app_and_client()

    create_resp = client.post("/api/v1/todos", json={"title": "Old title"})
    todo_id = create_resp.json()["id"]

    resp = client.put(f"/api/v1/todos/{todo_id}", json={"title": "New title"})
    assert resp.status_code == 200
    assert resp.json()["title"] == "New title"


def test_update_todo_completed():
    """PUT /api/v1/todos/{id} — marks a todo as completed."""
    _, client, _ = _make_app_and_client()

    create_resp = client.post("/api/v1/todos", json={"title": "Task"})
    todo_id = create_resp.json()["id"]
    assert create_resp.json()["completed"] is False

    resp = client.put(f"/api/v1/todos/{todo_id}", json={"completed": True})
    assert resp.status_code == 200
    assert resp.json()["completed"] is True


def test_update_todo_category():
    """PUT /api/v1/todos/{id} — updates the category_id."""
    _, client, session_cls = _make_app_and_client()
    db = session_cls()

    cat = Category(name="Work")
    db.add(cat)
    db.commit()
    cat_id = cat.id
    db.close()

    create_resp = client.post("/api/v1/todos", json={"title": "Task"})
    todo_id = create_resp.json()["id"]

    resp = client.put(f"/api/v1/todos/{todo_id}", json={"category_id": cat_id})
    assert resp.status_code == 200
    assert resp.json()["category_id"] == cat_id
    assert resp.json()["category_name"] == "Work"


def test_delete_todo():
    """DELETE /api/v1/todos/{id} — removes the todo (204)."""
    _, client, _ = _make_app_and_client()

    create_resp = client.post("/api/v1/todos", json={"title": "Delete me"})
    todo_id = create_resp.json()["id"]

    resp = client.delete(f"/api/v1/todos/{todo_id}")
    assert resp.status_code == 204

    # Verify it's gone
    get_resp = client.get(f"/api/v1/todos/{todo_id}")
    assert get_resp.status_code == 404


def test_add_tag_existing():
    """POST /api/v1/todos/{id}/tags — associates an existing tag."""
    _, client, session_cls = _make_app_and_client()
    db = session_cls()

    tag = Tag(name="urgent")
    db.add(tag)
    db.commit()
    db.close()

    create_resp = client.post("/api/v1/todos", json={"title": "Task"})
    todo_id = create_resp.json()["id"]

    resp = client.post(f"/api/v1/todos/{todo_id}/tags", json={"name": "urgent"})
    assert resp.status_code == 200
    tags = resp.json()["tags"]
    assert len(tags) == 1
    assert tags[0]["name"] == "urgent"


def test_add_tag_autocreate():
    """POST /api/v1/todos/{id}/tags — auto-creates a tag that doesn't exist yet."""
    _, client, session_cls = _make_app_and_client()

    create_resp = client.post("/api/v1/todos", json={"title": "Task"})
    todo_id = create_resp.json()["id"]

    # Tag "important" doesn't exist yet — should be auto-created
    resp = client.post(f"/api/v1/todos/{todo_id}/tags", json={"name": "important"})
    assert resp.status_code == 200
    tags = resp.json()["tags"]
    assert len(tags) == 1
    assert tags[0]["name"] == "important"

    # Verify tag exists in DB
    db = session_cls()
    tag_in_db = db.query(Tag).filter(Tag.name == "important").first()
    assert tag_in_db is not None
    db.close()


def test_remove_tag():
    """DELETE /api/v1/todos/{id}/tags/{tag_id} — removes tag association (204)."""
    _, client, _ = _make_app_and_client()

    create_resp = client.post(
        "/api/v1/todos",
        json={"title": "Task", "tag_names": ["chore"]},
    )
    todo_id = create_resp.json()["id"]
    tag_id = create_resp.json()["tags"][0]["id"]

    resp = client.delete(f"/api/v1/todos/{todo_id}/tags/{tag_id}")
    assert resp.status_code == 204

    # Verify tag is removed
    get_resp = client.get(f"/api/v1/todos/{todo_id}")
    assert get_resp.json()["tags"] == []


# ── Error path tests ───────────────────────────────────────────────────────────


def test_create_todo_empty_title_422():
    """POST /api/v1/todos — empty title returns 422."""
    _, client, _ = _make_app_and_client()

    resp = client.post("/api/v1/todos", json={"title": ""})
    assert resp.status_code == 422


def test_get_nonexistent_todo_404():
    """GET /api/v1/todos/{id} — non-existent id returns 404."""
    _, client, _ = _make_app_and_client()

    resp = client.get("/api/v1/todos/9999")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Todo not found"


def test_update_nonexistent_todo_404():
    """PUT /api/v1/todos/{id} — non-existent id returns 404."""
    _, client, _ = _make_app_and_client()

    resp = client.put("/api/v1/todos/9999", json={"title": "Nope"})
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Todo not found"


def test_delete_nonexistent_todo_404():
    """DELETE /api/v1/todos/{id} — non-existent id returns 404."""
    _, client, _ = _make_app_and_client()

    resp = client.delete("/api/v1/todos/9999")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Todo not found"


def test_remove_nonexistent_tag_404():
    """DELETE /api/v1/todos/{id}/tags/{tag_id} — non-existent tag returns 404."""
    _, client, _ = _make_app_and_client()

    create_resp = client.post("/api/v1/todos", json={"title": "Task"})
    todo_id = create_resp.json()["id"]

    resp = client.delete(f"/api/v1/todos/{todo_id}/tags/9999")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Tag not found"


def test_add_tag_to_nonexistent_todo_404():
    """POST /api/v1/todos/{id}/tags — non-existent todo returns 404."""
    _, client, _ = _make_app_and_client()

    resp = client.post("/api/v1/todos/9999/tags", json={"name": "urgent"})
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Todo not found"


def test_remove_tag_from_different_todo_404():
    """DELETE .../tags/{tag_id} — tag not linked to this todo returns 404."""
    _, client, _ = _make_app_and_client()

    # Create two todos; add tag to first only
    t1 = client.post("/api/v1/todos", json={"title": "A", "tag_names": ["shared"]}).json()
    t2 = client.post("/api/v1/todos", json={"title": "B"}).json()
    tag_id = t1["tags"][0]["id"]

    resp = client.delete(f"/api/v1/todos/{t2['id']}/tags/{tag_id}")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Tag is not associated with this todo"


# ── Filtering tests ────────────────────────────────────────────────────────────


def test_filter_by_category_id():
    """GET /api/v1/todos?category_id= — filters by category."""
    _, client, session_cls = _make_app_and_client()
    db = session_cls()

    cat_a = Category(name="A")
    cat_b = Category(name="B")
    db.add_all([cat_a, cat_b])
    db.commit()
    cat_a_id = cat_a.id
    cat_b_id = cat_b.id
    db.close()

    client.post("/api/v1/todos", json={"title": "Todo A", "category_id": cat_a_id})
    client.post("/api/v1/todos", json={"title": "Todo B", "category_id": cat_b_id})
    client.post("/api/v1/todos", json={"title": "Todo A2", "category_id": cat_a_id})

    resp = client.get(f"/api/v1/todos?category_id={cat_a_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    assert all(t["category_id"] == cat_a_id for t in data)


def test_filter_by_tag_id():
    """GET /api/v1/todos?tag_id= — filters by tag."""
    _, client, _ = _make_app_and_client()

    t1 = client.post("/api/v1/todos", json={"title": "T1", "tag_names": ["python"]}).json()
    t2 = client.post("/api/v1/todos", json={"title": "T2", "tag_names": ["python"]}).json()
    client.post("/api/v1/todos", json={"title": "T3", "tag_names": ["rust"]})

    tag_id = t1["tags"][0]["id"]

    resp = client.get(f"/api/v1/todos?tag_id={tag_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    ids = {t["id"] for t in data}
    assert ids == {t1["id"], t2["id"]}


def test_filter_by_completed():
    """GET /api/v1/todos?completed=true — filters by completion status."""
    _, client, _ = _make_app_and_client()

    c1 = client.post("/api/v1/todos", json={"title": "Done"})
    c2 = client.post("/api/v1/todos", json={"title": "Also done"})
    c3 = client.post("/api/v1/todos", json={"title": "Not done"})

    client.put(f"/api/v1/todos/{c1.json()['id']}", json={"completed": True})
    client.put(f"/api/v1/todos/{c2.json()['id']}", json={"completed": True})

    resp = client.get("/api/v1/todos?completed=true")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    assert all(t["completed"] is True for t in data)

    resp_false = client.get("/api/v1/todos?completed=false")
    assert resp_false.status_code == 200
    assert len(resp_false.json()) == 1


def test_filter_combined():
    """GET /api/v1/todos — combined category + tag + completed filters."""
    _, client, session_cls = _make_app_and_client()
    db = session_cls()

    cat = Category(name="Dev")
    db.add(cat)
    db.commit()
    cat_id = cat.id
    db.close()

    # Create 3 todos with same category and tag, but different completion
    for title in ["A", "B", "C"]:
        client.post(
            "/api/v1/todos",
            json={"title": title, "category_id": cat_id, "tag_names": ["filter-test"]},
        )

    # Mark first two as completed
    resp_all = client.get("/api/v1/todos")
    for t in resp_all.json()[:2]:
        client.put(f"/api/v1/todos/{t['id']}", json={"completed": True})

    # Get the tag id
    tag_id = resp_all.json()[0]["tags"][0]["id"]

    # Filter: category + tag + completed
    resp = client.get(
        f"/api/v1/todos?category_id={cat_id}&tag_id={tag_id}&completed=true"
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    for t in data:
        assert t["category_id"] == cat_id
        assert t["completed"] is True
        assert any(tg["id"] == tag_id for tg in t["tags"])
