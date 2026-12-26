from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from app.dependencies import get_db
from app.repositories.customer_repository import CustomerRepository

router = APIRouter()


@router.get("/recommendations/{customer_id}")
def get_recommendations(
    customer_id: str,
    top_n: int = Query(5, ge=1, le=50),
    db: Session = Depends(get_db)
):
    customer_repo = CustomerRepository(db)

    customer = customer_repo.get_by_id(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    enriched = customer_repo.get_recommendations_enriched(customer_id, top_n)
    if not enriched:
        return {
            "customer_id": customer_id,
            "message": "No specific recommendations found. Try running the recommendation pipeline.",
            "items": []
        }

    return {"customer_id": customer_id, "items": enriched}
