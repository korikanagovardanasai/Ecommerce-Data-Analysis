from pydantic import BaseModel
from typing import Optional, List

class CustomerBase(BaseModel):
    customer_id: str
    customer_unique_id: str
    customer_zip_code_prefix: Optional[str] = None
    customer_city: Optional[str] = None
    customer_state: Optional[str] = None

class CustomerResponse(CustomerBase):
    class Config:
        from_attributes = True

class CustomerListResponse(BaseModel):
    items: List[CustomerResponse]
    total: int
    page: int
    page_size: int
    total_pages: int

class CustomerFeatureResponse(BaseModel):
    customer_unique_id: str
    recency: Optional[int] = None
    frequency: Optional[int] = None
    monetary: Optional[float] = None
    average_order_value: Optional[float] = None
    average_items_per_order: Optional[float] = None
    average_freight_cost: Optional[float] = None
    average_review_score: Optional[float] = None
    preferred_product_category: Optional[str] = None
    preferred_payment_method: Optional[str] = None
    customer_state: Optional[str] = None
    customer_city: Optional[str] = None
    average_delivery_time: Optional[float] = None
    cancelled_order_count: Optional[int] = 0
    total_items: Optional[int] = None
    total_orders: Optional[int] = None
    total_spending: Optional[float] = None
    first_purchase_date: Optional[str] = None
    last_purchase_date: Optional[str] = None
    rfm_r_score: Optional[int] = None
    rfm_f_score: Optional[int] = None
    rfm_m_score: Optional[int] = None
    rfm_score: Optional[int] = None
    rfm_segment: Optional[str] = None
    class Config:
        from_attributes = True

class CustomerProfileResponse(BaseModel):
    customer: CustomerResponse
    features: Optional[CustomerFeatureResponse] = None
    segment: Optional[dict] = None
    prediction: Optional[dict] = None
    recent_orders: Optional[List[dict]] = None

class RFMResponse(BaseModel):
    customer_unique_id: str
    recency: int
    frequency: int
    monetary: float
    rfm_r_score: int
    rfm_f_score: int
    rfm_m_score: int
    rfm_score: int
    rfm_segment: str

class SegmentResponse(BaseModel):
    customer_unique_id: str
    segment_id: int
    segment_label: Optional[str] = None
    confidence: Optional[float] = None
    class Config:
        from_attributes = True

class PredictionResponse(BaseModel):
    customer_unique_id: str
    will_return_probability: Optional[float] = None
    will_return_prediction: Optional[int] = None
    model_name: Optional[str] = None
    model_version: Optional[str] = None
    predicted_at: Optional[str] = None
    class Config:
        from_attributes = True
