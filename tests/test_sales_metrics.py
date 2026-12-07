from decimal import Decimal
import unittest

import pandas as pd

from sales_analysis import clean_sales_data
from sales_metrics import CategoryMetrics, calculate_sales_metrics


COLUMNS = ["line_id", "order_id", "product_category", "line_revenue"]


class CalculateSalesMetricsTests(unittest.TestCase):
    def test_counts_unique_orders_and_sums_categories_without_changing_input(self):
        sales = pd.DataFrame(
            [
                ("001", "100", "Books", Decimal("10.00")),
                ("002", "100", "Electronics", Decimal("15.00")),
                ("003", "101", "Books", Decimal("5.00")),
            ],
            columns=COLUMNS,
            index=[10, 20, 30],
        )
        original = sales.copy()

        metrics = calculate_sales_metrics(sales)

        self.assertEqual(metrics.total_revenue, Decimal("30.00"))
        self.assertEqual(metrics.unique_orders, 2)
        self.assertEqual(metrics.valid_sales_lines, 3)
        self.assertEqual(metrics.average_order_value, Decimal("15.00"))
        self.assertEqual(
            metrics.revenue_by_category,
            {
                "Books": CategoryMetrics(Decimal("15.00"), Decimal("50.00")),
                "Electronics": CategoryMetrics(Decimal("15.00"), Decimal("50.00")),
            },
        )
        pd.testing.assert_frame_equal(sales, original)

    def test_rounds_category_percentages_half_even(self):
        sales = pd.DataFrame(
            [("001", "100", "Books", Decimal("1")), ("002", "100", "Games", Decimal("31"))],
            columns=COLUMNS,
        )

        metrics = calculate_sales_metrics(sales)

        self.assertEqual(str(metrics.revenue_by_category["Books"].percentage_of_total), "3.12")
        self.assertEqual(str(metrics.revenue_by_category["Games"].percentage_of_total), "96.88")

    def test_rounds_average_order_value_half_even(self):
        sales = pd.DataFrame(
            [("001", "100", "Books", Decimal("1.00")), ("002", "101", "Books", Decimal("1.01"))],
            columns=COLUMNS,
        )

        metrics = calculate_sales_metrics(sales)

        self.assertEqual(str(metrics.average_order_value), "1.00")

    def test_empty_sales_have_no_average_or_categories(self):
        metrics = calculate_sales_metrics(pd.DataFrame(columns=COLUMNS))

        self.assertEqual(metrics.total_revenue, Decimal("0"))
        self.assertEqual(metrics.unique_orders, 0)
        self.assertEqual(metrics.valid_sales_lines, 0)
        self.assertIsNone(metrics.average_order_value)
        self.assertEqual(metrics.revenue_by_category, {})

    def test_zero_net_revenue_has_no_category_percentages(self):
        sales = pd.DataFrame(
            [("001", "100", "Books", Decimal("10.00")), ("002", "101", "Games", Decimal("-10.00"))],
            columns=COLUMNS,
        )

        metrics = calculate_sales_metrics(sales)

        self.assertEqual(metrics.total_revenue, Decimal("0.00"))
        self.assertEqual(metrics.unique_orders, 2)
        self.assertEqual(str(metrics.average_order_value), "0.00")
        self.assertEqual(
            metrics.revenue_by_category,
            {
                "Books": CategoryMetrics(Decimal("10.00"), None),
                "Games": CategoryMetrics(Decimal("-10.00"), None),
            },
        )

    def test_negative_sales_lines_reduce_net_revenue(self):
        raw_sales = pd.DataFrame(
            [("001", "100", "Books", "100.00"), ("002", "101", "Games", "-20.00")],
            columns=COLUMNS,
        )
        cleaned, report = clean_sales_data(raw_sales)

        metrics = calculate_sales_metrics(cleaned)

        self.assertEqual(report.excluded_rows, 0)
        self.assertEqual(metrics.total_revenue, Decimal("80.00"))
        self.assertEqual(metrics.valid_sales_lines, 2)
        self.assertEqual(metrics.unique_orders, 2)
        self.assertEqual(metrics.average_order_value, Decimal("40.00"))
        self.assertEqual(
            metrics.revenue_by_category,
            {
                "Books": CategoryMetrics(Decimal("100.00"), Decimal("125.00")),
                "Games": CategoryMetrics(Decimal("-20.00"), Decimal("-25.00")),
            },
        )

    def test_adds_cents_exactly(self):
        sales = pd.DataFrame(
            [
                ("001", "100", "Books", Decimal("0.10")),
                ("002", "101", "Books", Decimal("0.20")),
            ],
            columns=COLUMNS,
        )

        metrics = calculate_sales_metrics(sales)

        self.assertEqual(metrics.total_revenue, Decimal("0.30"))
        self.assertEqual(metrics.average_order_value, Decimal("0.15"))
        self.assertEqual(
            metrics.revenue_by_category["Books"], CategoryMetrics(Decimal("0.30"), Decimal("100.00"))
        )

    def test_preserves_fractional_cents_in_revenue_totals(self):
        sales = pd.DataFrame(
            [
                ("001", "100", "Equipment", Decimal("1250000.014")),
                ("002", "101", "Equipment", Decimal("249999.995")),
            ],
            columns=COLUMNS,
        )

        metrics = calculate_sales_metrics(sales)

        self.assertEqual(metrics.total_revenue, Decimal("1500000.009"))
        self.assertEqual(metrics.revenue_by_category["Equipment"].revenue, Decimal("1500000.009"))
        self.assertEqual(str(metrics.average_order_value), "750000.00")

    def test_reports_a_small_negative_category_share_as_zero(self):
        sales = pd.DataFrame(
            [
                ("001", "100", "Books", Decimal("300.01")),
                ("002", "101", "Games", Decimal("-0.01")),
            ],
            columns=COLUMNS,
        )

        metrics = calculate_sales_metrics(sales)

        self.assertEqual(str(metrics.revenue_by_category["Games"].percentage_of_total), "0.00")
