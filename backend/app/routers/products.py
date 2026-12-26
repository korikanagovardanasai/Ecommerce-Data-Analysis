from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.dependencies import get_db
from app.repositories.product_repository import ProductRepository
from app.routers.customers import serialize_orm

router = APIRouter()


@router.get("/products")
def get_products(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    category: str | None = None,
    db: Session = Depends(get_db)
):
    repo = ProductRepository(db)
    items, total = repo.get_all(page=page, page_size=page_size, search=search, category=category)
    total_pages = (total + page_size - 1) // page_size if total > 0 else 1
    return {
        "items": [serialize_orm(item) for item in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


@router.get("/products/{product_id}")
def get_product(product_id: str, db: Session = Depends(get_db)):
    repo = ProductRepository(db)
    product = repo.get_by_id(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    popularity = repo.get_popularity(product_id)
    cat_english = None
    if product.product_category_name: # type: ignore
        cat_english = repo.get_category_english(str(product.product_category_name))
    return {
        "product": serialize_orm(product),
        "popularity": serialize_orm(popularity),
        "category_english": cat_english,
    }


@router.get("/categories")
def get_categories(db: Session = Depends(get_db)):
    repo = ProductRepository(db)
    categories = repo.get_categories()
    return [serialize_orm(c) for c in categories]
