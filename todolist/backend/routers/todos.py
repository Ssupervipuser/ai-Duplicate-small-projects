"""Todos CRUD router — full REST API for todo items with tag association."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import Todo, Tag, todo_tags
from schemas import TodoCreate, TodoResponse, TodoUpdate

router = APIRouter(prefix="/api/v1/todos", tags=["todos"])


def _todo_to_response(todo: Todo) -> TodoResponse:
    """Convert a Todo ORM instance to a TodoResponse."""
    return TodoResponse(
        id=todo.id,
        title=todo.title,
        completed=todo.completed,
        category_id=todo.category_id,
        category_name=todo.category.name if todo.category else None,
        tags=[{"id": t.id, "name": t.name} for t in todo.tags],
        created_at=todo.created_at,
    )


@router.get("", response_model=list[TodoResponse])
def list_todos(
    category_id: int | None = None,
    tag_id: int | None = None,
    completed: bool | None = None,
    db: Session = Depends(get_db),
):
    """List all todos with optional filters. Ordered by created_at DESC."""
    query = db.query(Todo)

    if category_id is not None:
        query = query.filter(Todo.category_id == category_id)
    if tag_id is not None:
        query = query.join(todo_tags).filter(todo_tags.c.tag_id == tag_id)
    if completed is not None:
        query = query.filter(Todo.completed == completed)

    todos = query.order_by(Todo.created_at.desc()).all()
    return [_todo_to_response(t) for t in todos]


@router.post("", status_code=status.HTTP_201_CREATED, response_model=TodoResponse)
def create_todo(
    payload: TodoCreate,
    db: Session = Depends(get_db),
):
    """Create a new todo. Optionally assign category and/or tags."""
    todo = Todo(title=payload.title, category_id=payload.category_id)
    db.add(todo)
    db.flush()  # get todo.id before tag processing

    if payload.tag_names:
        # Deduplicate while preserving order
        seen = set()
        unique_names: list[str] = []
        for name in payload.tag_names:
            stripped = name.strip()
            if stripped and stripped.lower() not in seen:
                seen.add(stripped.lower())
                unique_names.append(stripped)

        for name in unique_names:
            tag = db.query(Tag).filter(Tag.name == name).first()
            if not tag:
                tag = Tag(name=name)
                db.add(tag)
                db.flush()
            if tag not in todo.tags:
                todo.tags.append(tag)

    db.commit()
    db.refresh(todo)
    return _todo_to_response(todo)


@router.get("/{todo_id}", response_model=TodoResponse)
def get_todo(todo_id: int, db: Session = Depends(get_db)):
    """Get a single todo by ID."""
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found")
    return _todo_to_response(todo)


@router.put("/{todo_id}", response_model=TodoResponse)
def update_todo(
    todo_id: int,
    payload: TodoUpdate,
    db: Session = Depends(get_db),
):
    """Update a todo's title, completed status, or category_id."""
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(todo, field, value)

    db.commit()
    db.refresh(todo)
    return _todo_to_response(todo)


@router.delete("/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_todo(todo_id: int, db: Session = Depends(get_db)):
    """Delete a todo. Junction table rows are removed via CASCADE."""
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found")

    db.delete(todo)
    db.commit()


@router.post("/{todo_id}/tags", response_model=TodoResponse)
def add_tag_to_todo(
    todo_id: int,
    payload: dict,
    db: Session = Depends(get_db),
):
    """Associate a tag (by name) with a todo. Auto-creates tag if it doesn't exist."""
    name = payload.get("name", "").strip()
    if not name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Tag name is required",
        )

    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found")

    tag = db.query(Tag).filter(Tag.name == name).first()
    if not tag:
        tag = Tag(name=name)
        db.add(tag)
        db.flush()

    if tag not in todo.tags:
        todo.tags.append(tag)

    db.commit()
    db.refresh(todo)
    return _todo_to_response(todo)


@router.delete("/{todo_id}/tags/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_tag_from_todo(todo_id: int, tag_id: int, db: Session = Depends(get_db)):
    """Remove a tag association from a todo."""
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found")

    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if not tag:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tag not found")

    if tag not in todo.tags:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tag is not associated with this todo",
        )

    todo.tags.remove(tag)
    db.commit()
