import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import inspect, text
from app.dependencies import get_db

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/ml/model-performance")
def get_model_performance(db: Session = Depends(get_db)):
    try:
        has_table = inspect(db.get_bind()).has_table("model_metadata")

        metadata = []
        if has_table:
            rows = db.execute(
                text("SELECT * FROM model_metadata ORDER BY trained_at DESC")
            ).fetchall()
            # Deduplicate keeping the latest entry per model_name
            seen = set()
            for row in rows:
                item = dict(row._mapping)
                name = item.get("model_name")
                if name not in seen:
                    seen.add(name)
                    metadata.append(item)

        return {
            "status": "success",
            "models": metadata
        }
    except Exception as e:
        logger.exception("Failed to load ML model metadata")
        raise HTTPException(status_code=500, detail=f"Failed to load model performance: {str(e)}")
