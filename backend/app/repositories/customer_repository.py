from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from app.models.customer import Customer, CustomerFeature, CustomerSegment, CustomerPrediction
from app.models.order import Order, OrderItem
from app.models.product import Recommendation, Product, ProductCategory
from typing import Optional, List, Tuple, Dict, Any

class CustomerRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all(self, page: int = 1, page_size: int = 20, search: str | None = None, state: str | None = None) -> Tuple[List[Dict[str, Any]], int]:
        base_query = self.db.query(Customer)
        if search:
            base_query = base_query.filter(
                or_(
                    Customer.customer_id.ilike(f"%{search}%"),
                    Customer.customer_unique_id.ilike(f"%{search}%"),
                    Customer.customer_city.ilike(f"%{search}%")
                )
            )
        if state:
            base_query = base_query.filter(Customer.customer_state == state)
        total = base_query.count()

        rows = (
            base_query
            .outerjoin(CustomerFeature, Customer.customer_unique_id == CustomerFeature.customer_unique_id)
            .outerjoin(CustomerSegment, Customer.customer_unique_id == CustomerSegment.customer_unique_id)
            .add_columns(
                CustomerFeature.total_orders,
                CustomerFeature.total_spending,
                CustomerFeature.preferred_product_category,
                CustomerSegment.segment_label,
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        items = []
        for customer, total_orders, total_spending, preferred_category, segment_label in rows:
            items.append({
                "customer_id": customer.customer_id,
                "customer_unique_id": customer.customer_unique_id,
                "customer_zip_code_prefix": customer.customer_zip_code_prefix,
                "customer_city": customer.customer_city,
                "customer_state": customer.customer_state,
                "total_orders": total_orders,
                "total_spending": round(float(total_spending), 2) if total_spending is not None else None,
                "preferred_category": preferred_category,
                "segment": segment_label,
            })
        return items, total

    def get_by_id(self, customer_id: str) -> Optional[Customer]:
        return self.db.query(Customer).filter(Customer.customer_id == customer_id).first()

    def get_by_unique_id(self, unique_id: str) -> Optional[Customer]:
        return self.db.query(Customer).filter(Customer.customer_unique_id == unique_id).first()

    def get_features(self, customer_id: str) -> Optional[CustomerFeature]:
        customer = self.get_by_id(customer_id)
        if not customer:
            return None
        return self.db.query(CustomerFeature).filter(
            CustomerFeature.customer_unique_id == customer.customer_unique_id
        ).first()

    def get_features_by_unique_id(self, unique_id: str) -> Optional[CustomerFeature]:
        return self.db.query(CustomerFeature).filter(
            CustomerFeature.customer_unique_id == unique_id
        ).first()

    def get_segment(self, customer_id: str) -> Optional[CustomerSegment]:
        customer = self.get_by_id(customer_id)
        if not customer:
            return None
        return self.db.query(CustomerSegment).filter(
            CustomerSegment.customer_unique_id == customer.customer_unique_id
        ).first()

    def get_prediction(self, customer_id: str) -> Optional[CustomerPrediction]:
        customer = self.get_by_id(customer_id)
        if not customer:
            return None
        return self.db.query(CustomerPrediction).filter(
            CustomerPrediction.customer_unique_id == customer.customer_unique_id
        ).first()

    def get_orders(self, customer_id: str) -> List[Order]:
        return self.db.query(Order).filter(Order.customer_id == customer_id).order_by(Order.order_purchase_timestamp.desc()).all()

    def get_category_preferences(self, customer_unique_id: str) -> List[Dict[str, Any]]:
        name_expr = func.coalesce(ProductCategory.category_name_english, Product.product_category_name, 'Other')
        rows = (
            self.db.query(
                name_expr.label('name'),
                func.sum(OrderItem.price).label('value'),
            )
            .select_from(Customer)
            .join(Order, Customer.customer_id == Order.customer_id)
            .join(OrderItem, Order.order_id == OrderItem.order_id)
            .join(Product, OrderItem.product_id == Product.product_id)
            .outerjoin(ProductCategory, Product.product_category_name == ProductCategory.category_name)
            .filter(Customer.customer_unique_id == customer_unique_id)
            .group_by(name_expr)
            .order_by(func.sum(OrderItem.price).desc())
            .limit(8)
            .all()
        )
        return [{"name": r.name, "value": round(float(r.value or 0), 2)} for r in rows]

    def get_recommendations(self, customer_id: str, top_n: int = 5) -> List[Recommendation]:
        customer = self.get_by_id(customer_id)
        if not customer:
            return []
        return self.db.query(Recommendation).filter(
            Recommendation.customer_unique_id == customer.customer_unique_id
        ).order_by(Recommendation.rank).limit(top_n).all()

    def get_recommendations_enriched(self, customer_id: str, top_n: int = 5) -> List[Dict[str, Any]]:
        customer = self.get_by_id(customer_id)
        if not customer:
            return []
        rows = (
            self.db.query(
                Recommendation.product_id,
                Recommendation.rank,
                Recommendation.reason,
                Product.product_category_name,
                ProductCategory.category_name_english,
            )
            .outerjoin(Product, Recommendation.product_id == Product.product_id)
            .outerjoin(ProductCategory, Product.product_category_name == ProductCategory.category_name)
            .filter(Recommendation.customer_unique_id == customer.customer_unique_id)
            .order_by(Recommendation.rank)
            .limit(top_n)
            .all()
        )
        enriched = []
        for r in rows:
            # Derive normalized relevance score from rank (1 -> 0.98, descending smoothly)
            rank_val = int(r.rank) if r.rank is not None else 1
            score = round(max(0.50, 1.0 - (rank_val - 1) * 0.02), 2)
            enriched.append({
                "product_id": r.product_id,
                "category": r.category_name_english or r.product_category_name or "Uncategorized",
                "category_raw": r.product_category_name,
                "rank": rank_val,
                "score": score,
                "reason": r.reason or "Recommended product",
                "strategy": "hybrid" if r.reason and "Similar" in r.reason else "popularity",
            })
        return enriched

    def search_customers(self, query_str: str, limit: int = 20) -> List[Customer]:
        return self.db.query(Customer).filter(
            or_(
                Customer.customer_id.ilike(f"%{query_str}%"),
                Customer.customer_unique_id.ilike(f"%{query_str}%"),
                Customer.customer_city.ilike(f"%{query_str}%")
            )
        ).limit(limit).all()
