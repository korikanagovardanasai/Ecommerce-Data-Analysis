from pydantic import BaseModel
from typing import Optional, List

class ProductResponse(BaseModel):
    product_id: str
    product_category_name: Optional[str] = None
    product_name_length: Optional[int] = None
    product_description_length: Optional[int] = None
    product_photos_qty: Optional[int] = None
    product_weight_g: Optional[float] = None
    product_length_cm: Optional[float] = None
    product_height_cm: Optional[float] = None
    product_width_cm: Optional[float] = None
    class Config:
        from_attributes = True

class ProductListResponse(BaseModel):
    items: List[ProductResponse]
    total: int
    page: int
    page_size: int
    total_pages: int

class ProductPopularityResponse(BaseModel):
    product_id: str
    product_category_name: Optional[str] = None
    total_orders: Optional[int] = None
    total_quantity: Optional[int] = None
    total_revenue: Optional[float] = None
    average_price: Optional[float] = None
    average_review_score: Optional[float] = None
    popularity_rank: Optional[int] = None
    class Config:
        from_attributes = True

class ProductDetailResponse(BaseModel):
    product: ProductResponse
    popularity: Optional[ProductPopularityResponse] = None
    category_english: Optional[str] = None
