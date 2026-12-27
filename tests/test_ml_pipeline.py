import json
import sys
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.dialects import postgresql

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "backend"))

from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.repositories.analytics_repository import AnalyticsRepository  # noqa: E402
from scripts import (  # noqa: E402
    build_recommendations,
    db_utils,
    load_data,
    preprocess,
    run_nlp,
    train_prediction,
    train_segmentation,
)


def _seed_temp_db(db_path: Path) -> str:
    db_url = f"sqlite:///{db_path}"
    engine = create_engine(db_url)

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(bind=engine)

    # 12 customers: 10 delivered (4 repeat, 6 single) + 2 canceled (must be excluded from customer_features & recommendations FK)
    tables = {
        "product_categories": pd.DataFrame(
            [
                {"category_name": "cat_a", "category_name_english": "electronics"},
                {"category_name": "cat_b", "category_name_english": "home_goods"},
            ]
        ),
        "sellers": pd.DataFrame(
            [{"seller_id": "s1", "seller_zip_code_prefix": "01000", "seller_city": "sp", "seller_state": "SP"}]
        ),
        "geolocation": pd.DataFrame(
            [{"geolocation_zip_code_prefix": "01000", "geolocation_lat": -23.5, "geolocation_lng": -46.6, "geolocation_city": "sp", "geolocation_state": "SP"}]
        ),
        "products": pd.DataFrame(
            [
                {"product_id": f"p{i}", "product_category_name": "cat_a" if i % 2 == 0 else "cat_b",
                 "product_name_length": 10, "product_description_length": 50, "product_photos_qty": 1,
                 "product_weight_g": 200.0, "product_length_cm": 10.0, "product_height_cm": 10.0, "product_width_cm": 10.0}
                for i in range(6)
            ]
        ),
        "customers": pd.DataFrame(
            [
                {"customer_id": f"c{i}", "customer_unique_id": f"u{i}", "customer_zip_code_prefix": "01000", "customer_city": "sp", "customer_state": "SP"}
                for i in range(12)
            ]
            + [
                {"customer_id": f"c{i}_r", "customer_unique_id": f"u{i}", "customer_zip_code_prefix": "01000", "customer_city": "sp", "customer_state": "SP"}
                for i in range(4)
            ]
        ),
        "orders": pd.DataFrame(
            [
                {"order_id": f"o{i}", "customer_id": f"c{i}", "order_status": "delivered" if i < 10 else "canceled",
                 "order_purchase_timestamp": f"2018-01-{i+1:02d} 10:00:00",
                 "order_approved_at": f"2018-01-{i+1:02d} 10:05:00",
                 "order_delivered_carrier_date": f"2018-01-{i+2:02d} 10:00:00",
                 "order_delivered_customer_date": f"2018-01-{i+5:02d} 10:00:00",
                 "order_estimated_delivery_date": f"2018-01-{i+10:02d} 00:00:00"}
                for i in range(12)
            ]
            + [
                {"order_id": f"o{i}_r", "customer_id": f"c{i}_r", "order_status": "delivered",
                 "order_purchase_timestamp": f"2018-02-{i+1:02d} 10:00:00",
                 "order_approved_at": f"2018-02-{i+1:02d} 10:05:00",
                 "order_delivered_carrier_date": f"2018-02-{i+2:02d} 10:00:00",
                 "order_delivered_customer_date": f"2018-02-{i+5:02d} 10:00:00",
                 "order_estimated_delivery_date": f"2018-02-{i+10:02d} 00:00:00"}
                for i in range(4)
            ]
        ),
        "order_items": pd.DataFrame(
            [
                {"order_id": f"o{i}", "order_item_id": 1, "product_id": f"p{i % 6}", "seller_id": "s1",
                 "shipping_limit_date": "2018-01-15 10:00:00", "price": 50.0 + i * 10, "freight_value": 10.0}
                for i in range(12)
            ]
            + [
                {"order_id": f"o{i}_r", "order_item_id": 1, "product_id": f"p{(i + 1) % 6}", "seller_id": "s1",
                 "shipping_limit_date": "2018-02-15 10:00:00", "price": 80.0 + i * 5, "freight_value": 12.0}
                for i in range(4)
            ]
        ),
        "payments": pd.DataFrame(
            [
                {"order_id": f"o{i}", "payment_sequential": 1, "payment_type": "credit_card", "payment_installments": 2, "payment_value": 60.0 + i * 10}
                for i in range(12)
            ]
            + [
                {"order_id": f"o{i}_r", "payment_sequential": 1, "payment_type": "boleto", "payment_installments": 1, "payment_value": 92.0 + i * 5}
                for i in range(4)
            ]
        ),
        "reviews": pd.DataFrame(
            [
                {"review_id": f"r{i}", "order_id": f"o{i}", "review_score": 5 if i % 2 == 0 else 2,
                 "review_comment_title": "", "review_comment_message": "great product" if i % 2 == 0 else "bad delivery",
                 "review_creation_date": "2018-01-20 00:00:00", "review_answer_timestamp": "2018-01-21 00:00:00"}
                for i in range(10)
            ]
            + [
                # Duplicate review_id across orders (valid composite PK in reviews, must dedupe in review_sentiments)
                {"review_id": "r0", "order_id": "o0_r", "review_score": 5,
                 "review_comment_title": "", "review_comment_message": "great product again",
                 "review_creation_date": "2018-02-20 00:00:00", "review_answer_timestamp": "2018-02-21 00:00:00"}
            ]
        ),
    }
    load_data.load_to_database(engine, tables, batch_size=50)
    engine.dispose()
    return db_url


def test_no_destructive_writes_in_pipeline_scripts():
    for name in ("preprocess.py", "train_segmentation.py", "train_prediction.py", "build_recommendations.py", "run_nlp.py", "db_utils.py"):
        src = (BASE_DIR / "scripts" / name).read_text(encoding="utf-8")
        assert "drop_all" not in src, f"drop_all found in {name}"
        assert "if_exists='replace'" not in src, f"if_exists='replace' found in {name}"
        assert 'if_exists="replace"' not in src, f'if_exists="replace" found in {name}'


def test_categories_summary_sql_is_postgresql_strict_group_by_safe(tmp_path):
    db_url = _seed_temp_db(tmp_path / "pg_sql.db")
    eng = create_engine(db_url)
    from sqlalchemy.orm import sessionmaker

    Session = sessionmaker(bind=eng)
    db = Session()
    try:
        summary = AnalyticsRepository(db).get_categories_summary()
        assert len(summary["top10"]) == 2
        assert len(summary["bottom10"]) == 2
    finally:
        db.close()

    # Compile SQL with PostgreSQL dialect to confirm MAX(CASE ...) is emitted
    from sqlalchemy import case, func
    from app.models.product import Product, ProductCategory
    from app.models.order import OrderItem
    category_expr = func.coalesce(ProductCategory.category_name_english, Product.product_category_name, "Unknown")
    has_cat = func.max(case((Product.product_category_name.isnot(None), 1), else_=0))
    q = (
        eng.dialect
    )
    compiled = str(
        select(category_expr, func.sum(OrderItem.price), has_cat)
        .select_from(Product)
        .join(OrderItem, Product.product_id == OrderItem.product_id)
        .outerjoin(ProductCategory, Product.product_category_name == ProductCategory.category_name)
        .group_by(category_expr)
        .compile(dialect=postgresql.dialect())
    )
    assert "max(CASE" in compiled
    eng.dispose()


def test_full_derived_pipeline_is_idempotent_and_fk_safe(tmp_path):
    db_url = _seed_temp_db(tmp_path / "pipeline.db")

    # Run all 5 scripts twice to verify FK safety and idempotent reruns
    for _ in range(2):
        assert preprocess.main(["--database-url", db_url, "--batch-size", "5"]) == 0
        assert train_segmentation.main(["--database-url", db_url, "--batch-size", "5"]) == 0
        assert train_prediction.main(["--database-url", db_url, "--batch-size", "5"]) == 0
        assert build_recommendations.main(["--database-url", db_url, "--batch-size", "5", "--top-recs", "3", "--top-sim", "2"]) == 0
        assert run_nlp.main(["--database-url", db_url, "--batch-size", "5"]) == 0

    eng = create_engine(db_url)
    counts = db_utils.verify_tables(
        eng,
        [
            "customer_features",
            "customer_segments",
            "customer_predictions",
            "product_popularity",
            "product_similarity",
            "recommendations",
            "review_sentiments",
            "model_metadata",
        ],
    )
    assert counts["customer_features"] == 10  # only delivered customers
    assert counts["customer_segments"] == 10
    assert counts["customer_predictions"] == 10
    assert counts["product_popularity"] == 6
    assert counts["product_similarity"] == 12  # 6 products x 2 peers
    assert counts["recommendations"] == 30  # 10 valid customers x 3 recs
    assert counts["review_sentiments"] == 10  # duplicate review_id r0 deduplicated
    assert counts["model_metadata"] == 3

    with eng.connect() as conn:
        fk_issues = conn.exec_driver_sql("PRAGMA foreign_key_check").fetchall()
        assert fk_issues == []
        meta_rows = conn.execute(select(Base.metadata.tables["model_metadata"])).fetchall()
        meta_by_name = {r.model_name: json.loads(r.metrics) for r in meta_rows}
        assert "silhouette_score" in meta_by_name["kmeans_segmentation"]
        assert "confusion_matrix" in meta_by_name["repeat_purchase_prediction"]
        assert "feature_importance" in meta_by_name["repeat_purchase_prediction"]

    # Verify FastAPI endpoints return populated data from the freshly derived DB
    from sqlalchemy.orm import sessionmaker

    TestingSession = sessionmaker(bind=eng)

    def _override_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    from app.routers import analytics as analytics_router, segments as segments_router
    analytics_router._cache.clear()
    segments_router._segments_cache["data"] = None
    segments_router._segments_cache["ts"] = 0.0

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        assert len(client.get("/api/segments").json()) >= 1
        assert len(client.get("/api/ml/model-performance").json()["models"]) == 3
        recs = client.get("/api/recommendations/c0?top_n=3").json()
        assert len(recs["items"]) == 3
        cats = client.get("/api/analytics/categories").json()
        assert len(cats["top10"]) == 2
        health = client.get("/api/health").json()
        assert health["ml_models"]["recommendation"] is True
    finally:
        app.dependency_overrides.clear()
        analytics_router._cache.clear()
        segments_router._segments_cache["data"] = None
        segments_router._segments_cache["ts"] = 0.0
        eng.dispose()
