"""Compute review sentiment safely from the 'reviews' table (non-destructive, idempotent)."""

from __future__ import annotations

import argparse
import logging
import os
import re
import sys
from pathlib import Path
from typing import Optional, Sequence

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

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


def clean_text(text_str) -> str:
    if not isinstance(text_str, str):
        return ""
    text_str = text_str.lower()
    text_str = re.sub(r"[^\w\s]", "", text_str)
    text_str = re.sub(r"\s+", " ", text_str).strip()
    return text_str


def get_sentiment(score) -> str:
    if score >= 4:
        return "positive"
    if score == 3:
        return "neutral"
    return "negative"


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Safely populate review_sentiments from reviews.")
    parser.add_argument("--database-url", type=str, default=None, help="Target SQLAlchemy URL (or set DATABASE_URL).")
    parser.add_argument("--batch-size", type=int, default=1000, help="Rows per INSERT batch (default: 1000).")
    parser.add_argument("--dry-run", action="store_true", help="Compute sentiments without writing to DB.")
    parser.add_argument("--verify-only", action="store_true", help="Only print row counts.")
    parser.add_argument("--save-report", action="store_true", help="Save reports/review_terms.csv locally.")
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
            verify_tables(engine, ["reviews", "review_sentiments"])
            return 0

        query = (
            "SELECT review_id, review_score, review_comment_message "
            "FROM reviews "
            "WHERE review_comment_message IS NOT NULL AND review_comment_message != ''"
        )
        df = pd.read_sql(query, con=engine)
        if df.empty:
            logger.warning("No reviews with text found.")
            return 0

        df["cleaned_text"] = df["review_comment_message"].apply(clean_text)
        df = df[df["cleaned_text"] != ""].copy()
        df["sentiment"] = df["review_score"].fillna(0).apply(get_sentiment)

        # ReviewSentiment PK is review_id (reviews has composite PK review_id + order_id)
        res_df = df[["review_id", "sentiment"]].drop_duplicates(subset=["review_id"], keep="first")

        if args.save_report:
            reports_dir = BASE_DIR / "reports"
            reports_dir.mkdir(parents=True, exist_ok=True)
            top_terms = []
            for label in ("positive", "negative"):
                subset = df[df["sentiment"] == label]["cleaned_text"]
                if len(subset) == 0:
                    continue
                vectorizer = TfidfVectorizer(max_features=100)
                X = vectorizer.fit_transform(subset)
                scores = zip(vectorizer.get_feature_names_out(), np.asarray(X.sum(axis=0)).ravel())
                for term, score in sorted(scores, key=lambda x: x[1], reverse=True)[:20]:
                    top_terms.append({"term": term, "sentiment": label, "score": float(score)})
            if top_terms:
                pd.DataFrame(top_terms).to_csv(reports_dir / "review_terms.csv", index=False)

        logger.info("Prepared %s unique review_sentiments rows.", f"{len(res_df):,}")
        if args.dry_run:
            logger.info("DRY RUN complete: no DB writes made.")
            return 0

        safe_insert_df(engine, "review_sentiments", res_df, pk_cols=["review_id"], batch_size=args.batch_size)
        verify_tables(engine, ["review_sentiments"])
        return 0
    except Exception:
        logger.exception("NLP sentiment pipeline failed.")
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
