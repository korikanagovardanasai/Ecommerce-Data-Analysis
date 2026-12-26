from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from app.models.product import Product, ProductCategory, ProductPopularity
from app.models.order import OrderItem
from app.models.review import Review
from typing import Optional, List, Tuple

class ProductRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all(self, page: int = 1, page_size: int = 20, search: str | None = None, category: str | None = None) -> Tuple[List, int]:
        query = self.db.query(Product)
        if search:
            query = query.filter(
                or_(
                    Product.product_id.ilike(f"%{search}%"),
                    Product.product_category_name.ilike(f"%{search}%")
                )
            )
        if category:
            query = query.filter(Product.product_category_name == category)
        total = query.count()
        items = query.offset((page - 1) * page_size).limit(page_size).all()
        return items, total

    def get_by_id(self, product_id: str) -> Optional[Product]:
        return self.db.query(Product).filter(Product.product_id == product_id).first()

    def get_popularity(self, product_id: str) -> Optional[ProductPopularity]:
        return self.db.query(ProductPopularity).filter(ProductPopularity.product_id == product_id).first()

    def get_category_english(self, category_name: str) -> Optional[str]:
        cat = self.db.query(ProductCategory).filter(ProductCategory.category_name == category_name).first()
        return cat.category_name_english if cat is not None else None # type: ignore

    def get_categories(self) -> List[ProductCategory]:
        return self.db.query(ProductCategory).all()
