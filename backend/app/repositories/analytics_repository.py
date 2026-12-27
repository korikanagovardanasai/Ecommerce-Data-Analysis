from sqlalchemy.orm import Session
from sqlalchemy import func, case, distinct, text
from app.models.customer import Customer, CustomerFeature
from app.models.order import Order, OrderItem
from app.models.product import Product, ProductCategory, ProductPopularity
from app.models.payment import Payment
from app.models.review import Review
from app.models.seller import Seller
from typing import List, Dict, Any

class AnalyticsRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_overview(self) -> Dict[str, Any]:
        # Total revenue from order_items
        total_revenue = self.db.query(func.sum(OrderItem.price + OrderItem.freight_value)).scalar() or 0
        total_orders = self.db.query(func.count(distinct(Order.order_id))).scalar() or 0
        total_customers = self.db.query(func.count(distinct(Customer.customer_unique_id))).scalar() or 0
        avg_order_value = total_revenue / total_orders if total_orders > 0 else 0
        
        # Repeat customer rate
        repeat_customers = self.db.query(Customer.customer_unique_id).join(
            Order, Customer.customer_id == Order.customer_id
        ).group_by(Customer.customer_unique_id).having(
            func.count(distinct(Order.order_id)) > 1
        ).count()
        repeat_rate = (repeat_customers / total_customers * 100) if total_customers > 0 else 0
        
        avg_review = self.db.query(func.avg(Review.review_score)).scalar() or 0
        total_products = self.db.query(func.count(Product.product_id)).scalar() or 0
        total_sellers = self.db.query(func.count(Seller.seller_id)).scalar() or 0
        
        return {
            "total_revenue": round(float(total_revenue), 2),
            "total_orders": total_orders,
            "total_customers": total_customers,
            "average_order_value": round(float(avg_order_value), 2),
            "repeat_customer_rate": round(float(repeat_rate), 2),
            "average_review_score": round(float(avg_review), 2),
            "total_products": total_products,
            "total_sellers": total_sellers
        }

    def get_monthly_revenue(self) -> List[Dict]:
        # Group by year-month from order_purchase_timestamp
        period_expr = func.substr(Order.order_purchase_timestamp, 1, 7)
        results = self.db.query(
            period_expr.label('period'),
            func.sum(OrderItem.price + OrderItem.freight_value).label('value')
        ).join(
            OrderItem, Order.order_id == OrderItem.order_id
        ).filter(
            Order.order_status == 'delivered',
            Order.order_purchase_timestamp.isnot(None),
        ).group_by(period_expr).order_by(period_expr).all()

        return [{"period": r.period, "value": round(float(r.value or 0), 2)} for r in results]

    def get_monthly_orders(self) -> List[Dict]:
        period_expr = func.substr(Order.order_purchase_timestamp, 1, 7)
        results = self.db.query(
            period_expr.label('period'),
            func.count(distinct(Order.order_id)).label('value')
        ).filter(
            Order.order_purchase_timestamp.isnot(None),
        ).group_by(period_expr).order_by(period_expr).all()

        return [{"period": r.period, "value": r.value} for r in results]

    def get_order_status_distribution(self) -> List[Dict]:
        results = self.db.query(
            Order.order_status,
            func.count(Order.order_id).label('count')
        ).group_by(Order.order_status).all()
        
        return [{"status": r.order_status, "count": r.count} for r in results]

    def get_categories_summary(self, limit: int = 10) -> Dict[str, List[Dict]]:
        """Fetch top and bottom categories in a single PostgreSQL- and SQLite-compatible query."""
        category_expr = func.coalesce(
            ProductCategory.category_name_english,
            Product.product_category_name,
            'Unknown',
        )
        # Aggregate has_category so PostgreSQL strict GROUP BY is satisfied identically to SQLite
        has_category_expr = func.max(
            case((Product.product_category_name.isnot(None), 1), else_=0)
        )
        rows = self.db.query(
            category_expr.label('category'),
            func.sum(OrderItem.price).label('revenue'),
            func.count(OrderItem.order_item_id).label('quantity'),
            has_category_expr.label('has_category'),
        ).select_from(Product).join(
            OrderItem, Product.product_id == OrderItem.product_id
        ).outerjoin(
            ProductCategory, Product.product_category_name == ProductCategory.category_name
        ).group_by(category_expr).all()

        top_sorted = sorted(rows, key=lambda r: float(r.revenue or 0), reverse=True)[:limit]
        bottom_sorted = sorted(
            (r for r in rows if r.has_category),
            key=lambda r: float(r.revenue or 0),
        )[:limit]

        return {
            "top10": [
                {"category": r.category, "revenue": round(float(r.revenue or 0), 2), "quantity": r.quantity}
                for r in top_sorted
            ],
            "bottom10": [
                {"category": r.category, "revenue": round(float(r.revenue or 0), 2), "quantity": r.quantity}
                for r in bottom_sorted
            ],
        }

    def get_top_categories(self, limit: int = 10) -> List[Dict]:
        return self.get_categories_summary(limit=limit)["top10"]

    def get_bottom_categories(self, limit: int = 10) -> List[Dict]:
        return self.get_categories_summary(limit=limit)["bottom10"]

    def get_payment_methods(self) -> List[Dict]:
        results = self.db.query(
            Payment.payment_type,
            func.count(Payment.payment_sequential).label('count'),
            func.sum(Payment.payment_value).label('total_value')
        ).group_by(Payment.payment_type).all()
        
        return [{"method": r.payment_type, "count": r.count, "total_value": round(float(r.total_value or 0), 2)} for r in results]

    def get_avg_installments(self) -> float:
        result = self.db.query(func.avg(Payment.payment_installments)).scalar()
        return round(float(result or 0), 2)

    def get_review_distribution(self) -> List[Dict]:
        results = self.db.query(
            Review.review_score,
            func.count(Review.review_id).label('count')
        ).group_by(Review.review_score).order_by(Review.review_score).all()
        
        return [{"score": r.review_score, "count": r.count} for r in results]

    def get_customers_by_state(self) -> List[Dict]:
        results = self.db.query(
            Customer.customer_state,
            func.count(distinct(Customer.customer_unique_id)).label('count')
        ).group_by(Customer.customer_state).order_by(
            func.count(distinct(Customer.customer_unique_id)).desc()
        ).all()
        
        return [{"state": r.customer_state, "count": r.count} for r in results]

    def get_delivery_by_state(self) -> List[Dict]:
        # Calculate average delivery time by state
        # This is a simplified version using julianday for SQLite
        results = self.db.query(
            Customer.customer_state,
            func.count(Order.order_id).label('order_count'),
        ).join(
            Order, Customer.customer_id == Order.customer_id
        ).filter(
            Order.order_status == 'delivered',
            Order.order_delivered_customer_date.isnot(None)
        ).group_by(Customer.customer_state).order_by(
            func.count(Order.order_id).desc()
        ).limit(15).all()
        
        return [{"state": r.customer_state, "order_count": r.order_count} for r in results]

    def get_top_products(self, limit: int = 10) -> List[Dict]:
        results = self.db.query(
            Product.product_id,
            Product.product_category_name,
            func.sum(OrderItem.price).label('revenue'),
            func.count(OrderItem.order_item_id).label('quantity'),
            func.avg(OrderItem.price).label('avg_price')
        ).join(
            OrderItem, Product.product_id == OrderItem.product_id
        ).group_by(Product.product_id, Product.product_category_name).order_by(
            func.sum(OrderItem.price).desc()
        ).limit(limit).all()
        
        return [{"product_id": r.product_id, "category": r.product_category_name or 'Unknown', "revenue": round(float(r.revenue), 2), "quantity": r.quantity, "avg_price": round(float(r.avg_price), 2)} for r in results]

    def get_product_analytics(self) -> Dict:
        total = self.db.query(func.count(Product.product_id)).scalar() or 0
        return {"total_products": total}
