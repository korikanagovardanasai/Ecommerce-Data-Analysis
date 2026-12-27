"""Safely import Olist e-commerce CSV datasets into SQLite or PostgreSQL.

Key safety guarantees:
- Never drops, truncates, or overwrites existing tables or records.
- Uses dialect-aware INSERT ... ON CONFLICT DO NOTHING (idempotent reruns).
- Loads tables in strict foreign-key dependency order inside per-table transactions.
- Resolves both clean CSV filenames (data/raw) and "(2)" variants (datasets/Olist Dataset/Olist Dataset).
- Supports --dry-run and --verify-only modes and redacts database credentials in logs.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple
from urllib.parse import urlsplit, urlunsplit

import pandas as pd
from sqlalchemy import MetaData, Table, create_engine, func, inspect, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.engine import Engine

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))

from app.database import Base  # noqa: E402
import app.models  # noqa: F401,E402 - register all ORM tables and FKs

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Candidate filenames support both data/raw/ and datasets/Olist Dataset/Olist Dataset/
FILE_CANDIDATES: Dict[str, Tuple[str, ...]] = {
    "categories": (
        "product_category_name_translation.csv",
        "product_category_name_translation (2).csv",
    ),
    "products": (
        "olist_products_dataset.csv",
        "olist_products_dataset (2).csv",
    ),
    "customers": (
        "olist_customers_dataset.csv",
        "olist_customers_dataset (2).csv",
    ),
    "sellers": (
        "olist_sellers_dataset.csv",
        "olist_sellers_dataset (2).csv",
    ),
    "geolocation": (
        "olist_geolocation_dataset.csv",
        "olist_geolocation_dataset (2).csv",
    ),
    "orders": (
        "olist_orders_dataset.csv",
        "olist_orders_dataset (2).csv",
    ),
    "order_items": (
        "olist_order_items_dataset.csv",
        "olist_order_items_dataset (2).csv",
    ),
    "payments": (
        "olist_order_payments_dataset.csv",
        "olist_order_payments_dataset (2).csv",
    ),
    "reviews": (
        "olist_order_reviews_dataset.csv",
        "olist_order_reviews_dataset (2).csv",
    ),
}

# Strict FK-safe insertion order matching backend/app/models/
LOAD_ORDER: Tuple[str, ...] = (
    "product_categories",
    "customers",
    "sellers",
    "geolocation",
    "products",
    "orders",
    "order_items",
    "payments",
    "reviews",
)

TABLE_PRIMARY_KEYS: Dict[str, List[str]] = {
    "product_categories": ["category_name"],
    "customers": ["customer_id"],
    "sellers": ["seller_id"],
    "geolocation": ["geolocation_zip_code_prefix"],
    "products": ["product_id"],
    "orders": ["order_id"],
    "order_items": ["order_id", "order_item_id"],
    "payments": ["order_id", "payment_sequential"],
    "reviews": ["review_id", "order_id"],
}

DEFAULT_DATA_DIR_CANDIDATES: Tuple[Path, ...] = (
    BASE_DIR / "datasets" / "Olist Dataset" / "Olist Dataset",
    BASE_DIR / "data" / "raw",
)

REQUIRED_RAW_COLUMNS: Dict[str, Sequence[str]] = {
    "categories": ("product_category_name", "product_category_name_english"),
    "products": (
        "product_id",
        "product_category_name",
        "product_name_lenght",
        "product_description_lenght",
        "product_photos_qty",
        "product_weight_g",
        "product_length_cm",
        "product_height_cm",
        "product_width_cm",
    ),
    "customers": (
        "customer_id",
        "customer_unique_id",
        "customer_zip_code_prefix",
        "customer_city",
        "customer_state",
    ),
    "sellers": (
        "seller_id",
        "seller_zip_code_prefix",
        "seller_city",
        "seller_state",
    ),
    "geolocation": (
        "geolocation_zip_code_prefix",
        "geolocation_lat",
        "geolocation_lng",
        "geolocation_city",
        "geolocation_state",
    ),
    "orders": (
        "order_id",
        "customer_id",
        "order_status",
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ),
    "order_items": (
        "order_id",
        "order_item_id",
        "product_id",
        "seller_id",
        "shipping_limit_date",
        "price",
        "freight_value",
    ),
    "payments": (
        "order_id",
        "payment_sequential",
        "payment_type",
        "payment_installments",
        "payment_value",
    ),
    "reviews": (
        "review_id",
        "order_id",
        "review_score",
        "review_comment_title",
        "review_comment_message",
        "review_creation_date",
        "review_answer_timestamp",
    ),
}

# Fallback English labels for known Olist categories absent from the translation CSV
EXTRA_CATEGORY_TRANSLATIONS: Dict[str, str] = {
    "pc_gamer": "pc_gamer",
    "portateis_cozinha_e_preparadores_de_alimentos": "small_appliances_kitchen_food_preparers",
}


def redact_database_url(url: str) -> str:
    """Return a log-safe version of a SQLAlchemy URL without password."""
    try:
        parts = urlsplit(url)
        if parts.password is None:
            return url
        username = parts.username or ""
        host = parts.hostname or ""
        port = f":{parts.port}" if parts.port else ""
        netloc = f"{username}:***@{host}{port}"
        return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))
    except Exception:
        return "<redacted database url>"


def normalize_database_url(url: str) -> str:
    """Normalize postgres:// URLs for SQLAlchemy 2.0 compatibility."""
    clean = url.strip()
    if clean.startswith("postgres://"):
        clean = clean.replace("postgres://", "postgresql://", 1)
    return clean


def create_target_engine(database_url: str) -> Engine:
    """Create a dedicated SQLAlchemy engine without mutating backend/app/database.py."""
    normalized = normalize_database_url(database_url)
    if normalized.startswith("sqlite"):
        return create_engine(
            normalized,
            connect_args={"check_same_thread": False, "timeout": 30},
            pool_pre_ping=True,
        )
    return create_engine(
        normalized,
        connect_args={"connect_timeout": 15},
        pool_pre_ping=True,
    )


def resolve_data_dir(explicit_dir: Optional[str]) -> Path:
    """Find a dataset directory containing all required Olist CSV files."""
    if explicit_dir:
        candidate = Path(explicit_dir)
        if not candidate.is_absolute():
            candidate = (BASE_DIR / candidate).resolve()
        return candidate

    for candidate in DEFAULT_DATA_DIR_CANDIDATES:
        if candidate.is_dir():
            try:
                resolve_files(candidate)
                return candidate
            except FileNotFoundError:
                continue

    return DEFAULT_DATA_DIR_CANDIDATES[0]


def resolve_files(data_dir: Path) -> Dict[str, Path]:
    """Resolve exact CSV paths, supporting both standard and '(2)' suffixed filenames."""
    if not data_dir.is_dir():
        raise FileNotFoundError(f"Dataset directory does not exist: {data_dir}")

    resolved: Dict[str, Path] = {}
    missing: List[str] = []

    for key, candidates in FILE_CANDIDATES.items():
        match = next((data_dir / name for name in candidates if (data_dir / name).is_file()), None)
        if match is None:
            missing.append(f"{key} (expected one of: {', '.join(candidates)})")
        else:
            resolved[key] = match

    if missing:
        raise FileNotFoundError("Missing required CSV files:\n  - " + "\n  - ".join(missing))

    return resolved


def _format_timestamps(series: pd.Series) -> pd.Series:
    parsed = pd.to_datetime(series, errors="coerce")
    return parsed.dt.strftime("%Y-%m-%d %H:%M:%S").where(parsed.notna(), None)


def _to_nullable_str(series: pd.Series) -> pd.Series:
    return series.map(
        lambda v: None
        if pd.isna(v)
        else (str(int(v)) if isinstance(v, float) and v.is_integer() else str(v).strip())
    )


def _to_nullable_int(series: pd.Series) -> pd.Series:
    numeric = pd.to_numeric(series, errors="coerce")
    return numeric.map(lambda v: None if pd.isna(v) else int(round(v))).astype(object)


def _to_nullable_float(series: pd.Series) -> pd.Series:
    numeric = pd.to_numeric(series, errors="coerce")
    return numeric.map(lambda v: None if pd.isna(v) else float(v)).astype(object)


def _normalize_records(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Convert DataFrame rows into plain Python dicts with None for SQL NULLs."""
    records: List[Dict[str, Any]] = []
    cols = list(df.columns)
    for row in df.itertuples(index=False, name=None):
        rec: Dict[str, Any] = {}
        for col, val in zip(cols, row):
            if val is None or (isinstance(val, float) and pd.isna(val)) or pd.isna(val):
                rec[col] = None
            elif hasattr(val, "item"):
                rec[col] = val.item()
            else:
                rec[col] = val
        records.append(rec)
    return records


def load_raw_data(resolved_files: Dict[str, Path]) -> Dict[str, pd.DataFrame]:
    """Load and validate raw CSV headers for all required datasets."""
    logger.info("Loading raw CSV files...")
    raw: Dict[str, pd.DataFrame] = {}

    for key, filepath in resolved_files.items():
        df = pd.read_csv(filepath, low_memory=False)
        expected_cols = REQUIRED_RAW_COLUMNS[key]
        missing_cols = [c for c in expected_cols if c not in df.columns]
        if missing_cols:
            raise ValueError(f"CSV '{filepath.name}' is missing required columns: {missing_cols}")
        raw[key] = df
        logger.info("Loaded %-12s from %-46s (%9s rows)", key, filepath.name, f"{len(df):,}")

    return raw


def clean_and_prepare_tables(raw: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    """Clean raw DataFrames into exact ORM table schemas with PK/FK integrity."""
    logger.info("Cleaning and normalizing datasets to match ORM schema...")
    tables: Dict[str, pd.DataFrame] = {}

    # 1. product_categories (must include every non-null category referenced by products!)
    cats = raw["categories"][["product_category_name", "product_category_name_english"]].copy()
    cats.rename(
        columns={
            "product_category_name": "category_name",
            "product_category_name_english": "category_name_english",
        },
        inplace=True,
    )
    cats["category_name"] = _to_nullable_str(cats["category_name"])
    cats["category_name_english"] = _to_nullable_str(cats["category_name_english"])
    cats = cats.dropna(subset=["category_name"]).drop_duplicates(subset=["category_name"], keep="first")

    # Add any product categories present in products CSV but missing from translation CSV
    prod_cats_raw = _to_nullable_str(raw["products"]["product_category_name"])
    existing_cat_names = set(cats["category_name"].tolist())
    missing_product_cats = sorted(
        {c for c in prod_cats_raw.dropna().tolist() if c not in existing_cat_names}
    )
    if missing_product_cats:
        logger.info(
            "Adding %d categories found in products CSV but absent from translation CSV: %s",
            len(missing_product_cats),
            missing_product_cats,
        )
        extra_df = pd.DataFrame(
            [
                {
                    "category_name": name,
                    "category_name_english": EXTRA_CATEGORY_TRANSLATIONS.get(name, name),
                }
                for name in missing_product_cats
            ]
        )
        cats = pd.concat([cats, extra_df], ignore_index=True)

    tables["product_categories"] = cats.drop_duplicates(subset=["category_name"], keep="first")

    # 2. customers
    customers = raw["customers"][
        ["customer_id", "customer_unique_id", "customer_zip_code_prefix", "customer_city", "customer_state"]
    ].copy()
    customers["customer_id"] = _to_nullable_str(customers["customer_id"])
    customers["customer_unique_id"] = _to_nullable_str(customers["customer_unique_id"])
    customers["customer_zip_code_prefix"] = _to_nullable_str(customers["customer_zip_code_prefix"])
    customers["customer_city"] = _to_nullable_str(customers["customer_city"])
    customers["customer_state"] = _to_nullable_str(customers["customer_state"])
    customers = customers.dropna(subset=["customer_id", "customer_unique_id"])
    customers = customers.drop_duplicates(subset=["customer_id"], keep="first")
    tables["customers"] = customers

    # 3. sellers
    sellers = raw["sellers"][
        ["seller_id", "seller_zip_code_prefix", "seller_city", "seller_state"]
    ].copy()
    sellers["seller_id"] = _to_nullable_str(sellers["seller_id"])
    sellers["seller_zip_code_prefix"] = _to_nullable_str(sellers["seller_zip_code_prefix"])
    sellers["seller_city"] = _to_nullable_str(sellers["seller_city"])
    sellers["seller_state"] = _to_nullable_str(sellers["seller_state"])
    sellers = sellers.dropna(subset=["seller_id"]).drop_duplicates(subset=["seller_id"], keep="first")
    tables["sellers"] = sellers

    # 4. geolocation (deduplicate ~1M rows into unique zip prefixes)
    geo_raw = raw["geolocation"].copy()
    geo_raw["geolocation_zip_code_prefix"] = _to_nullable_str(geo_raw["geolocation_zip_code_prefix"])
    geo_raw["geolocation_lat"] = pd.to_numeric(geo_raw["geolocation_lat"], errors="coerce")
    geo_raw["geolocation_lng"] = pd.to_numeric(geo_raw["geolocation_lng"], errors="coerce")
    geo_raw = geo_raw.dropna(subset=["geolocation_zip_code_prefix"])
    geo = geo_raw.groupby("geolocation_zip_code_prefix", as_index=False).agg(
        {
            "geolocation_lat": "mean",
            "geolocation_lng": "mean",
            "geolocation_city": "first",
            "geolocation_state": "first",
        }
    )
    geo["geolocation_lat"] = _to_nullable_float(geo["geolocation_lat"])
    geo["geolocation_lng"] = _to_nullable_float(geo["geolocation_lng"])
    geo["geolocation_city"] = _to_nullable_str(geo["geolocation_city"])
    geo["geolocation_state"] = _to_nullable_str(geo["geolocation_state"])
    tables["geolocation"] = geo

    # 5. products (keep Portuguese FK key; fix typo column names; keep NULL categories as NULL)
    products = raw["products"].copy()
    products.rename(
        columns={
            "product_name_lenght": "product_name_length",
            "product_description_lenght": "product_description_length",
        },
        inplace=True,
    )
    products = products[
        [
            "product_id",
            "product_category_name",
            "product_name_length",
            "product_description_length",
            "product_photos_qty",
            "product_weight_g",
            "product_length_cm",
            "product_height_cm",
            "product_width_cm",
        ]
    ].copy()
    products["product_id"] = _to_nullable_str(products["product_id"])
    products["product_category_name"] = _to_nullable_str(products["product_category_name"])
    for col in ("product_name_length", "product_description_length", "product_photos_qty"):
        products[col] = _to_nullable_int(products[col])
    for col in ("product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"):
        products[col] = _to_nullable_float(products[col])
    products = products.dropna(subset=["product_id"]).drop_duplicates(subset=["product_id"], keep="first")
    tables["products"] = products

    # 6. orders
    orders = raw["orders"][
        [
            "order_id",
            "customer_id",
            "order_status",
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ]
    ].copy()
    orders["order_id"] = _to_nullable_str(orders["order_id"])
    orders["customer_id"] = _to_nullable_str(orders["customer_id"])
    orders["order_status"] = _to_nullable_str(orders["order_status"])
    for col in (
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ):
        orders[col] = _format_timestamps(orders[col])
    orders = orders.dropna(subset=["order_id", "customer_id"]).drop_duplicates(subset=["order_id"], keep="first")
    valid_customers = set(customers["customer_id"].tolist())
    orphan_orders = int((~orders["customer_id"].isin(valid_customers)).sum())
    if orphan_orders:
        logger.warning("Skipping %d orders with missing customer_id FK.", orphan_orders)
        orders = orders[orders["customer_id"].isin(valid_customers)]
    tables["orders"] = orders

    # 7. order_items
    items = raw["order_items"][
        ["order_id", "order_item_id", "product_id", "seller_id", "shipping_limit_date", "price", "freight_value"]
    ].copy()
    items["order_id"] = _to_nullable_str(items["order_id"])
    items["order_item_id"] = _to_nullable_int(items["order_item_id"])
    items["product_id"] = _to_nullable_str(items["product_id"])
    items["seller_id"] = _to_nullable_str(items["seller_id"])
    items["shipping_limit_date"] = _format_timestamps(items["shipping_limit_date"])
    items["price"] = pd.to_numeric(items["price"], errors="coerce").clip(lower=0)
    items["freight_value"] = pd.to_numeric(items["freight_value"], errors="coerce").clip(lower=0)
    items = items.dropna(subset=["order_id", "order_item_id", "product_id", "seller_id", "price"])
    items["price"] = _to_nullable_float(items["price"])
    items["freight_value"] = _to_nullable_float(items["freight_value"])
    items = items.drop_duplicates(subset=["order_id", "order_item_id"], keep="first")

    valid_orders = set(orders["order_id"].tolist())
    valid_products = set(products["product_id"].tolist())
    valid_sellers = set(sellers["seller_id"].tolist())
    fk_mask = (
        items["order_id"].isin(valid_orders)
        & items["product_id"].isin(valid_products)
        & items["seller_id"].isin(valid_sellers)
    )
    orphan_items = int((~fk_mask).sum())
    if orphan_items:
        logger.warning("Skipping %d order_items with missing parent FKs.", orphan_items)
        items = items[fk_mask]
    tables["order_items"] = items

    # 8. payments (matches ORM table name 'payments', NOT 'order_payments')
    payments = raw["payments"][
        ["order_id", "payment_sequential", "payment_type", "payment_installments", "payment_value"]
    ].copy()
    payments["order_id"] = _to_nullable_str(payments["order_id"])
    payments["payment_sequential"] = _to_nullable_int(payments["payment_sequential"])
    payments["payment_type"] = _to_nullable_str(payments["payment_type"])
    payments["payment_installments"] = _to_nullable_int(payments["payment_installments"])
    payments["payment_value"] = _to_nullable_float(payments["payment_value"])
    payments = payments.dropna(subset=["order_id", "payment_sequential"])
    payments = payments.drop_duplicates(subset=["order_id", "payment_sequential"], keep="first")
    orphan_payments = int((~payments["order_id"].isin(valid_orders)).sum())
    if orphan_payments:
        logger.warning("Skipping %d payments with missing order_id FK.", orphan_payments)
        payments = payments[payments["order_id"].isin(valid_orders)]
    tables["payments"] = payments

    # 9. reviews (matches ORM table name 'reviews', NOT 'order_reviews')
    reviews = raw["reviews"][
        [
            "review_id",
            "order_id",
            "review_score",
            "review_comment_title",
            "review_comment_message",
            "review_creation_date",
            "review_answer_timestamp",
        ]
    ].copy()
    reviews["review_id"] = _to_nullable_str(reviews["review_id"])
    reviews["order_id"] = _to_nullable_str(reviews["order_id"])
    reviews["review_score"] = _to_nullable_int(reviews["review_score"])
    reviews["review_comment_title"] = reviews["review_comment_title"].fillna("").astype(str)
    reviews["review_comment_message"] = reviews["review_comment_message"].fillna("").astype(str)
    reviews["review_creation_date"] = _format_timestamps(reviews["review_creation_date"])
    reviews["review_answer_timestamp"] = _format_timestamps(reviews["review_answer_timestamp"])
    reviews = reviews.dropna(subset=["review_id", "order_id"])
    reviews = reviews.drop_duplicates(subset=["review_id", "order_id"], keep="first")
    orphan_reviews = int((~reviews["order_id"].isin(valid_orders)).sum())
    if orphan_reviews:
        logger.warning("Skipping %d reviews with missing order_id FK.", orphan_reviews)
        reviews = reviews[reviews["order_id"].isin(valid_orders)]
    tables["reviews"] = reviews

    # Validate cleaned DataFrame columns exactly match SQLAlchemy model tables
    for table_name in LOAD_ORDER:
        orm_table = Base.metadata.tables[table_name]
        expected = set(orm_table.columns.keys())
        actual = set(tables[table_name].columns.tolist())
        if actual != expected:
            raise ValueError(
                f"Prepared columns for '{table_name}' do not match ORM model. "
                f"Missing: {sorted(expected - actual)}, Extra: {sorted(actual - expected)}"
            )
        logger.info("Prepared %-20s %9s rows (columns verified)", table_name, f"{len(tables[table_name]):,}")

    return tables


def save_processed_data(tables: Dict[str, pd.DataFrame], processed_dir: Path) -> None:
    """Optionally export cleaned CSVs to data/processed/."""
    logger.info("Saving processed CSVs to %s...", processed_dir)
    processed_dir.mkdir(parents=True, exist_ok=True)
    for table_name, df in tables.items():
        out_path = processed_dir / f"{table_name}_processed.csv"
        df.to_csv(out_path, index=False)
        logger.info("Saved %s (%s rows)", out_path.name, f"{len(df):,}")


def _build_insert_stmt(dialect_name: str, table: Table, pk_cols: List[str]):
    if dialect_name == "postgresql":
        return lambda batch: pg_insert(table).values(batch).on_conflict_do_nothing(index_elements=pk_cols)
    if dialect_name == "sqlite":
        return lambda batch: sqlite_insert(table).values(batch).on_conflict_do_nothing(index_elements=pk_cols)
    raise RuntimeError(
        f"Unsupported database dialect '{dialect_name}'. Supported dialects: postgresql, sqlite."
    )


def verify_database(engine: Engine, tables_to_check: Optional[Sequence[str]] = None) -> Dict[str, int]:
    """Inspect database schema and return row counts for all ORM tables (read-only)."""
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    target_tables = list(tables_to_check) if tables_to_check else sorted(Base.metadata.tables.keys())
    counts: Dict[str, int] = {}

    logger.info("Database verification (dialect=%s):", engine.dialect.name)
    with engine.connect() as conn:
        for table_name in target_tables:
            if table_name not in existing_tables:
                logger.info("  %-24s MISSING TABLE", table_name)
                counts[table_name] = -1
                continue
            tbl = Table(table_name, MetaData(), autoload_with=engine)
            count = int(conn.execute(select(func.count()).select_from(tbl)).scalar() or 0)
            counts[table_name] = count
            logger.info("  %-24s %10s rows", table_name, f"{count:,}")

    return counts


def load_to_database(
    engine: Engine,
    tables: Dict[str, pd.DataFrame],
    batch_size: int = 1000,
    selected_tables: Optional[Sequence[str]] = None,
) -> Dict[str, Dict[str, int]]:
    """Safely create missing tables and insert rows with ON CONFLICT DO NOTHING."""
    if batch_size < 1:
        raise ValueError("batch_size must be >= 1")

    dialect_name = engine.dialect.name
    if dialect_name not in ("postgresql", "sqlite"):
        raise RuntimeError(f"Unsupported dialect '{dialect_name}'. Expected postgresql or sqlite.")

    # Non-destructive: only creates tables that do not yet exist.
    logger.info("Ensuring missing tables exist (non-destructive create_all)...")
    Base.metadata.create_all(bind=engine)

    order = [t for t in LOAD_ORDER if selected_tables is None or t in selected_tables]
    summary: Dict[str, Dict[str, int]] = {}

    for table_name in order:
        df = tables[table_name]
        orm_table = Base.metadata.tables[table_name]
        pk_cols = TABLE_PRIMARY_KEYS[table_name]
        make_stmt = _build_insert_stmt(dialect_name, orm_table, pk_cols)

        records = _normalize_records(df)
        total = len(records)
        if total == 0:
            summary[table_name] = {"source": 0, "inserted": 0, "skipped": 0, "final_count": 0}
            continue

        logger.info("Importing %-20s (%s source rows, batch_size=%d)...", table_name, f"{total:,}", batch_size)
        t0 = time.monotonic()
        inserted_total = 0

        # One transaction per table: atomic and cleanly rolled back on any error
        with engine.begin() as conn:
            before_count = int(conn.execute(select(func.count()).select_from(orm_table)).scalar() or 0)
            for start in range(0, total, batch_size):
                batch = records[start : start + batch_size]
                result = conn.execute(make_stmt(batch))
                if result.rowcount is not None and result.rowcount > 0:
                    inserted_total += int(result.rowcount)

                done = min(start + batch_size, total)
                if done == total or done % (batch_size * 10) == 0:
                    pct = done / total * 100
                    logger.info("  %s: %s / %s (%.1f%%)", table_name, f"{done:,}", f"{total:,}", pct)

            after_count = int(conn.execute(select(func.count()).select_from(orm_table)).scalar() or 0)

        inserted = max(0, after_count - before_count)
        skipped = max(0, total - inserted)
        elapsed = time.monotonic() - t0
        summary[table_name] = {
            "source": total,
            "inserted": inserted,
            "skipped": skipped,
            "final_count": after_count,
        }
        logger.info(
            "Done %-20s: inserted=%s, skipped_existing=%s, total_in_db=%s (%.1fs)",
            table_name,
            f"{inserted:,}",
            f"{skipped:,}",
            f"{after_count:,}",
            elapsed,
        )

    return summary


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Safely and idempotently import Olist CSV datasets into SQLite or PostgreSQL."
    )
    parser.add_argument(
        "--data-dir",
        type=str,
        default=None,
        help="Directory containing raw Olist CSVs (auto-detects datasets/Olist Dataset/Olist Dataset or data/raw).",
    )
    parser.add_argument(
        "--processed-dir",
        type=str,
        default="data/processed",
        help="Directory to write processed CSVs when --save-processed is set.",
    )
    parser.add_argument(
        "--save-processed",
        action="store_true",
        help="Also write cleaned CSV files to --processed-dir.",
    )
    parser.add_argument(
        "--database-url",
        type=str,
        default=None,
        help="Target SQLAlchemy database URL (defaults to DATABASE_URL environment variable).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=1000,
        help="Number of rows per INSERT batch (default: 1000).",
    )
    parser.add_argument(
        "--tables",
        type=str,
        default=None,
        help=f"Optional comma-separated subset of tables to load. Valid: {', '.join(LOAD_ORDER)}",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate files, columns, PKs, and FKs without writing anything to the database.",
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Only inspect the target database schema and print row counts (read-only).",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)

    selected_tables: Optional[List[str]] = None
    if args.tables:
        requested = [t.strip() for t in args.tables.split(",") if t.strip()]
        invalid = [t for t in requested if t not in LOAD_ORDER]
        if invalid:
            logger.error("Invalid table names: %s. Valid tables: %s", invalid, ", ".join(LOAD_ORDER))
            return 2
        selected_tables = [t for t in LOAD_ORDER if t in requested]

    db_url = args.database_url or os.getenv("DATABASE_URL")

    if args.verify_only:
        if not db_url:
            logger.error("Set DATABASE_URL or pass --database-url for --verify-only.")
            return 2
        logger.info("Connecting (read-only) to %s", redact_database_url(db_url))
        engine = create_target_engine(db_url)
        try:
            verify_database(engine)
            return 0
        finally:
            engine.dispose()

    data_dir = resolve_data_dir(args.data_dir)
    logger.info("Using dataset directory: %s", data_dir)
    resolved_files = resolve_files(data_dir)
    raw = load_raw_data(resolved_files)
    tables = clean_and_prepare_tables(raw)

    if args.save_processed:
        processed_dir = Path(args.processed_dir)
        if not processed_dir.is_absolute():
            processed_dir = (BASE_DIR / processed_dir).resolve()
        save_processed_data(tables, processed_dir)

    if args.dry_run:
        logger.info("DRY RUN complete: all CSV files, columns, PKs, and FKs validated. No database changes made.")
        return 0

    if not db_url:
        logger.error("DATABASE_URL is not set. Export DATABASE_URL or pass --database-url (or use --dry-run).")
        return 2

    logger.info("Target database: %s", redact_database_url(db_url))
    engine = create_target_engine(db_url)
    try:
        load_to_database(engine, tables, batch_size=args.batch_size, selected_tables=selected_tables)
        logger.info("Post-import verification:")
        verify_database(engine, tables_to_check=selected_tables or LOAD_ORDER)
        logger.info("Safe import complete.")
        return 0
    except Exception:
        logger.exception("Import failed (per-table transaction rolled back safely).")
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
