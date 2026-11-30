"""Integration tests for the first enterprise data-pipeline vertical slice."""

import csv
import tempfile
import unittest
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from enterprise_data_platform.database import connect
from enterprise_data_platform.pipeline import run_pipeline


class EnterprisePipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.data_dir = self.root / "raw"
        self.data_dir.mkdir()
        self.database_path = self.root / "warehouse.sqlite"

        self._write_csv(
            "customers.csv",
            ["customer_id", "customer_name", "segment", "region", "updated_at"],
            [
                ["C-1", "Customer One", "Distributor", "Berlin", "2026-10-01T08:00:00Z"],
                ["C-2", "Customer Two", "Healthcare", "Hamburg", "2026-10-01T09:00:00Z"],
            ],
        )
        self._write_csv(
            "orders.csv",
            [
                "order_id", "customer_id", "order_date", "status",
                "amount", "currency", "updated_at",
            ],
            [
                ["O-1", "C-1", "2026-10-02", "completed", "100.25", "EUR", "2026-10-02T08:00:00Z"],
                ["O-2", "C-2", "2026-10-03", "pending", "0.00", "EUR", "2026-10-03T08:00:00Z"],
                ["O-3", "C-404", "2026-10-03", "pending", "15.00", "EUR", "2026-10-03T09:00:00Z"],
                ["O-4", "C-1", "2026-10-04", "unknown", "20.00", "EUR", "2026-10-04T08:00:00Z"],
            ],
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _write_csv(
        self, name: str, headers: list[str], rows: list[list[str]]
    ) -> None:
        """Write deterministic CSV fixtures for each test."""
        with (self.data_dir / name).open(
            "w", encoding="utf-8", newline=""
        ) as file:
            writer = csv.writer(file)
            writer.writerow(headers)
            writer.writerows(rows)

    def test_pipeline_loads_valid_rows_and_records_rejections(self) -> None:
        report = run_pipeline(self.data_dir, self.database_path)

        self.assertEqual(report["status"], "success")
        self.assertEqual(report["customers_accepted"], 2)
        self.assertEqual(report["orders_accepted"], 2)
        self.assertEqual(report["rejected_rows"], 2)

        connection = connect(self.database_path)
        try:
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM dim_customer").fetchone()[0],
                2,
            )
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM fact_order").fetchone()[0],
                2,
            )
            amount = connection.execute(
                "SELECT amount_cents FROM fact_order WHERE order_id = 'O-1'"
            ).fetchone()[0]
            self.assertEqual(amount, 10025)

            issue_count = connection.execute(
                "SELECT COUNT(*) FROM data_quality_issues"
            ).fetchone()[0]
            self.assertEqual(issue_count, 2)
        finally:
            connection.close()

    def test_repeated_run_is_idempotent(self) -> None:
        run_pipeline(self.data_dir, self.database_path)
        run_pipeline(self.data_dir, self.database_path)

        connection = connect(self.database_path)
        try:
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM dim_customer").fetchone()[0],
                2,
            )
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM fact_order").fetchone()[0],
                2,
            )
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM etl_runs").fetchone()[0],
                2,
            )
        finally:
            connection.close()

    def test_only_newer_source_versions_update_existing_orders(self) -> None:
        run_pipeline(self.data_dir, self.database_path)

        # O-1 is newer and should update; O-2 is older and must not overwrite
        # the already stored source version, even though its amount is different.
        self._write_csv(
            "orders.csv",
            [
                "order_id", "customer_id", "order_date", "status",
                "amount", "currency", "updated_at",
            ],
            [
                ["O-1", "C-1", "2026-10-02", "completed", "150.00", "EUR", "2026-10-04T08:00:00Z"],
                ["O-2", "C-2", "2026-10-03", "pending", "999.00", "EUR", "2026-09-01T08:00:00Z"],
            ],
        )
        run_pipeline(self.data_dir, self.database_path)

        connection = connect(self.database_path)
        try:
            amounts = {
                row["order_id"]: row["amount_cents"]
                for row in connection.execute(
                    "SELECT order_id, amount_cents FROM fact_order"
                )
            }
            self.assertEqual(amounts["O-1"], 15000)
            self.assertEqual(amounts["O-2"], 0)
        finally:
            connection.close()

    def test_quality_issues_keep_original_source_line_numbers(self) -> None:
        run_pipeline(self.data_dir, self.database_path)

        connection = connect(self.database_path)
        try:
            issue_rows = connection.execute(
                """
                SELECT record_id, source_row_number
                FROM data_quality_issues
                ORDER BY record_id
                """
            ).fetchall()
            self.assertEqual(
                [(row["record_id"], row["source_row_number"]) for row in issue_rows],
                [("O-3", 4), ("O-4", 5)],
            )
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
