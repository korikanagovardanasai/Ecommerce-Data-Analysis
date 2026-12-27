"""Build product_popularity, product_similarity, and recommendations safely.

Key improvements over the legacy script:
- Eliminates the 32,951 x 32,951 dense cosine_similarity matrix (~8.6 GB RAM)
  by using exact category-group lookups (<10 MB RAM, identical scores for one-hot categories).
- Filters recommendations to customer_unique_id values present in customer_features (PostgreSQL FK-safe).
- Uses non-destructive INSERT ... ON CONFLICT DO NOTHING with per-table transactions.
- Supports --top-recs, --top-sim, and --skip-similarity to fit comfortably within Render Free PostgreSQL limits.
"""

from __future__ import annotations

import argparse
import datetime
import json
import logging
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "backend"))

from scripts.db_utils import (  # noqa: E402
    create_pipeline_engine,
    redact_database_url,
    safe_insert_df,
    upsert_model_metadata,
    verify_tables,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Safely generate product popularity, similarity, and recommendations.")
    parser.add_argument("--database-url", type=str, default=None, help="Target SQLAlchemy URL (or set DATABASE_URL).")
    parser.add_argument("--batch-size", type=int, default=1000, help="Rows per INSERT batch (default: 1000).")
    parser.add_argument("--top-recs", type=int, default=10, help="Recommendations per customer (default: 10; lower saves DB storage).")
    parser.add_argument("--top-sim", type=int, default=10, help="Similar products per product (default: 10).")
    parser.add_argument("--skip-similarity", action="store_true", help="Skip product_similarity table to save storage/time.")
    parser.add_argument("--dry-run", action="store_true", help="Compute and validate without writing to DB.")
    parser.add_argument("--verify-only", action="store_true", help="Only print row counts.")
    parser.add_argument("--update-metadata", action="store_true", help="Update existing hybrid_recommender row in model_metadata.")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    db_url = args.database_url or os.getenv("DATABASE_URL")
    if not db_url:
        logger.error("DATABASE_URL is not set. Export DATABASE_URL or pass --database-url.")
        return 2

    top_recs = max(1, min(args.top_recs, 20))
    top_sim = max(1, min(args.top_sim, 50))

    logger.info("Connecting to %s", redact_database_url(db_url))
    engine = create_pipeline_engine(db_url)
    try:
        if args.verify_only:
            verify_tables(
                engine,
                ["customer_features", "products", "product_popularity", "product_similarity", "recommendations", "model_metadata"],
            )
            return 0

        orders = pd.read_sql("SELECT order_id, customer_id FROM orders", con=engine)
        order_items = pd.read_sql("SELECT order_id, product_id, price FROM order_items", con=engine)
        products = pd.read_sql("SELECT product_id, product_category_name FROM products", con=engine)
        customers = pd.read_sql("SELECT customer_id, customer_unique_id FROM customers", con=engine)
        valid_feature_customers = set(
            pd.read_sql("SELECT customer_unique_id FROM customer_features", con=engine)["customer_unique_id"].tolist()
        )

        if order_items.empty or products.empty:
            logger.error("Source tables are empty. Import Olist data first.")
            return 1
        if not valid_feature_customers:
            logger.error("customer_features is empty. Run scripts/preprocess.py first (FK required for recommendations).")
            return 1

        df = order_items.merge(orders, on="order_id").merge(customers, on="customer_id")
        df = df.merge(products, on="product_id", how="left")
        df["cat_key"] = df["product_category_name"].fillna("unknown")

        # 1. product_popularity
        popularity = (
            df.groupby("product_id", as_index=False)
            .agg(total_purchases=("order_id", "count"), total_revenue=("price", "sum"))
            .sort_values("total_purchases", ascending=False)
        )
        popularity["total_purchases"] = popularity["total_purchases"].astype(int)
        popularity["total_revenue"] = popularity["total_revenue"].astype(float)
        pop_rank_order = popularity["product_id"].tolist()
        pop_score_map: Dict[str, int] = dict(zip(popularity["product_id"], popularity["total_purchases"]))

        # Build category -> popular products list (O(N), replaces 8.6 GB cosine_similarity matrix)
        products_clean = products.copy()
        products_clean["cat_key"] = products_clean["product_category_name"].fillna("unknown")
        products_clean["pop"] = products_clean["product_id"].map(pop_score_map).fillna(0)
        cat_to_sorted_products: Dict[str, List[str]] = (
            products_clean.sort_values("pop", ascending=False)
            .groupby("cat_key")["product_id"]
            .apply(list)
            .to_dict()
        )

        # 2. product_similarity (exact cosine=1.0 peers within same category, top_sim popular peers)
        sim_records = []
        if not args.skip_similarity:
            logger.info("Building memory-safe product_similarity (top_sim=%d)...", top_sim)
            for pid, cat in zip(products_clean["product_id"], products_clean["cat_key"]):
                peers = cat_to_sorted_products.get(cat, [])
                added = 0
                for peer_pid in peers:
                    if peer_pid == pid:
                        continue
                    sim_records.append(
                        {
                            "product_id": pid,
                            "similar_product_id": peer_pid,
                            "similarity_score": 1.0,
                        }
                    )
                    added += 1
                    if added >= top_sim:
                        break
        sim_df = pd.DataFrame(sim_records, columns=["product_id", "similar_product_id", "similarity_score"])

        # 3. recommendations (strictly filtered to valid customer_features FKs!)
        logger.info("Building FK-safe recommendations (top_recs=%d)...", top_recs)
        history = df.groupby("customer_unique_id")["product_id"].apply(set).to_dict()
        cat_counts = (
            df.groupby(["customer_unique_id", "cat_key"])
            .size()
            .reset_index(name="cnt")
            .sort_values(["customer_unique_id", "cnt"], ascending=[True, False])
            .drop_duplicates(subset=["customer_unique_id"], keep="first")
        )
        cat_pref = dict(zip(cat_counts["customer_unique_id"], cat_counts["cat_key"]))

        target_customers = sorted(valid_feature_customers)
        top_global = pop_rank_order[: top_recs + 10]
        rec_rows = []
        for cust in target_customers:
            purchased = history.get(cust, set())
            selected: List[str] = []
            selected_set = set()
            reasons: Dict[str, str] = {}

            pref_cat = cat_pref.get(cust)
            if pref_cat and pref_cat in cat_to_sorted_products:
                for pid in cat_to_sorted_products[pref_cat]:
                    if pid in purchased or pid in selected_set:
                        continue
                    selected.append(pid)
                    selected_set.add(pid)
                    reasons[pid] = "Similar to products you've purchased"
                    if len(selected) >= top_recs:
                        break

            if len(selected) < top_recs:
                for pid in top_global:
                    if pid in purchased or pid in selected_set:
                        continue
                    selected.append(pid)
                    selected_set.add(pid)
                    reasons[pid] = "Trending product"
                    if len(selected) >= top_recs:
                        break

            for rank, pid in enumerate(selected, 1):
                rec_rows.append(
                    {
                        "customer_unique_id": cust,
                        "product_id": pid,
                        "reason": reasons[pid],
                        "rank": rank,
                    }
                )

        rec_df = pd.DataFrame(rec_rows, columns=["customer_unique_id", "product_id", "reason", "rank"])

        logger.info(
            "Prepared product_popularity=%s, product_similarity=%s, recommendations=%s rows.",
            f"{len(popularity):,}",
            f"{len(sim_df):,}",
            f"{len(rec_df):,}",
        )
        if args.dry_run:
            logger.info("DRY RUN complete: no DB writes made.")
            return 0

        safe_insert_df(engine, "product_popularity", popularity, pk_cols=["product_id"], batch_size=args.batch_size)
        if not args.skip_similarity and not sim_df.empty:
            safe_insert_df(
                engine,
                "product_similarity",
                sim_df,
                pk_cols=["product_id", "similar_product_id"],
                batch_size=args.batch_size,
            )
        safe_insert_df(
            engine,
            "recommendations",
            rec_df,
            pk_cols=["customer_unique_id", "product_id"],
            batch_size=args.batch_size,
        )

        metadata = {
            "model_name": "hybrid_recommender",
            "model_version": "1.1",
            "trained_at": datetime.datetime.now().isoformat(),
            "metrics": json.dumps({"customers_covered": len(target_customers), "top_recs": top_recs, "top_sim": 0 if args.skip_similarity else top_sim}),
            "parameters": json.dumps({"model_type": "Hybrid Content/Popularity"}),
            "description": "Memory-safe hybrid content/popularity recommender system.",
        }
        upsert_model_metadata(engine, metadata, overwrite_existing=args.update_metadata)
        verify_tables(engine, ["product_popularity", "product_similarity", "recommendations", "model_metadata"])
        return 0
    except Exception:
        logger.exception("Recommendation build failed (transaction rolled back safely).")
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
