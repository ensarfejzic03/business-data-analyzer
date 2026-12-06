from decimal import Decimal
from pathlib import Path
import unittest

import pandas as pd

from sales_analysis import clean_sales_data, load_sales_csv


COLUMNS = ["line_id", "order_id", "product_category", "line_revenue"]


class CleanSalesDataTests(unittest.TestCase):
    def test_cleans_the_sample_and_allows_shared_order_ids(self):
        sample_csv = Path(__file__).resolve().parents[1] / "data" / "sample_sales.csv"

        cleaned, report = clean_sales_data(load_sales_csv(sample_csv))

        self.assertEqual(cleaned["order_id"].tolist(), ["0100", "0100", "0101", "0102"])
        self.assertEqual((report.input_rows, report.kept_rows, report.excluded_rows), (4, 4, 0))
        self.assertIsNone(report.warning)

    def test_counts_missing_values_in_each_required_column(self):
        sales = pd.DataFrame(
            [
                (" \t", "100", "Books", "1.00"),
                ("002", "", "Books", "2.00"),
                ("003", "100", pd.NA, "3.00"),
                ("004", "100", "Books", "  "),
                ("005", "100", "Books", None),
            ],
            columns=COLUMNS,
        )

        cleaned, report = clean_sales_data(sales)

        self.assertTrue(cleaned.empty)
        self.assertEqual(list(cleaned.columns), COLUMNS)
        self.assertEqual(report.missing_by_column, dict(zip(COLUMNS, [1, 1, 1, 2])))
        self.assertEqual(report.invalid_revenue_rows, 0)
        self.assertEqual(report.non_finite_revenue_rows, 0)
        self.assertEqual(report.excluded_rows, 5)
        self.assertIn("may be incomplete", report.warning)

    def test_keeps_first_copy_and_distinguishes_duplicate_types(self):
        sales = pd.DataFrame(
            [
                (" 001 ", "100 ", " Books", " 12.50 "),
                ("001", "100", "Books", "12.50"),
                ("001", "100", "Books", "12.50"),
                (" 001 ", "100 ", " Books", " 12.50 "),
            ],
            columns=COLUMNS,
            index=[10, 20, 30, 40],
        )

        cleaned, report = clean_sales_data(sales)

        self.assertEqual(cleaned.index.tolist(), [10])
        self.assertEqual(cleaned.iloc[0].tolist(), ["001", "100", "Books", Decimal("12.50")])
        self.assertEqual(report.exact_duplicate_rows, 2)
        self.assertEqual(report.normalized_duplicate_rows, 1)
        self.assertEqual(report.conflicting_line_ids, ())
        self.assertEqual(report.excluded_rows, 3)
        self.assertIn("may be incomplete", report.warning)

    def test_treats_different_spellings_of_the_same_amount_as_equivalent(self):
        sales = pd.DataFrame(
            [
                ("001", "100", "Books", "12.50"),
                ("001", "100", "Books", "12.5"),
                ("001", "100", "Books", "12.5"),
            ],
            columns=COLUMNS,
        )

        cleaned, report = clean_sales_data(sales)

        self.assertEqual(report.conflicting_line_ids, ())
        self.assertEqual(report.conflicting_rows, 0)
        self.assertEqual(report.exact_duplicate_rows, 1)
        self.assertEqual(report.normalized_duplicate_rows, 1)
        self.assertEqual(report.excluded_rows, 2)
        self.assertEqual(cleaned.index.tolist(), [0])
        self.assertEqual(str(cleaned.loc[0, "line_revenue"]), "12.50")

    def test_excludes_whole_conflict_groups_and_keeps_unrelated_rows(self):
        sales = pd.DataFrame(
            [
                ("001", "100", "Books", "1.00"),
                ("001", "100", "Books", "1.00"),
                (" 001 ", "100", "Books", "2.00"),
                ("002", "100", "Books", "3.00"),
                ("002", "100", " \t", "free"),
                ("003", "100", "Books", "4.00"),
            ],
            columns=COLUMNS,
        )

        cleaned, report = clean_sales_data(sales)

        self.assertEqual(cleaned["line_id"].tolist(), ["003"])
        self.assertEqual(report.conflicting_line_ids, ("001", "002"))
        self.assertEqual(report.conflicting_rows, 5)
        self.assertEqual(report.exact_duplicate_rows, 1)
        self.assertEqual(report.missing_by_column["product_category"], 1)
        self.assertEqual(report.invalid_revenue_rows, 1)
        self.assertEqual(report.excluded_rows, 5)

    def test_preserves_decimal_precision_and_rejects_invalid_revenue(self):
        revenues = [" 123456789012345678.90 ", "0.00", "free", "NaN", "sNaN", "inf", "-Infinity"]
        sales = pd.DataFrame(
            [(str(index), "100", "Books", amount) for index, amount in enumerate(revenues)],
            columns=COLUMNS,
        )

        cleaned, report = clean_sales_data(sales)

        actual_revenue = cleaned["line_revenue"].tolist()
        self.assertTrue(all(isinstance(amount, Decimal) for amount in actual_revenue))
        self.assertEqual([str(amount) for amount in actual_revenue], ["123456789012345678.90", "0.00"])
        self.assertEqual(report.invalid_revenue_rows, 1)
        self.assertEqual(report.non_finite_revenue_rows, 4)
        self.assertEqual(report.excluded_rows, 5)

    def test_distinguishes_rejected_revenue_values_during_conflict_detection(self):
        sales = pd.DataFrame(
            [("001", "100", "Books", "free"), ("001", "100", "Books", "NaN")],
            columns=COLUMNS,
        )

        cleaned, report = clean_sales_data(sales)

        self.assertTrue(cleaned.empty)
        self.assertEqual(report.invalid_revenue_rows, 1)
        self.assertEqual(report.non_finite_revenue_rows, 1)
        self.assertEqual(report.normalized_duplicate_rows, 0)
        self.assertEqual(report.conflicting_line_ids, ("001",))
        self.assertEqual(report.conflicting_rows, 2)

    def test_preserves_the_input_and_extra_columns(self):
        sales = pd.DataFrame(
            [(" 001 ", "100 ", " Books", " 12.50 ", " note ")],
            columns=[*COLUMNS, "notes"],
            index=[10],
            dtype="string",
        )
        original = sales.copy()

        cleaned, _ = clean_sales_data(sales)

        self.assertEqual(cleaned.loc[10, "notes"], " note ")
        cleaned.loc[10, "notes"] = "edited"
        pd.testing.assert_frame_equal(sales, original)
