from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import pandas as pd

from sales_analysis import load_sales_csv


class LoadSalesCsvTests(unittest.TestCase):
    def test_loads_sample_csv(self):
        sample_csv = Path(__file__).resolve().parents[1] / "data" / "sample_sales.csv"

        sales = load_sales_csv(sample_csv)

        self.assertIsInstance(sales, pd.DataFrame)
        self.assertEqual(
            list(sales.columns), ["line_id", "order_id", "product_category", "line_revenue"]
        )
        self.assertEqual(sales["line_id"].tolist(), ["0001", "0002", "0003", "0004"])
        self.assertEqual(sales["order_id"].tolist(), ["0100", "0100", "0101", "0102"])
        self.assertEqual(sales.loc[2, "product_category"], "Books, Maps & Guides")
        self.assertEqual(sales.loc[0, "line_revenue"], "12.50")

    def test_reports_missing_required_headers(self):
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "missing_headers.csv"
            csv_path.write_text("order_id,product_category\n0100,Office Supplies\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "Missing required columns: line_id, line_revenue"):
                load_sales_csv(csv_path)

    def test_preserves_revenue_text_and_accepts_extra_columns(self):
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "sales.csv"
            csv_path.write_text(
                "line_revenue,product_category,order_id,line_id,notes\n"
                "123456789012345678.90,Electronics,0100,0001,NA\n"
                ",Electronics,0100,0002,\n",
                encoding="utf-8",
            )

            sales = load_sales_csv(csv_path)

        self.assertEqual(sales["line_revenue"].tolist(), ["123456789012345678.90", ""])
        self.assertEqual(sales["notes"].tolist(), ["NA", ""])

    def test_reports_a_missing_file(self):
        with TemporaryDirectory() as directory:
            with self.assertRaises(FileNotFoundError):
                load_sales_csv(Path(directory) / "missing.csv")
