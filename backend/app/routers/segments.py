import logging
import time
from threading import Lock
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from app.dependencies import get_db
from app.repositories.segment_repository import SegmentRepository
from app.routers.customers import serialize_orm

logger = logging.getLogger(__name__)
router = APIRouter()

_segments_cache = {"data": None, "ts": 0.0}
_segments_lock = Lock()
CACHE_TTL = 300.0

@router.get("/segments")
def get_segments(db: Session = Depends(get_db)):
    try:
        now = time.monotonic()
        with _segments_lock:
            if _segments_cache["data"] is not None and (now - _segments_cache["ts"]) < CACHE_TTL:
                return _segments_cache["data"]
        repo = SegmentRepository(db)
        data = repo.get_all_segments()
        with _segments_lock:
            _segments_cache["data"] = data
            _segments_cache["ts"] = now
        return data
    except Exception as e:
        logger.exception("Failed to load segments")
        raise HTTPException(status_code=500, detail=f"Failed to load segments: {str(e)}")

@router.get("/segments/{segment_id}")
def get_segment_detail(segment_id: int, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    repo = SegmentRepository(db)
    items, total = repo.get_segment_customers(segment_id, page=page, page_size=page_size)
    return {
        "segment_id": segment_id,
        "items": [serialize_orm(item) for item in items],
        "total": total,
        "page": page,
        "page_size": page_size
    }

