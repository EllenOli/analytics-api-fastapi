"""Database engine factory.

Defaults to a local SQLite file so the project runs with zero setup, but
switches to PostgreSQL automatically when the DB_* environment variables are
present (the same pattern used in production deployments).
"""
from __future__ import annotations

import os
from typing import Any, Dict, List

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, URL


def make_engine() -> Engine:
    host = os.getenv("DB_HOST")
    if host:
        return create_engine(
            URL.create(
                drivername="postgresql+psycopg2",
                username=os.getenv("DB_USERNAME"),
                password=os.getenv("DB_PASSWORD"),
                host=host,
                port=int(os.getenv("DB_PORT", "5432")),
                database=os.getenv("DB_DATABASE"),
            ),
            pool_pre_ping=True,
        )
    # Local fallback: SQLite file seeded with synthetic data.
    db_path = os.getenv("SQLITE_PATH", "analytics.db")
    return create_engine(f"sqlite:///{db_path}")


def fetch(engine: Engine, sql: str, params: Dict[str, Any]) -> List[Dict[str, Any]]:
    with engine.connect() as conn:
        rows = conn.execute(text(sql), params).mappings().all()
        return [dict(r) for r in rows]
