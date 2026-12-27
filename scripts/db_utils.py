"""Shared non-destructive, PostgreSQL- and SQLite-safe helpers for ML/data pipeline scripts."""

from __future__ import annotations

import logging
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence
from urllib.parse import urlsplit, urlunsplit

import pandas as pd
from sqlalchemy import MetaData, Table, create_engine, func, inspect, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.engine import Engine

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR / "backend") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "backend"))

from app.database import Base  # noqa: E402
import app.models  # noqa: F401,E402 - register all ORM tables and FKs

logger = logging.getLogger(__name__)


def normalize_database_url(url: str) -> str:
    clean = url.strip()
    if clean.startswith("postgres://"):
        clean = clean.replace("postgres://", "postgresql://", 1)
    return clean


def redact_database_url(url: str) -> str:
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


def create_pipeline_engine(database_url: str) -> Engine:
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


def normalize_records(df: pd.DataFrame) -> List[Dict[str, Any]]:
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


def verify_tables(engine: Engine, table_names: Sequence[str]) -> Dict[str, int]:
    """Read-only check of table presence and row counts."""
    inspector = inspect(engine)
    existing = set(inspector.get_table_names())
    counts: Dict[str, int] = {}
    with engine.connect() as conn:
        for name in table_names:
            if name not in existing:
                logger.info("  %-24s MISSING TABLE", name)
                counts[name] = -1
                continue
            tbl = Table(name, MetaData(), autoload_with=engine)
            cnt = int(conn.execute(select(func.count()).select_from(tbl)).scalar() or 0)
            counts[name] = cnt
            logger.info("  %-24s %10s rows", name, f"{cnt:,}")
    return counts


def safe_insert_df(
    engine: Engine,
    table_name: str,
    df: pd.DataFrame,
    pk_cols: Sequence[str],
    batch_size: int = 1000,
) -> Dict[str, int]:
    """Non-destructive batched INSERT ... ON CONFLICT DO NOTHING in a single transaction."""
    if batch_size < 1:
        raise ValueError("batch_size must be >= 1")

    dialect_name = engine.dialect.name
    if dialect_name not in ("postgresql", "sqlite"):
        raise RuntimeError(f"Unsupported database dialect: {dialect_name}")

    Base.metadata.create_all(bind=engine)
    orm_table = Base.metadata.tables[table_name]

    expected_cols = set(orm_table.columns.keys())
    actual_cols = set(df.columns.tolist())
    missing = sorted(expected_cols - actual_cols)
    extra = sorted(actual_cols - expected_cols)
    if missing or extra:
        raise ValueError(
            f"Column mismatch for '{table_name}': missing={missing}, extra={extra}"
        )

    clean_df = df[list(orm_table.columns.keys())].drop_duplicates(subset=list(pk_cols), keep="first")
    records = normalize_records(clean_df)
    total = len(records)
    if total == 0:
        logger.info("No records to insert into %s.", table_name)
        return {"source": 0, "inserted": 0, "skipped": 0, "final_count": 0}

    insert_fn = pg_insert if dialect_name == "postgresql" else sqlite_insert
    pk_list = list(pk_cols)
    t0 = time.monotonic()

    logger.info("Inserting into %-22s (%s rows, batch_size=%d)...", table_name, f"{total:,}", batch_size)
    with engine.begin() as conn:
        before_count = int(conn.execute(select(func.count()).select_from(orm_table)).scalar() or 0)
        for start in range(0, total, batch_size):
            batch = records[start : start + batch_size]
            stmt = insert_fn(orm_table).values(batch).on_conflict_do_nothing(index_elements=pk_list)
            conn.execute(stmt)
            done = min(start + batch_size, total)
            if done == total or done % (batch_size * 10) == 0:
                logger.info("  %s: %s / %s (%.1f%%)", table_name, f"{done:,}", f"{total:,}", done / total * 100)
        after_count = int(conn.execute(select(func.count()).select_from(orm_table)).scalar() or 0)

    inserted = max(0, after_count - before_count)
    skipped = max(0, total - inserted)
    elapsed = time.monotonic() - t0
    logger.info(
        "Done %-22s: inserted=%s, skipped_existing=%s, total_in_db=%s (%.1fs)",
        table_name,
        f"{inserted:,}",
        f"{skipped:,}",
        f"{after_count:,}",
        elapsed,
    )
    return {
        "source": total,
        "inserted": inserted,
        "skipped": skipped,
        "final_count": after_count,
    }


def upsert_model_metadata(engine: Engine, metadata: Dict[str, Any], overwrite_existing: bool = False) -> bool:
    """Safely insert (or optionally update) a row in model_metadata without duplicates."""
    dialect_name = engine.dialect.name
    if dialect_name not in ("postgresql", "sqlite"):
        raise RuntimeError(f"Unsupported database dialect: {dialect_name}")

    Base.metadata.create_all(bind=engine)
    orm_table = Base.metadata.tables["model_metadata"]
    insert_fn = pg_insert if dialect_name == "postgresql" else sqlite_insert

    with engine.begin() as conn:
        stmt = insert_fn(orm_table).values(metadata)
        if overwrite_existing:
            update_cols = {k: v for k, v in metadata.items() if k != "model_name"}
            stmt = stmt.on_conflict_do_update(index_elements=["model_name"], set_=update_cols)
        else:
            stmt = stmt.on_conflict_do_nothing(index_elements=["model_name"])
        result = conn.execute(stmt)
    return bool(result.rowcount and result.rowcount > 0)
