from pydantic import BaseModel
from typing import Optional, List

class RecommendationItem(BaseModel):
    product_id: str
    category: Optional[str] = None
    score: Optional[float] = None
    reason: Optional[str] = None
    rank: Optional[int] = None
    strategy: Optional[str] = None
    class Config:
        from_attributes = True

class RecommendationResponse(BaseModel):
    customer_unique_id: str
    recommendations: List[RecommendationItem]
    strategy_used: str
