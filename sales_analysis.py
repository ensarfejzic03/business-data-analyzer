from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pandas as pd


REQUIRED_COLUMNS = ("line_id", "order_id", "product_category", "line_revenue")


@dataclass
class DataQualityReport:
    """Counts from the input rows and a warning when any rows were excluded."""

    input_rows: int
    kept_rows: int
    excluded_rows: int
    missing_by_column: dict[str, int]
    exact_duplicate_rows: int
    normalized_duplicate_rows: int
    conflicting_rows: int
    conflicting_line_ids: tuple[str, ...]
    invalid_revenue_rows: int
    non_finite_revenue_rows: int
    warning: str | None


def load_sales_csv(csv_path: str | Path) -> pd.DataFrame:
    """Load a sales CSV as text and check that all required headers exist."""
    sales = pd.read_csv(csv_path, dtype="string", keep_default_na=False)
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in sales.columns]

    if missing_columns:
        raise ValueError(f"Missing required columns: {', '.join(missing_columns)}")

    return sales


def _parse_revenue(revenue: pd.Series) -> tuple[pd.Series, int, int]:
    """Return finite Decimal values and counts of invalid and non-finite inputs."""
    parsed_values: list[Decimal | None] = []
    invalid_count = 0
    non_finite_count = 0

    for value in revenue.fillna(""):
        amount = None
        if value:
            try:
                parsed = Decimal(value)
            except InvalidOperation:
                invalid_count += 1
            else:
                if parsed.is_finite():
                    amount = parsed
                else:
                    non_finite_count += 1
        parsed_values.append(amount)

    return pd.Series(parsed_values, index=revenue.index, dtype=object), invalid_count, non_finite_count


def clean_sales_data(sales: pd.DataFrame) -> tuple[pd.DataFrame, DataQualityReport]:
    """Clean the text values returned by load_sales_csv and report excluded rows."""
    normalized = sales.copy()
    for column in REQUIRED_COLUMNS:
        normalized[column] = sales[column].astype("string").str.strip()

    required_values = normalized[list(REQUIRED_COLUMNS)]
    missing = required_values.isna() | required_values.eq("").fillna(False)

    exact_duplicates = sales.duplicated()
    revenue, invalid_count, non_finite_count = _parse_revenue(normalized["line_revenue"])
    valid_revenue = revenue.notna()
    # Preserve distinct rejected values when comparing records for conflicts.
    normalized["line_revenue"] = revenue.where(valid_revenue, normalized["line_revenue"])
    equivalent_duplicates = normalized.duplicated()
    normalized_duplicates = equivalent_duplicates & ~exact_duplicates

    # Only distinct normalized records can disagree about the same line ID.
    distinct_line_ids = normalized.loc[
        ~equivalent_duplicates & ~missing["line_id"], "line_id"
    ]
    conflicting_line_ids = tuple(
        distinct_line_ids[distinct_line_ids.duplicated(keep=False)].unique()
    )
    conflicts = normalized["line_id"].isin(conflicting_line_ids)

    excluded = missing.any(axis="columns") | equivalent_duplicates | conflicts | ~valid_revenue
    cleaned = normalized.loc[~excluded].copy()

    excluded_count = len(sales) - len(cleaned)
    warning = None
    if excluded_count:
        warning = (
            f"Excluded {excluded_count} input row(s). "
            "Revenue calculations based on the cleaned data may be incomplete."
        )

    report = DataQualityReport(
        input_rows=len(sales),
        kept_rows=len(cleaned),
        excluded_rows=excluded_count,
        missing_by_column={column: int(missing[column].sum()) for column in REQUIRED_COLUMNS},
        exact_duplicate_rows=int(exact_duplicates.sum()),
        normalized_duplicate_rows=int(normalized_duplicates.sum()),
        conflicting_rows=int(conflicts.sum()),
        conflicting_line_ids=conflicting_line_ids,
        invalid_revenue_rows=invalid_count,
        non_finite_revenue_rows=non_finite_count,
        warning=warning,
    )
    return cleaned, report
