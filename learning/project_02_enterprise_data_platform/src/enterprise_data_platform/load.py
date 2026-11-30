"""Load validated records into SQLite using idempotent upsert statements."""

import sqlite3
from datetime import datetime, timezone

from enterprise_data_platform.transform import Customer, DataQualityIssue, Order


def utc_now() -> str:
    """Return a timezone-aware UTC timestamp for operational metadata."""
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace(
        "+00:00", "Z"
    )


def upsert_customers(
    connection: sqlite3.Connection,
    customers: list[Customer],
    run_id: str,
) -> int:
    """Insert new customers or update them only when the source row is newer."""
    if not customers:
        return 0

    connection.executemany(
        """
        INSERT INTO dim_customer (
            customer_id, customer_name, segment, region,
            source_updated_at, last_loaded_run_id
        )
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(customer_id) DO UPDATE SET
            customer_name = excluded.customer_name,
            segment = excluded.segment,
            region = excluded.region,
            source_updated_at = excluded.source_updated_at,
            last_loaded_run_id = excluded.last_loaded_run_id
        WHERE excluded.source_updated_at > dim_customer.source_updated_at
        """,
        [
            (
                item.customer_id,
                item.customer_name,
                item.segment,
                item.region,
                item.source_updated_at,
                run_id,
            )
            for item in customers
        ],
    )
    return len(customers)


def upsert_orders(
    connection: sqlite3.Connection,
    orders: list[Order],
    run_id: str,
) -> int:
    """Insert or update orders, protecting newer target rows from stale extracts."""
    if not orders:
        return 0

    connection.executemany(
        """
        INSERT INTO fact_order (
            order_id, customer_id, order_date, status,
            amount_cents, currency, source_updated_at, last_loaded_run_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(order_id) DO UPDATE SET
            customer_id = excluded.customer_id,
            order_date = excluded.order_date,
            status = excluded.status,
            amount_cents = excluded.amount_cents,
            currency = excluded.currency,
            source_updated_at = excluded.source_updated_at,
            last_loaded_run_id = excluded.last_loaded_run_id
        WHERE excluded.source_updated_at > fact_order.source_updated_at
        """,
        [
            (
                item.order_id,
                item.customer_id,
                item.order_date,
                item.status,
                item.amount_cents,
                item.currency,
                item.source_updated_at,
                run_id,
            )
            for item in orders
        ],
    )
    return len(orders)


def save_quality_issues(
    connection: sqlite3.Connection,
    issues: list[DataQualityIssue],
    run_id: str,
) -> None:
    """Persist row-level validation issues so rejected data is traceable."""
    if not issues:
        return

    connection.executemany(
        """
        INSERT INTO data_quality_issues (
            run_id, source_name, source_row_number, record_id,
            field_name, issue_code, message, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                run_id,
                issue.source_name,
                issue.source_row_number,
                issue.record_id,
                issue.field_name,
                issue.issue_code,
                issue.message,
                utc_now(),
            )
            for issue in issues
        ],
    )
