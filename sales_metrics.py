from collections.abc import Collection
from dataclasses import dataclass
from decimal import MAX_EMAX, MIN_EMIN, Context, Decimal, localcontext
from fractions import Fraction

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


def _finite_exponent(amount: Decimal) -> int:
    """Return the exponent of a finite revenue amount."""
    exponent = amount.as_tuple().exponent
    if not isinstance(exponent, int):
        raise ValueError("Revenue amounts must be finite Decimal values.")
    return exponent


def _sum_revenue(amounts: Collection[Decimal]) -> Decimal:
    """Sum finite Decimals with enough precision for all digits and carries."""
    if len(amounts) == 0:
        return Decimal("0")

    lowest_place = min(_finite_exponent(amount) for amount in amounts)
    highest_place = max(amount.adjusted() for amount in amounts)
    carry_digits = len(str(len(amounts)))
    precision = highest_place - lowest_place + 1 + carry_digits

    with localcontext(Context(prec=precision, Emax=MAX_EMAX, Emin=MIN_EMIN)):
        values = iter(amounts)
        first_amount = next(values)
        return sum(values, first_amount)


def _round_ratio(
    numerator: Decimal, denominator: Decimal, *, percentage: bool = False
) -> Decimal:
    """Round an exact ratio to two decimal places using round-half-even."""
    scale = 10_000 if percentage else 100
    rounded_units = round(Fraction(numerator) * scale / Fraction(denominator))

    # Set the decimal places directly so the active context cannot round again.
    sign, digits, _ = Decimal(rounded_units).as_tuple()
    return Decimal((sign, digits, -2))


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
