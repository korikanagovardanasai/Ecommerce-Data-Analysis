"""Train K-Means customer segmentation and safely persist results to PostgreSQL/SQLite."""

from __future__ import annotations

import argparse
import datetime
import json
import logging
import os
import sys
from pathlib import Path
from typing import Optional, Sequence

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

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


def load_features(engine) -> pd.DataFrame:
    logger.info("Loading customer_features from database...")
    return pd.read_sql("SELECT * FROM customer_features", con=engine)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train K-Means segmentation and safely populate customer_segments.")
    parser.add_argument("--database-url", type=str, default=None, help="Target SQLAlchemy URL (or set DATABASE_URL).")
    parser.add_argument("--batch-size", type=int, default=1000, help="Rows per INSERT batch (default: 1000).")
    parser.add_argument("--dry-run", action="store_true", help="Train and validate without writing to DB.")
    parser.add_argument("--verify-only", action="store_true", help="Only print row counts.")
    parser.add_argument("--save-plots", action="store_true", help="Save elbow plot to reports/segmentation_elbow.png.")
    parser.add_argument("--save-models", action="store_true", help="Save kmeans_model.pkl and scaler.pkl to models/segmentation/.")
    parser.add_argument("--update-metadata", action="store_true", help="Update existing kmeans_segmentation row in model_metadata.")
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
            verify_tables(engine, ["customer_features", "customer_segments", "model_metadata"])
            return 0

        df = load_features(engine)
        if df.empty:
            logger.error("customer_features is empty. Run scripts/preprocess.py first.")
            return 1
        if len(df) < 4:
            logger.error("Need at least 4 customer_features rows for segmentation (found %d).", len(df))
            return 1

        feature_cols = [
            "recency",
            "frequency",
            "monetary",
            "average_order_value",
            "average_review_score",
            "average_delivery_time",
        ]
        df_features = pd.DataFrame(index=df.index)
        for col in feature_cols:
            if col in df.columns:
                vals = pd.to_numeric(df[col], errors="coerce")
                med = vals.median()
                df_features[col] = vals.fillna(0.0 if pd.isna(med) else med)
            else:
                df_features[col] = 0.0

        for col in ("monetary", "average_order_value"):
            df_features[col] = np.log1p(df_features[col].clip(lower=0))

        for col in feature_cols:
            q_low = df_features[col].quantile(0.01)
            q_hi = df_features[col].quantile(0.99)
            df_features[col] = df_features[col].clip(q_low, q_hi)

        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(df_features)

        max_k = min(10, len(df) - 1)
        k_range = list(range(2, max_k + 1))
        inertias = []
        sil_scores = []
        sample_size = min(10000, len(X_scaled))

        for k in k_range:
            km = KMeans(n_clusters=k, random_state=42, n_init=10)
            km.fit(X_scaled)
            inertias.append(float(km.inertia_))
            if len(set(km.labels_)) > 1:
                score = float(silhouette_score(X_scaled, km.labels_, sample_size=sample_size, random_state=42))
            else:
                score = 0.0
            sil_scores.append(score)

        best_idx = int(np.argmax(sil_scores))
        best_k = k_range[best_idx]
        if best_k < 3 and max_k >= 4:
            best_k = 4
            best_idx = k_range.index(best_k)
        best_sil = float(sil_scores[best_idx])
        logger.info("Selected best_k=%d (silhouette_score=%.4f)", best_k, best_sil)

        final_kmeans = KMeans(n_clusters=best_k, random_state=42, n_init=10)
        df = df.copy()
        df["segment_id"] = final_kmeans.fit_predict(X_scaled).astype(int)

        centroids = scaler.inverse_transform(final_kmeans.cluster_centers_)
        centroid_df = pd.DataFrame(centroids, columns=feature_cols)
        overall_means = df_features.mean()

        def get_label(row) -> str:
            if row["recency"] < overall_means["recency"] and row["frequency"] > overall_means["frequency"] and row["monetary"] > overall_means["monetary"]:
                return "High-Value Loyal"
            if row["recency"] > overall_means["recency"] and row["frequency"] < overall_means["frequency"]:
                return "Inactive"
            if row["recency"] < overall_means["recency"] and row["frequency"] <= overall_means["frequency"]:
                return "New Customers"
            if row["recency"] > overall_means["recency"] and row["frequency"] > overall_means["frequency"]:
                return "At-Risk"
            return "Regular Customers"

        labels_map = {int(i): get_label(row) for i, row in centroid_df.iterrows()}
        # Matches ORM column name 'segment_label' (old script wrote 'segment_name')
        df["segment_label"] = df["segment_id"].map(labels_map).astype(str)

        segment_df = df[["customer_unique_id", "segment_id", "segment_label", "recency", "frequency", "monetary"]].copy()
        segment_df["recency"] = pd.to_numeric(segment_df["recency"], errors="coerce").fillna(0.0).astype(float)
        segment_df["frequency"] = pd.to_numeric(segment_df["frequency"], errors="coerce").fillna(0.0).astype(float)
        segment_df["monetary"] = pd.to_numeric(segment_df["monetary"], errors="coerce").fillna(0.0).astype(float)

        if args.save_plots:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt

            reports_dir = BASE_DIR / "reports"
            reports_dir.mkdir(parents=True, exist_ok=True)
            fig, ax1 = plt.subplots(figsize=(10, 5))
            ax1.plot(k_range, inertias, "bo-")
            ax1.set_xlabel("k")
            ax1.set_ylabel("Inertia", color="b")
            ax2 = ax1.twinx()
            ax2.plot(k_range, sil_scores, "rs-")
            ax2.set_ylabel("Silhouette Score", color="r")
            plt.title("Elbow Method and Silhouette Score")
            plt.savefig(reports_dir / "segmentation_elbow.png")
            plt.close()

        if args.save_models and not args.dry_run:
            models_dir = BASE_DIR / "models" / "segmentation"
            models_dir.mkdir(parents=True, exist_ok=True)
            joblib.dump(final_kmeans, models_dir / "kmeans_model.pkl")
            joblib.dump(scaler, models_dir / "scaler.pkl")
            logger.info("Saved segmentation models to %s", models_dir)

        metadata = {
            "model_name": "kmeans_segmentation",
            "model_version": "1.0",
            "trained_at": datetime.datetime.now().isoformat(),
            "metrics": json.dumps({"best_k": best_k, "silhouette_score": round(best_sil, 4)}),
            "parameters": json.dumps({"model_type": "KMeans", "features": feature_cols, "n_clusters": best_k}),
            "description": "Segments customers using RFM and KMeans.",
        }

        logger.info("Prepared %s customer_segments rows.", f"{len(segment_df):,}")
        if args.dry_run:
            logger.info("DRY RUN complete: no DB writes made.")
            return 0

        safe_insert_df(
            engine,
            "customer_segments",
            segment_df,
            pk_cols=["customer_unique_id"],
            batch_size=args.batch_size,
        )
        upsert_model_metadata(engine, metadata, overwrite_existing=args.update_metadata)
        verify_tables(engine, ["customer_segments", "model_metadata"])
        return 0
    except Exception:
        logger.exception("Segmentation training failed (transaction rolled back safely).")
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
