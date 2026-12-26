from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.dependencies import get_db
from app.repositories.customer_repository import CustomerRepository
from typing import List, Dict, Any


router = APIRouter()


def serialize_orm(obj):
    """Convert an ORM object to a dict using only mapped table columns."""
    if obj is None:
        return None
    if isinstance(obj, dict):
        return obj
    if isinstance(obj, list):
        return [serialize_orm(item) for item in obj]
    if hasattr(obj, '__table__'):
        return {col.name: getattr(obj, col.name) for col in obj.__table__.columns}
    return {
        k: v for k, v in vars(obj).items()
        if not k.startswith('_') and not callable(v)
    }


@router.get("/customers")
def get_customers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    state: str | None = None,
    db: Session = Depends(get_db)
):
    repo = CustomerRepository(db)
    items, total = repo.get_all(page=page, page_size=page_size, search=search, state=state)
    total_pages = (total + page_size - 1) // page_size if total > 0 else 1
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


@router.get("/customers/{customer_id}")
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    repo = CustomerRepository(db)
    customer = repo.get_by_id(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return serialize_orm(customer)


@router.get("/customers/{customer_id}/profile")
def get_customer_profile(customer_id: str, db: Session = Depends(get_db)):
    repo = CustomerRepository(db)
    customer = repo.get_by_id(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    features = repo.get_features(customer_id)
    segment = repo.get_segment(customer_id)
    prediction = repo.get_prediction(customer_id)
    orders = repo.get_orders(customer_id)
    category_preferences = repo.get_category_preferences(str(customer.customer_unique_id))

    return {
        "customer": serialize_orm(customer),
        "features": serialize_orm(features),
        "segment": serialize_orm(segment),
        "prediction": serialize_orm(prediction),
        "recent_orders": [serialize_orm(o) for o in orders[:5]],
        "category_preferences": category_preferences,
    }


@router.get("/customers/{customer_id}/rfm")
def get_customer_rfm(customer_id: str, db: Session = Depends(get_db)):
    repo = CustomerRepository(db)
    features = repo.get_features(customer_id)
    if not features:
        raise HTTPException(status_code=404, detail="Customer features not found")
    return serialize_orm(features)


@router.get("/customers/{customer_id}/segment")
def get_customer_segment(customer_id: str, db: Session = Depends(get_db)):
    repo = CustomerRepository(db)
    segment = repo.get_segment(customer_id)
    if not segment:
        raise HTTPException(status_code=404, detail="Customer segment not found")
    return serialize_orm(segment)


@router.get("/customers/{customer_id}/prediction")
def get_customer_prediction(customer_id: str, db: Session = Depends(get_db)):
    repo = CustomerRepository(db)
    prediction = repo.get_prediction(customer_id)
    if not prediction:
        raise HTTPException(status_code=404, detail="Customer prediction not found")
    return serialize_orm(prediction)


@router.get("/customers/{customer_id}/recommendations")
def get_customer_recommendations(
    customer_id: str,
    top_n: int = Query(5, ge=1, le=50),
    db: Session = Depends(get_db)
):
    repo = CustomerRepository(db)
    recs = repo.get_recommendations_enriched(customer_id, top_n)
    return {"items": recs}
