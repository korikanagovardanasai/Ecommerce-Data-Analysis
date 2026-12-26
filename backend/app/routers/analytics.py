import logging
import time
from threading import Lock
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.dependencies import get_db
from app.repositories.analytics_repository import AnalyticsRepository

logger = logging.getLogger(__name__)
router = APIRouter()

_cache: dict[str, tuple[float, object]] = {}
_cache_lock = Lock()
_key_locks: dict[str, Lock] = {}
CACHE_TTL = 300.0  # 5 minutes

def _get_key_lock(key: str) -> Lock:
    with _cache_lock:
        lock = _key_locks.get(key)
        if lock is None:
            lock = Lock()
            _key_locks[key] = lock
        return lock

def _cached(key: str, fn):
    now = time.monotonic()
    with _cache_lock:
        entry = _cache.get(key)
        if entry is not None and (now - entry[0]) < CACHE_TTL:
            return entry[1]
    key_lock = _get_key_lock(key)
    with key_lock:
        now = time.monotonic()
        with _cache_lock:
            entry = _cache.get(key)
            if entry is not None and (now - entry[0]) < CACHE_TTL:
                return entry[1]
        value = fn()
        with _cache_lock:
            _cache[key] = (time.monotonic(), value)
        return value

@router.get("/analytics/overview")
def get_overview(db: Session = Depends(get_db)):
    try:
        return _cached("overview", lambda: AnalyticsRepository(db).get_overview())
    except Exception as e:
        logger.exception("Error in /analytics/overview")
        raise HTTPException(status_code=500, detail=f"Failed to load overview: {str(e)}")

@router.get("/analytics/revenue")
def get_revenue(db: Session = Depends(get_db)):
    try:
        return _cached("revenue", lambda: AnalyticsRepository(db).get_monthly_revenue())
    except Exception as e:
        logger.exception("Error in /analytics/revenue")
        raise HTTPException(status_code=500, detail=f"Failed to load revenue: {str(e)}")

@router.get("/analytics/orders")
def get_orders(db: Session = Depends(get_db)):
    try:
        def _load():
            repo = AnalyticsRepository(db)
            monthly = repo.get_monthly_orders()
            distribution = repo.get_order_status_distribution()

            total_orders = sum(item["value"] for item in monthly)
            delivered_orders = next((item["count"] for item in distribution if item["status"] == "delivered"), 0)
            canceled_orders = next((item["count"] for item in distribution if item["status"] == "canceled"), 0)

            timeline = [{"date": item["period"], "count": item["value"]} for item in monthly]

            return {
                "stats": {
                    "total_orders": total_orders,
                    "delivered_orders": delivered_orders,
                    "canceled_orders": canceled_orders
                },
                "timeline": timeline,
                "status_distribution": distribution
            }
        return _cached("orders", _load)
    except Exception as e:
        logger.exception("Error in /analytics/orders")
        raise HTTPException(status_code=500, detail=f"Failed to load orders: {str(e)}")

@router.get("/analytics/customers")
def get_customers(db: Session = Depends(get_db)):
    try:
        return _cached("customers_by_state", lambda: AnalyticsRepository(db).get_customers_by_state())
    except Exception as e:
        logger.exception("Error in /analytics/customers")
        raise HTTPException(status_code=500, detail=f"Failed to load customer analytics: {str(e)}")

@router.get("/analytics/products")
def get_products(db: Session = Depends(get_db)):
    try:
        return _cached("top_products", lambda: {"top10": AnalyticsRepository(db).get_top_products()})
    except Exception as e:
        logger.exception("Error in /analytics/products")
        raise HTTPException(status_code=500, detail=f"Failed to load product analytics: {str(e)}")

@router.get("/analytics/categories")
def get_categories(db: Session = Depends(get_db)):
    try:
        return _cached("categories", lambda: AnalyticsRepository(db).get_categories_summary())
    except Exception as e:
        logger.exception("Error in /analytics/categories")
        raise HTTPException(status_code=500, detail=f"Failed to load categories: {str(e)}")

@router.get("/analytics/payments")
def get_payments(db: Session = Depends(get_db)):
    try:
        def _load():
            repo = AnalyticsRepository(db)
            return {
                "methods": repo.get_payment_methods(),
                "avg_installments": repo.get_avg_installments()
            }
        return _cached("payments", _load)
    except Exception as e:
        logger.exception("Error in /analytics/payments")
        raise HTTPException(status_code=500, detail=f"Failed to load payments: {str(e)}")

@router.get("/analytics/delivery")
def get_delivery(db: Session = Depends(get_db)):
    try:
        return _cached("delivery", lambda: AnalyticsRepository(db).get_delivery_by_state())
    except Exception as e:
        logger.exception("Error in /analytics/delivery")
        raise HTTPException(status_code=500, detail=f"Failed to load delivery analytics: {str(e)}")

@router.get("/analytics/reviews")
def get_reviews(db: Session = Depends(get_db)):
    try:
        return _cached("reviews", lambda: AnalyticsRepository(db).get_review_distribution())
    except Exception as e:
        logger.exception("Error in /analytics/reviews")
        raise HTTPException(status_code=500, detail=f"Failed to load reviews: {str(e)}")
