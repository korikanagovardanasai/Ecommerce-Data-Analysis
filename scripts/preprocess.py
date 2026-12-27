"""Build customer_features and RFM segments safely without overwriting existing tables."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import Optional, Sequence

import pandas as pd
from sqlalchemy.engine import Engine

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "backend"))

from scripts.db_utils import (  # noqa: E402
    create_pipeline_engine,
    redact_database_url,
    safe_insert_df,
    verify_tables,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def load_data(engine: Engine):
    logger.info("Loading source tables from database...")
    customers = pd.read_sql("SELECT customer_id, customer_unique_id, customer_city, customer_state FROM customers", con=engine)
    orders = pd.read_sql(
        "SELECT order_id, customer_id, order_status, order_purchase_timestamp, order_delivered_customer_date FROM orders",
        con=engine,
    )
    order_items = pd.read_sql("SELECT order_id, order_item_id, product_id, freight_value FROM order_items", con=engine)
    products = pd.read_sql("SELECT product_id, product_category_name FROM products", con=engine)
    payments = pd.read_sql("SELECT order_id, payment_type, payment_value FROM payments", con=engine)
    reviews = pd.read_sql("SELECT order_id, review_score FROM reviews", con=engine)
    return customers, orders, order_items, products, payments, reviews


def _safe_qcut_labels(series: pd.Series, labels: Sequence[int]) -> pd.Series:
    """Compute quintile scores safely even for small test datasets with ties."""
    if len(series) < 2 or series.nunique() < 2:
        return pd.Series([3] * len(series), index=series.index, dtype=int)
    ranked = series.rank(method="first")
    try:
        bins = pd.qcut(ranked, q=min(5, len(series)), duplicates="drop")
        n_bins = bins.cat.categories.size
        use_labels = list(labels)[:n_bins]
        return pd.qcut(ranked, q=n_bins, labels=use_labels).astype(int)
    except ValueError:
        return pd.Series([3] * len(series), index=series.index, dtype=int)


def calculate_features(customers, orders, order_items, products, payments, reviews) -> pd.DataFrame:
    logger.info("Calculating customer features...")
    delivered_orders = orders[orders["order_status"] == "delivered"].copy()
    if delivered_orders.empty:
        logger.warning("No delivered orders found; cannot build customer_features.")
        return pd.DataFrame()

    delivered_orders["order_purchase_timestamp"] = pd.to_datetime(delivered_orders["order_purchase_timestamp"], errors="coerce")
    delivered_orders["order_delivered_customer_date"] = pd.to_datetime(delivered_orders["order_delivered_customer_date"], errors="coerce")
    delivered_orders["delivery_time"] = (
        delivered_orders["order_delivered_customer_date"] - delivered_orders["order_purchase_timestamp"]
    ).dt.days

    df = delivered_orders.merge(customers, on="customer_id", how="left")
    df = df.dropna(subset=["customer_unique_id"])

    reference_date = df["order_purchase_timestamp"].max() + pd.Timedelta(days=1)

    last_purchase = df.groupby("customer_unique_id")["order_purchase_timestamp"].max().reset_index()
    last_purchase["recency"] = (reference_date - last_purchase["order_purchase_timestamp"]).dt.days
    last_purchase.rename(columns={"order_purchase_timestamp": "last_purchase_date"}, inplace=True)

    first_purchase = df.groupby("customer_unique_id")["order_purchase_timestamp"].min().reset_index()
    first_purchase.rename(columns={"order_purchase_timestamp": "first_purchase_date"}, inplace=True)

    frequency = df.groupby("customer_unique_id")["order_id"].nunique().reset_index()
    frequency.rename(columns={"order_id": "frequency"}, inplace=True)

    payment_sum = payments.groupby("order_id")["payment_value"].sum().reset_index()
    df_payments = df.merge(payment_sum, on="order_id", how="left")
    monetary = df_payments.groupby("customer_unique_id")["payment_value"].sum().reset_index()
    monetary.rename(columns={"payment_value": "monetary"}, inplace=True)

    item_stats = order_items.groupby("order_id").agg(
        items_in_order=("order_item_id", "count"),
        avg_freight_per_order=("freight_value", "mean"),
    ).reset_index()
    df_items = df.merge(item_stats, on="order_id", how="left")
    item_features = df_items.groupby("customer_unique_id").agg(
        total_items=("items_in_order", "sum"),
        average_freight_cost=("avg_freight_per_order", "mean"),
    ).reset_index()

    review_stats = reviews.groupby("order_id")["review_score"].mean().reset_index()
    df_reviews = df.merge(review_stats, on="order_id", how="left")
    review_features = df_reviews.groupby("customer_unique_id")["review_score"].mean().reset_index()
    review_features.rename(columns={"review_score": "average_review_score"}, inplace=True)

    items_products = order_items.merge(products, on="product_id", how="left")
    df_prod = df.merge(items_products, on="order_id", how="inner")
    if not df_prod.empty:
        prod_counts = (
            df_prod.dropna(subset=["product_category_name"])
            .groupby(["customer_unique_id", "product_category_name"])
            .size()
            .reset_index(name="cnt")
            .sort_values(["customer_unique_id", "cnt"], ascending=[True, False])
            .drop_duplicates(subset=["customer_unique_id"], keep="first")
        )
        pref_cat = prod_counts[["customer_unique_id", "product_category_name"]].rename(
            columns={"product_category_name": "preferred_product_category"}
        )
    else:
        pref_cat = pd.DataFrame(columns=["customer_unique_id", "preferred_product_category"])

    df_pay = df.merge(payments, on="order_id", how="inner")
    if not df_pay.empty:
        pay_counts = (
            df_pay.dropna(subset=["payment_type"])
            .groupby(["customer_unique_id", "payment_type"])
            .size()
            .reset_index(name="cnt")
            .sort_values(["customer_unique_id", "cnt"], ascending=[True, False])
            .drop_duplicates(subset=["customer_unique_id"], keep="first")
        )
        pref_pay = pay_counts[["customer_unique_id", "payment_type"]].rename(
            columns={"payment_type": "preferred_payment_method"}
        )
    else:
        pref_pay = pd.DataFrame(columns=["customer_unique_id", "preferred_payment_method"])

    delivery = df.groupby("customer_unique_id")["delivery_time"].mean().reset_index()
    delivery.rename(columns={"delivery_time": "average_delivery_time"}, inplace=True)

    df_sorted = df.sort_values("order_purchase_timestamp", ascending=False)
    recent_loc = df_sorted.drop_duplicates(subset=["customer_unique_id"])[
        ["customer_unique_id", "customer_state", "customer_city"]
    ]

    cancelled_orders = orders[orders["order_status"] == "canceled"]
    df_canc = cancelled_orders.merge(customers, on="customer_id", how="inner")
    cancelled = df_canc.groupby("customer_unique_id")["order_id"].count().reset_index()
    cancelled.rename(columns={"order_id": "cancelled_order_count"}, inplace=True)

    features = last_purchase.merge(first_purchase, on="customer_unique_id", how="outer")
    features = features.merge(frequency, on="customer_unique_id", how="outer")
    features = features.merge(monetary, on="customer_unique_id", how="outer")
    features = features.merge(item_features, on="customer_unique_id", how="outer")
    features = features.merge(review_features, on="customer_unique_id", how="outer")
    features = features.merge(pref_cat, on="customer_unique_id", how="outer")
    features = features.merge(pref_pay, on="customer_unique_id", how="outer")
    features = features.merge(delivery, on="customer_unique_id", how="outer")
    features = features.merge(recent_loc, on="customer_unique_id", how="outer")
    features = features.merge(cancelled, on="customer_unique_id", how="left")

    features["cancelled_order_count"] = features["cancelled_order_count"].fillna(0).astype(int)
    features["recency"] = features["recency"].fillna(0).astype(int)
    features["frequency"] = features["frequency"].fillna(0).astype(int)
    features["total_orders"] = features["frequency"].astype(int)
    features["total_items"] = features["total_items"].fillna(0).astype(int)
    features["monetary"] = features["monetary"].fillna(0.0).astype(float)
    features["total_spending"] = features["monetary"].astype(float)
    safe_freq = features["frequency"].replace(0, pd.NA)
    features["average_order_value"] = (features["monetary"] / safe_freq).fillna(0.0).astype(float)
    features["average_items_per_order"] = (features["total_items"] / safe_freq).fillna(0.0).astype(float)
    features["average_freight_cost"] = features["average_freight_cost"].fillna(0.0).astype(float)
    features["average_review_score"] = features["average_review_score"].fillna(0.0).astype(float)
    features["average_delivery_time"] = features["average_delivery_time"].fillna(-1.0).astype(float)
    features["preferred_product_category"] = features["preferred_product_category"].fillna("unknown").astype(str)
    features["preferred_payment_method"] = features["preferred_payment_method"].fillna("unknown").astype(str)
    features["last_purchase_date"] = features["last_purchase_date"].dt.strftime("%Y-%m-%d %H:%M:%S")
    features["first_purchase_date"] = features["first_purchase_date"].dt.strftime("%Y-%m-%d %H:%M:%S")
    return features


def calculate_rfm_segments(features: pd.DataFrame) -> pd.DataFrame:
    if features.empty:
        return features
    logger.info("Calculating RFM scores and segments...")
    features = features.copy()
    features["rfm_r_score"] = _safe_qcut_labels(features["recency"], [5, 4, 3, 2, 1])
    features["rfm_f_score"] = _safe_qcut_labels(features["frequency"], [1, 2, 3, 4, 5])
    features["rfm_m_score"] = _safe_qcut_labels(features["monetary"], [1, 2, 3, 4, 5])
    features["rfm_score"] = (
        features["rfm_r_score"] * 100 + features["rfm_f_score"] * 10 + features["rfm_m_score"]
    ).astype(int)

    def get_segment(row) -> str:
        r, f, m = row["rfm_r_score"], row["rfm_f_score"], row["rfm_m_score"]
        if r >= 4 and f >= 4 and m >= 4:
            return "Champions"
        if r >= 3 and f >= 3 and m >= 3:
            return "Loyal Customers"
        if r >= 4 and f >= 1 and m >= 1 and not (f >= 4 and m >= 4):
            return "New Customers" if f <= 2 else "Potential Loyalists"
        if r <= 2 and f >= 3:
            return "Can't Lose Them" if (f >= 4 and m >= 4) else "At Risk"
        if r <= 2 and f <= 2:
            return "Lost"
        return "Others"

    features["rfm_segment"] = features.apply(get_segment, axis=1)
    return features


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Safely compute and insert customer_features.")
    parser.add_argument("--database-url", type=str, default=None, help="Target SQLAlchemy URL (or set DATABASE_URL).")
    parser.add_argument("--features-dir", type=str, default="data/features", help="Directory to save customer_features.csv.")
    parser.add_argument("--save-csv", action="store_true", help="Also write customer_features.csv locally.")
    parser.add_argument("--batch-size", type=int, default=1000, help="Rows per INSERT batch (default: 1000).")
    parser.add_argument("--dry-run", action="store_true", help="Compute and validate without writing to DB.")
    parser.add_argument("--verify-only", action="store_true", help="Only print current row counts.")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    db_url = args.database_url or os.getenv("DATABASE_URL")
    if not db_url:
        logger.error("DATABASE_URL is not set. Export DATABASE_URL or pass --database-url.")
        return 2

    logger.info("Connecting to %s", redact_database_url(db_url))
    engine = create_pipeline_engine(db_url)
    try:
        if args.verify_only:
            verify_tables(engine, ["customers", "orders", "customer_features"])
            return 0

        customers, orders, order_items, products, payments, reviews = load_data(engine)
        features = calculate_features(customers, orders, order_items, products, payments, reviews)
        features = calculate_rfm_segments(features)

        if features.empty:
            logger.error("No customer features were generated.")
            return 1

        logger.info("Generated %s customer_features rows.", f"{len(features):,}")
        if args.save_csv:
            out_dir = Path(args.features_dir)
            if not out_dir.is_absolute():
                out_dir = (BASE_DIR / out_dir).resolve()
            out_dir.mkdir(parents=True, exist_ok=True)
            out_path = out_dir / "customer_features.csv"
            features.to_csv(out_path, index=False)
            logger.info("Saved %s", out_path)

        if args.dry_run:
            logger.info("DRY RUN complete: %s customer_features rows prepared. No DB writes made.", f"{len(features):,}")
            return 0

        safe_insert_df(engine, "customer_features", features, pk_cols=["customer_unique_id"], batch_size=args.batch_size)
        verify_tables(engine, ["customer_features"])
        return 0
    except Exception:
        logger.exception("Preprocessing failed (transaction rolled back safely).")
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
