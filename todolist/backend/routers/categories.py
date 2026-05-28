"""Categories CRUD API router.

Endpoints:
- GET    /api/v1/categories/      — list all categories
- GET    /api/v1/categories/{id}  — get one category
- POST   /api/v1/categories/      — create a category
- PUT    /api/v1/categories/{id}  — update a category
- DELETE /api/v1/categories/{id}  — delete a category (SET NULL on todos)
"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Category
from schemas import CategoryCreate, CategoryResponse

router = APIRouter(prefix="/api/v1/categories", tags=["categories"])


@router.get("/", response_model=List[CategoryResponse])
def list_categories(db: Session = Depends(get_db)):
    """Return all categories."""
    return db.query(Category).all()


@router.get("/{category_id}", response_model=CategoryResponse)
def get_category(category_id: int, db: Session = Depends(get_db)):
    """Return a single category by ID, or 404 if not found."""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


@router.post("/", response_model=CategoryResponse, status_code=201)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db)):
    """Create a new category. Returns 409 if the name already exists."""
    existing = db.query(Category).filter(Category.name == payload.name).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Category '{payload.name}' already exists",
        )
    category = Category(name=payload.name)
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.put("/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: int,
    payload: CategoryCreate,
    db: Session = Depends(get_db),
):
    """Update a category name. Returns 404 if not found, 409 if name taken."""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    # Avoid duplicate names across categories
    existing = db.query(Category).filter(
        Category.name == payload.name,
        Category.id != category_id,
    ).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Category '{payload.name}' already exists",
        )

    category.name = payload.name
    db.commit()
    db.refresh(category)
    return category


@router.delete("/{category_id}", status_code=204)
def delete_category(category_id: int, db: Session = Depends(get_db)):
    """Delete a category and nullify its reference on associated todos."""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    # Manually nullify category_id on associated todos (SET NULL behaviour)
    for todo in category.todos:
        todo.category_id = None

    db.delete(category)
    db.commit()
    return None
