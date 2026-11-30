"""SQLite connection management and the Phase 1 warehouse schema."""

import sqlite3
from pathlib import Path

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS etl_runs (
    run_id TEXT PRIMARY KEY,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL CHECK (status IN ('running', 'success', 'failed')),
    customers_read INTEGER NOT NULL DEFAULT 0,
    orders_read INTEGER NOT NULL DEFAULT 0,
    customers_accepted INTEGER NOT NULL DEFAULT 0,
    orders_accepted INTEGER NOT NULL DEFAULT 0,
    rejected_rows INTEGER NOT NULL DEFAULT 0,
    error_message TEXT
);

CREATE TABLE IF NOT EXISTS dim_customer (
    customer_id TEXT PRIMARY KEY,
    customer_name TEXT NOT NULL,
    segment TEXT NOT NULL,
    region TEXT NOT NULL,
    source_updated_at TEXT NOT NULL,
    last_loaded_run_id TEXT NOT NULL REFERENCES etl_runs(run_id)
);

CREATE TABLE IF NOT EXISTS fact_order (
    order_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES dim_customer(customer_id),
    order_date TEXT NOT NULL,
    status TEXT NOT NULL CHECK (
        status IN ('pending', 'completed', 'cancelled', 'returned')
    ),
    amount_cents INTEGER NOT NULL CHECK (amount_cents >= 0),
    currency TEXT NOT NULL CHECK (currency = 'EUR'),
    source_updated_at TEXT NOT NULL,
    last_loaded_run_id TEXT NOT NULL REFERENCES etl_runs(run_id)
);

CREATE TABLE IF NOT EXISTS data_quality_issues (
    issue_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL REFERENCES etl_runs(run_id),
    source_name TEXT NOT NULL,
    source_row_number INTEGER NOT NULL,
    record_id TEXT,
    field_name TEXT NOT NULL,
    issue_code TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_fact_order_customer
    ON fact_order(customer_id);
CREATE INDEX IF NOT EXISTS idx_fact_order_date
    ON fact_order(order_date);
"""


def connect(database_path: Path) -> sqlite3.Connection:
    """Open SQLite with foreign-key enforcement and a bounded lock wait."""
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")
    return connection


def initialize_database(connection: sqlite3.Connection) -> None:
    """Create missing warehouse tables and indexes without deleting data."""
    connection.executescript(SCHEMA_SQL)
