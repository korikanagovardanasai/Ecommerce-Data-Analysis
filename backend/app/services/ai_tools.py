import time
from threading import Lock
from sqlalchemy import text
from app.database import SessionLocal
from typing import Optional
from app.models.product import Product, ProductPopularity

_TOOL_CACHE_TTL = 60.0
_tool_cache: dict[str, tuple[float, str]] = {}
_tool_cache_lock = Lock()


def _cached_tool_result(key: str, fn) -> str:
    now = time.monotonic()
    with _tool_cache_lock:
        entry = _tool_cache.get(key)
        if entry is not None and (now - entry[0]) < _TOOL_CACHE_TTL:
            return entry[1]
    result = fn()
    if not result.startswith("Error "):
        with _tool_cache_lock:
            _tool_cache[key] = (time.monotonic(), result)
    return result


def _get_store_metrics() -> str:
    """Returns general metrics about the store like total customers, total orders, and total revenue."""
    def _query() -> str:
        db = SessionLocal()
        try:
            cust_count = db.execute(text("SELECT COUNT(*) FROM customers")).scalar() or 0
            order_count = db.execute(text("SELECT COUNT(*) FROM orders")).scalar() or 0
            rev = db.execute(text("SELECT SUM(payment_value) FROM payments")).scalar() or 0
            return f"Total Customers: {cust_count:,}, Total Orders: {order_count:,}, Total Revenue: R$ {rev:,.2f}"
        except Exception as e:
            return f"Error fetching metrics: {str(e)}"
        finally:
            db.close()

    return _cached_tool_result("store_metrics", _query)


def _search_categories() -> str:
    """Returns a list of all product categories available in the store."""
    def _query() -> str:
        db = SessionLocal()
        try:
            categories = db.query(Product.product_category_name).filter(Product.product_category_name.isnot(None)).distinct().limit(50).all()
            cat_list = [c[0] for c in categories]
            return "Available categories: " + ", ".join(cat_list)
        except Exception as e:
            return f"Error fetching categories: {str(e)}"
        finally:
            db.close()

    return _cached_tool_result("categories", _query)


def _get_popular_products(category: Optional[str] = None, limit: int = 5) -> str:
    """Returns the most popular products, optionally filtered by a specific category."""
    safe_limit = max(1, min(int(limit), 20))
    db = SessionLocal()
    try:
        query = db.query(Product, ProductPopularity).join(ProductPopularity, Product.product_id == ProductPopularity.product_id)
        if category:
            query = query.filter(Product.product_category_name.ilike(f"%{category}%"))
        results = query.order_by(ProductPopularity.total_purchases.desc()).limit(safe_limit).all()
        if not results:
            return f"No popular products found for category: {category}"
        res_strings = []
        for p, pop in results:
            avg_price = (pop.total_revenue / pop.total_purchases) if pop.total_purchases else 0
            res_strings.append(f"Product ID: {p.product_id}, Category: {p.product_category_name}, Avg Price: R$ {avg_price:.2f}, Orders: {pop.total_purchases}")
        return "Popular Products:\n" + "\n".join(res_strings)
    except Exception as e:
        return f"Error fetching popular products: {str(e)}"
    finally:
        db.close()


def _get_order_status(order_id: str) -> str:
    """Returns the status of a specific order by order_id."""
    db = SessionLocal()
    try:
        order = db.execute(
            text("SELECT order_status, order_purchase_timestamp, order_delivered_customer_date FROM orders WHERE order_id = :oid"),
            {"oid": order_id}
        ).fetchone()
        if not order:
            return "Order not found."
        status, purchase_date, delivered_date = order
        return f"Order {order_id} is currently '{status}'. Purchased on {purchase_date}. Delivered on {delivered_date if delivered_date else 'Not yet delivered'}."
    except Exception as e:
        return f"Error fetching order: {str(e)}"
    finally:
        db.close()


def build_agent_tools():
    from langchain_core.tools import tool

    @tool
    def get_store_metrics() -> str:
        """Returns general metrics about the store like total customers, total orders, and total revenue."""
        return _get_store_metrics()

    @tool
    def search_categories() -> str:
        """Returns a list of all product categories available in the store."""
        return _search_categories()

    @tool
    def get_popular_products(category: Optional[str] = None, limit: int = 5) -> str:
        """Returns the most popular products, optionally filtered by a specific category."""
        return _get_popular_products(category, limit)

    @tool
    def get_order_status(order_id: str) -> str:
        """Returns the status of a specific order by order_id. Use this when a user asks for information about a specific order."""
        return _get_order_status(order_id)

    return [get_store_metrics, search_categories, get_popular_products, get_order_status]
