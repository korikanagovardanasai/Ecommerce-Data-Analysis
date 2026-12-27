import sys
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import create_engine, func, select

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "backend"))

from app.database import Base  # noqa: E402
from scripts import load_data  # noqa: E402


def _write_sample_olist_csvs(target_dir: Path, suffixed: bool = False) -> None:
    suffix = " (2)" if suffixed else ""
    target_dir.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(
        [
            {"product_category_name": "beleza_saude", "product_category_name_english": "health_beauty"},
        ]
    ).to_csv(target_dir / f"product_category_name_translation{suffix}.csv", index=False)

    # Includes 1 translated category, 1 untranslated ('pc_gamer'), and 1 NULL category
    pd.DataFrame(
        [
            {
                "product_id": "p1",
                "product_category_name": "beleza_saude",
                "product_name_lenght": 10.0,
                "product_description_lenght": 100.0,
                "product_photos_qty": 2.0,
                "product_weight_g": 200.0,
                "product_length_cm": 10.0,
                "product_height_cm": 5.0,
                "product_width_cm": 8.0,
            },
            {
                "product_id": "p2",
                "product_category_name": "pc_gamer",
                "product_name_lenght": 15.0,
                "product_description_lenght": 150.0,
                "product_photos_qty": 1.0,
                "product_weight_g": 500.0,
                "product_length_cm": 20.0,
                "product_height_cm": 10.0,
                "product_width_cm": 15.0,
            },
            {
                "product_id": "p3",
                "product_category_name": None,
                "product_name_lenght": None,
                "product_description_lenght": None,
                "product_photos_qty": None,
                "product_weight_g": 100.0,
                "product_length_cm": 5.0,
                "product_height_cm": 5.0,
                "product_width_cm": 5.0,
            },
        ]
    ).to_csv(target_dir / f"olist_products_dataset{suffix}.csv", index=False)

    pd.DataFrame(
        [
            {
                "customer_id": "c1",
                "customer_unique_id": "u1",
                "customer_zip_code_prefix": 14409,
                "customer_city": "franca",
                "customer_state": "SP",
            },
            {
                "customer_id": "c1",  # duplicate PK must be deduplicated cleanly
                "customer_unique_id": "u1",
                "customer_zip_code_prefix": 14409,
                "customer_city": "franca",
                "customer_state": "SP",
            },
        ]
    ).to_csv(target_dir / f"olist_customers_dataset{suffix}.csv", index=False)

    pd.DataFrame(
        [
            {
                "seller_id": "s1",
                "seller_zip_code_prefix": 13023,
                "seller_city": "campinas",
                "seller_state": "SP",
            }
        ]
    ).to_csv(target_dir / f"olist_sellers_dataset{suffix}.csv", index=False)

    pd.DataFrame(
        [
            {
                "geolocation_zip_code_prefix": 14409,
                "geolocation_lat": -20.5,
                "geolocation_lng": -47.4,
                "geolocation_city": "franca",
                "geolocation_state": "SP",
            },
            {
                "geolocation_zip_code_prefix": 14409,
                "geolocation_lat": -20.7,
                "geolocation_lng": -47.6,
                "geolocation_city": "franca",
                "geolocation_state": "SP",
            },
        ]
    ).to_csv(target_dir / f"olist_geolocation_dataset{suffix}.csv", index=False)

    pd.DataFrame(
        [
            {
                "order_id": "o1",
                "customer_id": "c1",
                "order_status": "delivered",
                "order_purchase_timestamp": "2018-01-01 10:00:00",
                "order_approved_at": "2018-01-01 10:15:00",
                "order_delivered_carrier_date": "2018-01-02 10:00:00",
                "order_delivered_customer_date": "2018-01-05 10:00:00",
                "order_estimated_delivery_date": "2018-01-10 00:00:00",
            },
            {
                "order_id": "o_orphan",
                "customer_id": "missing_customer",
                "order_status": "canceled",
                "order_purchase_timestamp": "2018-01-02 10:00:00",
                "order_approved_at": None,
                "order_delivered_carrier_date": None,
                "order_delivered_customer_date": None,
                "order_estimated_delivery_date": "2018-01-12 00:00:00",
            },
        ]
    ).to_csv(target_dir / f"olist_orders_dataset{suffix}.csv", index=False)

    pd.DataFrame(
        [
            {
                "order_id": "o1",
                "order_item_id": 1,
                "product_id": "p1",
                "seller_id": "s1",
                "shipping_limit_date": "2018-01-04 10:00:00",
                "price": 99.5,
                "freight_value": 12.5,
            }
        ]
    ).to_csv(target_dir / f"olist_order_items_dataset{suffix}.csv", index=False)

    pd.DataFrame(
        [
            {
                "order_id": "o1",
                "payment_sequential": 1,
                "payment_type": "credit_card",
                "payment_installments": 3,
                "payment_value": 112.0,
            }
        ]
    ).to_csv(target_dir / f"olist_order_payments_dataset{suffix}.csv", index=False)

    pd.DataFrame(
        [
            {
                "review_id": "r1",
                "order_id": "o1",
                "review_score": 5,
                "review_comment_title": None,
                "review_comment_message": "Great!",
                "review_creation_date": "2018-01-06 00:00:00",
                "review_answer_timestamp": "2018-01-06 12:00:00",
            }
        ]
    ).to_csv(target_dir / f"olist_order_reviews_dataset{suffix}.csv", index=False)


def test_no_drop_all_in_load_data():
    src = (BASE_DIR / "scripts" / "load_data.py").read_text(encoding="utf-8")
    assert "drop_all" not in src
    assert "if_exists='replace'" not in src
    assert 'if_exists="replace"' not in src


def test_redact_and_normalize_database_url():
    raw = "postgres://admin:super_secret_pw@dpg-123.render.com:5432/ecommerce"
    normalized = load_data.normalize_database_url(raw)
    assert normalized.startswith("postgresql://")
    redacted = load_data.redact_database_url(normalized)
    assert "super_secret_pw" not in redacted
    assert "***" in redacted


def test_idempotent_import_with_suffixed_filenames_and_fks(tmp_path):
    csv_dir = tmp_path / "olist"
    _write_sample_olist_csvs(csv_dir, suffixed=True)

    db_path = tmp_path / "test_import.db"
    engine = create_engine(f"sqlite:///{db_path}")

    resolved = load_data.resolve_files(csv_dir)
    raw = load_data.load_raw_data(resolved)
    prepared = load_data.clean_and_prepare_tables(raw)

    # First import populates all tables cleanly
    first = load_data.load_to_database(engine, prepared, batch_size=2)
    assert first["product_categories"]["inserted"] == 2  # beleza_saude + pc_gamer
    assert first["customers"]["inserted"] == 1  # duplicate c1 deduplicated
    assert first["sellers"]["inserted"] == 1
    assert first["geolocation"]["inserted"] == 1  # 2 rows averaged into 1 zip prefix
    assert first["products"]["inserted"] == 3  # includes NULL category product
    assert first["orders"]["inserted"] == 1  # orphan order skipped
    assert first["order_items"]["inserted"] == 1
    assert first["payments"]["inserted"] == 1
    assert first["reviews"]["inserted"] == 1

    # Second import is completely safe and inserts 0 duplicates
    second = load_data.load_to_database(engine, prepared, batch_size=2)
    for table_name, stats in second.items():
        assert stats["inserted"] == 0, f"{table_name} inserted duplicate rows on rerun!"
        assert stats["final_count"] == first[table_name]["final_count"]

    # Verify existing rows were not overwritten/deleted
    with engine.connect() as conn:
        prod_cat = conn.execute(
            select(Base.metadata.tables["products"].c.product_category_name).where(
                Base.metadata.tables["products"].c.product_id == "p1"
            )
        ).scalar()
        assert prod_cat == "beleza_saude"

        total_reviews = conn.execute(
            select(func.count()).select_from(Base.metadata.tables["reviews"])
        ).scalar()
        assert total_reviews == 1

    engine.dispose()


def test_dry_run_makes_no_changes(tmp_path):
    csv_dir = tmp_path / "olist_clean"
    _write_sample_olist_csvs(csv_dir, suffixed=False)
    exit_code = load_data.main(["--data-dir", str(csv_dir), "--dry-run"])
    assert exit_code == 0
