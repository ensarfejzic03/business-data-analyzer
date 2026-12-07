from collections.abc import Collection
from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal

import pandas as pd


@dataclass
class CategoryMetrics:
    revenue: Decimal
    percentage_of_total: Decimal | None


@dataclass
class SalesMetrics:
    total_revenue: Decimal
    unique_orders: int
    valid_sales_lines: int
    average_order_value: Decimal | None
    revenue_by_category: dict[str, CategoryMetrics]


def _sum_revenue(amounts: Collection[Decimal]) -> Decimal:
    """Sum finite revenue amounts using the standard Decimal precision."""
    return sum(amounts, Decimal("0"))


def _round_ratio(
    numerator: Decimal, denominator: Decimal, *, percentage: bool = False
) -> Decimal:
    """Calculate a ratio or percentage rounded to two decimal places."""
    if percentage:
        numerator *= 100
    rounded = (numerator / denominator).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    return rounded.copy_abs() if rounded.is_zero() else rounded


def calculate_sales_metrics(cleaned_sales: pd.DataFrame) -> SalesMetrics:
    """Calculate metrics from cleaned sales lines with finite Decimal revenue."""
    total_revenue = _sum_revenue(cleaned_sales["line_revenue"])
    unique_orders = cleaned_sales["order_id"].nunique()

    average_order_value = None
    if unique_orders:
        average_order_value = _round_ratio(total_revenue, Decimal(unique_orders))

    revenue_by_category = {}
    category_groups = cleaned_sales.groupby("product_category", observed=True)["line_revenue"]
    for category, amounts in category_groups:
        category_revenue = _sum_revenue(amounts)
        percentage_of_total = None
        if total_revenue:
            percentage_of_total = _round_ratio(category_revenue, total_revenue, percentage=True)
        revenue_by_category[category] = CategoryMetrics(category_revenue, percentage_of_total)

    return SalesMetrics(
        total_revenue=total_revenue,
        unique_orders=unique_orders,
        valid_sales_lines=len(cleaned_sales),
        average_order_value=average_order_value,
        revenue_by_category=revenue_by_category,
    )
