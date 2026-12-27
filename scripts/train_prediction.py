"""Train repeat-purchase prediction model and safely persist results to PostgreSQL/SQLite."""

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
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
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


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train repeat-purchase model and safely populate customer_predictions.")
    parser.add_argument("--database-url", type=str, default=None, help="Target SQLAlchemy URL (or set DATABASE_URL).")
    parser.add_argument("--batch-size", type=int, default=1000, help="Rows per INSERT batch (default: 1000).")
    parser.add_argument("--dry-run", action="store_true", help="Train and validate without writing to DB.")
    parser.add_argument("--verify-only", action="store_true", help="Only print row counts.")
    parser.add_argument("--save-models", action="store_true", help="Save prediction_model.pkl and scaler.pkl to models/prediction/.")
    parser.add_argument("--save-plots", action="store_true", help="Save confusion matrix and feature importance plots.")
    parser.add_argument("--update-metadata", action="store_true", help="Update existing repeat_purchase_prediction row in model_metadata.")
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
            verify_tables(engine, ["customer_features", "customer_predictions", "model_metadata"])
            return 0

        df = pd.read_sql("SELECT * FROM customer_features", con=engine)
        if df.empty:
            logger.error("customer_features is empty. Run scripts/preprocess.py first.")
            return 1

        df = df.copy()
        df["is_repeat"] = (pd.to_numeric(df["frequency"], errors="coerce").fillna(0) >= 2).astype(int)
        if df["is_repeat"].nunique() < 2:
            logger.error("Target 'is_repeat' has only one class; need both repeat and single-order customers to train.")
            return 1

        feature_cols = [
            "monetary",
            "average_order_value",
            "average_items_per_order",
            "average_freight_cost",
            "average_review_score",
            "average_delivery_time",
            "cancelled_order_count",
            "recency",
        ]
        X = pd.DataFrame(index=df.index)
        for col in feature_cols:
            vals = pd.to_numeric(df[col], errors="coerce") if col in df.columns else pd.Series(0.0, index=df.index)
            med = vals.median()
            X[col] = vals.fillna(0.0 if pd.isna(med) else med)
        y = df["is_repeat"]

        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)

        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y, test_size=0.2, stratify=y, random_state=42
        )

        lr = LogisticRegression(random_state=42, max_iter=500)
        lr.fit(X_train, y_train)
        lr_preds = lr.predict(X_test)
        lr_probs = lr.predict_proba(X_test)[:, 1]
        lr_score = f1_score(y_test, lr_preds, zero_division=0) + roc_auc_score(y_test, lr_probs)

        rf = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
        rf.fit(X_train, y_train)
        rf_preds = rf.predict(X_test)
        rf_probs = rf.predict_proba(X_test)[:, 1]
        rf_score = f1_score(y_test, rf_preds, zero_division=0) + roc_auc_score(y_test, rf_probs)

        if rf_score >= lr_score:
            best_model, best_name, preds, probs = rf, "RandomForest", rf_preds, rf_probs
            importances = rf.feature_importances_
        else:
            best_model, best_name, preds, probs = lr, "LogisticRegression", lr_preds, lr_probs
            coef_abs = np.abs(lr.coef_[0])
            importances = coef_abs / coef_abs.sum() if coef_abs.sum() > 0 else coef_abs

        acc = float(accuracy_score(y_test, preds))
        prec = float(precision_score(y_test, preds, zero_division=0))
        rec = float(recall_score(y_test, preds, zero_division=0))
        f1 = float(f1_score(y_test, preds, zero_division=0))
        auc = float(roc_auc_score(y_test, probs))
        cm = confusion_matrix(y_test, preds, labels=[0, 1]).tolist()
        feat_importance = [
            {"name": col, "value": round(float(val), 4)}
            for col, val in sorted(zip(feature_cols, importances), key=lambda x: x[1], reverse=True)
        ]

        logger.info("Selected %s | acc=%.4f prec=%.4f rec=%.4f f1=%.4f auc=%.4f", best_name, acc, prec, rec, f1, auc)

        if args.save_models and not args.dry_run:
            models_dir = BASE_DIR / "models" / "prediction"
            models_dir.mkdir(parents=True, exist_ok=True)
            joblib.dump(best_model, models_dir / "prediction_model.pkl")
            joblib.dump(scaler, models_dir / "scaler.pkl")
            logger.info("Saved prediction models to %s", models_dir)

        if args.save_plots and not args.dry_run:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            import seaborn as sns

            reports_dir = BASE_DIR / "reports"
            reports_dir.mkdir(parents=True, exist_ok=True)
            plt.figure(figsize=(6, 5))
            sns.heatmap(cm, annot=True, fmt="d", cmap="Blues")
            plt.title("Confusion Matrix")
            plt.ylabel("Actual")
            plt.xlabel("Predicted")
            plt.savefig(reports_dir / "confusion_matrix.png")
            plt.close()

        df["prediction"] = best_model.predict(X_scaled).astype(int)
        df["probability"] = best_model.predict_proba(X_scaled)[:, 1].astype(float)
        pred_df = df[["customer_unique_id", "prediction", "probability"]].copy()

        metadata = {
            "model_name": "repeat_purchase_prediction",
            "model_version": "1.0",
            "trained_at": datetime.datetime.now().isoformat(),
            "metrics": json.dumps(
                {
                    "accuracy": round(acc, 4),
                    "precision": round(prec, 4),
                    "recall": round(rec, 4),
                    "f1_score": round(f1, 4),
                    "roc_auc": round(auc, 4),
                    "confusion_matrix": cm,
                    "feature_importance": feat_importance,
                }
            ),
            "parameters": json.dumps({"model_type": best_name, "features": feature_cols}),
            "description": "Predicts whether a customer will make a repeat purchase.",
        }

        logger.info("Prepared %s customer_predictions rows.", f"{len(pred_df):,}")
        if args.dry_run:
            logger.info("DRY RUN complete: no DB writes made.")
            return 0

        safe_insert_df(
            engine,
            "customer_predictions",
            pred_df,
            pk_cols=["customer_unique_id"],
            batch_size=args.batch_size,
        )
        upsert_model_metadata(engine, metadata, overwrite_existing=args.update_metadata)
        verify_tables(engine, ["customer_predictions", "model_metadata"])
        return 0
    except Exception:
        logger.exception("Prediction training failed (transaction rolled back safely).")
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
