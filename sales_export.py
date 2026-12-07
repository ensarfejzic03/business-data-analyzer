from dataclasses import asdict
from decimal import Decimal
import json
from pathlib import Path

import pandas as pd

from sales_analysis import DataQualityReport
from sales_metrics import SalesMetrics


def _decimal_text(value: Decimal | None) -> str | None:
    """Format a Decimal without rounding or converting it to float."""
    return format(value, "f") if value is not None else None


def _write_json(path: Path, data: dict[str, object]) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def export_sales_results(
    cleaned_sales: pd.DataFrame,
    metrics: SalesMetrics,
    quality_report: DataQualityReport,
    output_dir: str | Path,
) -> None:
    """Write metrics, data quality, and cleaned sales to the output directory."""
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)

    summary = {
        "total_net_revenue": _decimal_text(metrics.total_revenue),
        "unique_orders": metrics.unique_orders,
        "valid_sales_lines": metrics.valid_sales_lines,
        "average_order_value": _decimal_text(metrics.average_order_value),
    }
    _write_json(destination / "summary.json", summary)
    _write_json(destination / "data_quality.json", asdict(quality_report))

    category_rows = [
        (category, _decimal_text(result.revenue), _decimal_text(result.percentage_of_total))
        for category, result in metrics.revenue_by_category.items()
    ]
    category_revenue = pd.DataFrame(
        category_rows, columns=["product_category", "revenue", "percentage_of_total"]
    )
    category_revenue.to_csv(destination / "category_revenue.csv", index=False, encoding="utf-8")

    export_sales = cleaned_sales.assign(
        line_revenue=cleaned_sales["line_revenue"].map(_decimal_text)
    )
    export_sales.to_csv(destination / "cleaned_sales.csv", index=False, encoding="utf-8")
