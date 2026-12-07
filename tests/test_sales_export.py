import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import pandas as pd

from sales_analysis import clean_sales_data, load_sales_csv
from sales_export import export_sales_results
from sales_metrics import calculate_sales_metrics


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_CSV = PROJECT_ROOT / "data" / "sample_sales.csv"


def read_csv_rows(path: Path) -> list[list[str]]:
    with path.open(encoding="utf-8", newline="") as csv_file:
        return list(csv.reader(csv_file))


class SalesExportTests(unittest.TestCase):
    def test_cli_exports_all_four_sample_reports(self):
        with TemporaryDirectory() as directory:
            output_dir = Path(directory) / "nested" / "reports"
            result = subprocess.run(
                [
                    sys.executable,
                    str(PROJECT_ROOT / "main.py"),
                    str(SAMPLE_CSV),
                    "--output-dir",
                    str(output_dir),
                ],
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                {path.name for path in output_dir.iterdir()},
                {"summary.json", "data_quality.json", "category_revenue.csv", "cleaned_sales.csv"},
            )
            self.assertEqual(
                json.loads((output_dir / "summary.json").read_text(encoding="utf-8")),
                {
                    "total_net_revenue": "91.24",
                    "unique_orders": 3,
                    "valid_sales_lines": 4,
                    "average_order_value": "30.41",
                },
            )
            self.assertEqual(
                json.loads((output_dir / "data_quality.json").read_text(encoding="utf-8")),
                {
                    "input_rows": 4,
                    "kept_rows": 4,
                    "excluded_rows": 0,
                    "missing_by_column": {
                        "line_id": 0, "order_id": 0, "product_category": 0, "line_revenue": 0,
                    },
                    "exact_duplicate_rows": 0,
                    "normalized_duplicate_rows": 0,
                    "conflicting_rows": 0,
                    "conflicting_line_ids": [],
                    "invalid_revenue_rows": 0,
                    "non_finite_revenue_rows": 0,
                    "warning": None,
                },
            )
            self.assertEqual(
                read_csv_rows(output_dir / "category_revenue.csv"),
                [
                    ["product_category", "revenue", "percentage_of_total"],
                    ["Books, Maps & Guides", "8.75", "9.59"],
                    ["Electronics", "49.99", "54.79"],
                    ["Office Supplies", "32.50", "35.62"],
                ],
            )
            self.assertEqual(
                read_csv_rows(output_dir / "cleaned_sales.csv"), read_csv_rows(SAMPLE_CSV)
            )

    def test_empty_sales_export_null_average_and_csv_headers(self):
        sales = load_sales_csv(SAMPLE_CSV).iloc[:0]
        cleaned, report = clean_sales_data(sales)
        metrics = calculate_sales_metrics(cleaned)

        with TemporaryDirectory() as directory:
            output_dir = Path(directory)
            export_sales_results(cleaned, metrics, report, output_dir)

            summary = json.loads((output_dir / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["total_net_revenue"], "0")
            self.assertIsNone(summary["average_order_value"])
            self.assertEqual(
                read_csv_rows(output_dir / "category_revenue.csv"),
                [["product_category", "revenue", "percentage_of_total"]],
            )
            self.assertEqual(read_csv_rows(output_dir / "cleaned_sales.csv"), [list(sales.columns)])

    def test_zero_net_revenue_exports_blank_shares_and_preserves_fractional_cents(self):
        sales = pd.DataFrame(
            [
                ("0001", "0100", "Café", "1.23450", "sale"),
                ("0002", "0101", "Returns", "-1.23450", "refund"),
                ("0003", "0102", "Café", "5.00", "sale"),
                ("0003", "0102", "Café", "6.00", "sale"),
            ],
            columns=["line_id", "order_id", "product_category", "line_revenue", "notes"],
        )
        cleaned, report = clean_sales_data(sales)
        metrics = calculate_sales_metrics(cleaned)
        original = cleaned.copy()

        with TemporaryDirectory() as directory:
            output_dir = Path(directory)
            export_sales_results(cleaned, metrics, report, output_dir)

            summary = json.loads((output_dir / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["total_net_revenue"], "0.00000")
            self.assertEqual(summary["average_order_value"], "0.00")
            self.assertEqual(
                read_csv_rows(output_dir / "category_revenue.csv"),
                [
                    ["product_category", "revenue", "percentage_of_total"],
                    ["Café", "1.23450", ""],
                    ["Returns", "-1.23450", ""],
                ],
            )
            self.assertEqual(
                read_csv_rows(output_dir / "cleaned_sales.csv"),
                [
                    list(sales.columns),
                    ["0001", "0100", "Café", "1.23450", "sale"],
                    ["0002", "0101", "Returns", "-1.23450", "refund"],
                ],
            )
            quality = json.loads((output_dir / "data_quality.json").read_text(encoding="utf-8"))
            self.assertEqual(quality["conflicting_line_ids"], ["0003"])
            self.assertEqual(quality["excluded_rows"], 2)
            self.assertIn("may be incomplete", quality["warning"])

        pd.testing.assert_frame_equal(cleaned, original)
