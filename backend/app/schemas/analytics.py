from pydantic import BaseModel
from typing import Optional, List, Dict, Any

class OverviewResponse(BaseModel):
    total_revenue: float
    total_orders: int
    total_customers: int
    average_order_value: float
    repeat_customer_rate: float
    average_review_score: float
    total_products: int
    total_sellers: int

class TimeSeriesPoint(BaseModel):
    period: str
    value: float

class RevenueResponse(BaseModel):
    monthly_revenue: List[TimeSeriesPoint]
    total_revenue: float

class OrdersAnalyticsResponse(BaseModel):
    monthly_orders: List[TimeSeriesPoint]
    order_status_distribution: List[Dict[str, Any]]
    total_orders: int

class CategoryAnalyticsResponse(BaseModel):
    top_categories: List[Dict[str, Any]]
    bottom_categories: List[Dict[str, Any]]

class PaymentAnalyticsResponse(BaseModel):
    payment_methods: List[Dict[str, Any]]
    average_installments: float

class DeliveryAnalyticsResponse(BaseModel):
    average_delivery_time: float
    on_time_rate: float
    delivery_by_state: List[Dict[str, Any]]
    delivery_time_distribution: List[Dict[str, Any]]

class ReviewAnalyticsResponse(BaseModel):
    average_score: float
    score_distribution: List[Dict[str, Any]]
    total_reviews: int

class CustomerAnalyticsResponse(BaseModel):
    customers_by_state: List[Dict[str, Any]]
    total_customers: int
    repeat_customers: int
    repeat_rate: float

class ProductAnalyticsResponse(BaseModel):
    top_products: List[Dict[str, Any]]
    bottom_products: List[Dict[str, Any]]
    total_products: int
