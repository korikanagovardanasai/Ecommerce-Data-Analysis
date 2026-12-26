from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.customer import CustomerSegment, CustomerFeature
from typing import List, Dict, Any, Optional

class SegmentRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all_segments(self) -> List[Dict[str, Any]]:
        results = self.db.query(
            CustomerSegment.segment_id,
            CustomerSegment.segment_label,
            func.count(CustomerSegment.customer_unique_id).label('customer_count'),
            func.avg(CustomerFeature.recency).label('avg_recency'),
            func.avg(CustomerFeature.frequency).label('avg_frequency'),
            func.avg(CustomerFeature.monetary).label('avg_monetary'),
            func.avg(CustomerFeature.average_order_value).label('avg_order_value'),
            func.sum(CustomerFeature.monetary).label('total_revenue'),
        ).join(
            CustomerFeature,
            CustomerSegment.customer_unique_id == CustomerFeature.customer_unique_id
        ).group_by(
            CustomerSegment.segment_id, CustomerSegment.segment_label
        ).order_by(CustomerSegment.segment_id).all()
        
        return [{
            "segment_id": r.segment_id,
            "label": r.segment_label or f"Segment {r.segment_id}",
            "customer_count": r.customer_count,
            "avg_recency": round(float(r.avg_recency or 0), 1),
            "avg_frequency": round(float(r.avg_frequency or 0), 2),
            "avg_monetary": round(float(r.avg_monetary or 0), 2),
            "avg_order_value": round(float(r.avg_order_value or 0), 2),
            "total_revenue": round(float(r.total_revenue or 0), 2),
        } for r in results]

    def get_segment_customers(self, segment_id: int, page: int = 1, page_size: int = 20):
        query = self.db.query(CustomerSegment).filter(CustomerSegment.segment_id == segment_id)
        total = query.count()
        items = query.offset((page - 1) * page_size).limit(page_size).all()
        return items, total
