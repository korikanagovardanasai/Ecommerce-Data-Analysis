from pydantic import BaseModel
from typing import Optional, List, Dict, Any

class ModelPerformanceResponse(BaseModel):
    segmentation: Optional[Dict[str, Any]] = None
    prediction: Optional[Dict[str, Any]] = None
    recommendation: Optional[Dict[str, Any]] = None

class SegmentSummary(BaseModel):
    segment_id: int
    segment_label: str
    customer_count: int
    avg_recency: Optional[float] = None
    avg_frequency: Optional[float] = None
    avg_monetary: Optional[float] = None
    avg_order_value: Optional[float] = None
    total_revenue: Optional[float] = None

class SegmentListResponse(BaseModel):
    segments: List[SegmentSummary]
    total_segments: int
    total_customers: int
