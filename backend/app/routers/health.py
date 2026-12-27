from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import inspect, text
from app.dependencies import get_db, get_settings

router = APIRouter()

@router.get("/health", response_model=dict)
def health_check(db: Session = Depends(get_db)):
    # Check database
    db_status = "connected"
    recommendation_ready = False
    try:
        db.execute(text("SELECT 1"))
        if inspect(db.get_bind()).has_table("recommendations"):
            recommendation_ready = bool(
                db.execute(text("SELECT 1 FROM recommendations LIMIT 1")).fetchone()
            )
    except Exception:
        db_status = "disconnected"

    # Check ML models
    settings = get_settings()
    models_path = settings.resolved_models_path
    ml_models = {
        "segmentation": (models_path / "segmentation" / "kmeans_model.pkl").exists(),
        "prediction": (models_path / "prediction" / "prediction_model.pkl").exists(),
        "recommendation": recommendation_ready,
    }
    
    return {
        "status": "healthy" if db_status == "connected" else "degraded",
        "database": db_status,
        "ml_models": ml_models,
        "version": "1.0.0"
    }
