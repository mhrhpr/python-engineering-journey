"""Orchestrate the CSV-to-SQLite pipeline and expose a small command-line entry."""

import argparse
import json
import sqlite3
from pathlib import Path
from uuid import uuid4

from enterprise_data_platform.database import connect, initialize_database
from enterprise_data_platform.extract import read_csv_rows
from enterprise_data_platform.load import (
    save_quality_issues,
    upsert_customers,
    upsert_orders,
    utc_now,
)
from enterprise_data_platform.transform import (
    DataQualityIssue,
    validate_customers,
    validate_orders,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data" / "raw"
DEFAULT_DATABASE = PROJECT_ROOT / "data" / "processed" / "enterprise_warehouse.sqlite"

CUSTOMER_COLUMNS = {
    "customer_id", "customer_name", "segment", "region", "updated_at"
}
ORDER_COLUMNS = {
    "order_id", "customer_id", "order_date", "status",
    "amount", "currency", "updated_at"
}


def run_pipeline(data_dir: Path, database_path: Path) -> dict[str, int | str]:
    """Execute one transactional load and return a compact operational report.

    File/header failures abort before a run is registered. Invalid individual rows
    are recorded and skipped while valid rows continue through the pipeline.
    """
    customer_rows = read_csv_rows(data_dir / "customers.csv", CUSTOMER_COLUMNS)
    order_rows = read_csv_rows(data_dir / "orders.csv", ORDER_COLUMNS)

    customers, customer_issues = validate_customers(customer_rows)
    orders, order_issues = validate_orders(order_rows)
    issues: list[DataQualityIssue] = customer_issues + order_issues

    run_id = str(uuid4())
    connection = connect(database_path)

    try:
        initialize_database(connection)

        # Register the run separately so a later transaction failure remains visible.
        with connection:
            connection.execute(
                """
                INSERT INTO etl_runs (
                    run_id, started_at, status, customers_read, orders_read
                )
                VALUES (?, ?, 'running', ?, ?)
                """,
                (run_id, utc_now(), len(customer_rows), len(order_rows)),
            )

        try:
            with connection:
                customer_upsert_attempts = upsert_customers(
                    connection, customers, run_id
                )

                # Include previously loaded customers as valid references.
                known_customers = {
                    row["customer_id"]
                    for row in connection.execute(
                        "SELECT customer_id FROM dim_customer"
                    ).fetchall()
                }

                accepted_orders = []
                for order in orders:
                    if order.customer_id not in known_customers:
                        issues.append(
                            DataQualityIssue(
                                source_name="orders.csv",
                                source_row_number=order.source_row_number,
                                record_id=order.order_id,
                                field_name="customer_id",
                                issue_code="unknown_customer",
                                message=(
                                    "The referenced customer does not exist in "
                                    "the current warehouse."
                                ),
                            )
                        )
                        continue
                    accepted_orders.append(order)

                order_upsert_attempts = upsert_orders(
                    connection, accepted_orders, run_id
                )
                save_quality_issues(connection, issues, run_id)

                connection.execute(
                    """
                    UPDATE etl_runs
                    SET finished_at = ?,
                        status = 'success',
                        customers_accepted = ?,
                        orders_accepted = ?,
                        rejected_rows = ?
                    WHERE run_id = ?
                    """,
                    (
                        utc_now(),
                        len(customers),
                        len(accepted_orders),
                        len(issues),
                        run_id,
                    ),
                )
        except Exception as error:
            # The data transaction rolls back; retain the failed run for diagnostics.
            with connection:
                connection.execute(
                    """
                    UPDATE etl_runs
                    SET finished_at = ?, status = 'failed', error_message = ?
                    WHERE run_id = ?
                    """,
                    (utc_now(), str(error)[:500], run_id),
                )
            raise

        return {
            "run_id": run_id,
            "status": "success",
            "customers_read": len(customer_rows),
            "orders_read": len(order_rows),
            "customers_accepted": len(customers),
            "orders_accepted": len(accepted_orders),
            "customer_upsert_attempts": customer_upsert_attempts,
            "order_upsert_attempts": order_upsert_attempts,
            "rejected_rows": len(issues),
            "database": str(database_path),
        }
    finally:
        connection.close()


def main() -> int:
    """Parse CLI arguments, run the pipeline, and print JSON metadata."""
    parser = argparse.ArgumentParser(
        description="Load synthetic ERP-style CSV files into a SQLite warehouse."
    )
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    args = parser.parse_args()

    try:
        report = run_pipeline(args.data_dir, args.database)
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(status=1, message=f"Pipeline failed: {error}\n")

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
