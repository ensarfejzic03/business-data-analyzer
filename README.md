# Business Data Analyzer

Business Data Analyzer is an ongoing Python and Pandas portfolio project that turns sales-line CSV files into a data-quality report and revenue metrics. It demonstrates how to validate records before reporting on them and how to preserve monetary precision throughout the analysis.

## Current functionality

- Load CSV files into Pandas and check for the required headers.
- Identify missing values, exact and equivalent duplicates, conflicting sales lines, and invalid or non-finite revenue. Return the cleaned data alongside issue counts and an exclusion warning when applicable.
- Calculate net revenue, unique orders, valid sales lines, average order value, and each product category’s net revenue and percentage of the total.

## Architecture and technology

The pipeline runs in three steps. `load_sales_csv()` reads the file, `clean_sales_data()` returns a cleaned DataFrame and `DataQualityReport`, and `calculate_sales_metrics()` returns a `SalesMetrics` result. Cleaning preserves the input DataFrame, and metrics read from the cleaned data without modifying it.

| Path | Responsibility |
| --- | --- |
| [`sales_analysis.py`](sales_analysis.py) | CSV ingestion, data cleaning, and quality reporting |
| [`sales_metrics.py`](sales_metrics.py) | Revenue calculations and result dataclasses |
| [`data/sample_sales.csv`](data/sample_sales.csv) | Synthetic sales data for a reproducible example |
| [`tests/`](tests/) | Automated tests for ingestion, cleaning, and calculations |
| [`requirements.txt`](requirements.txt) | Pinned Pandas dependency |

The project was verified with Python 3.12 and Pandas 2.3.3. It uses `Decimal` for monetary amounts, `Fraction` for exact ratios before rounding, and the standard-library `unittest` framework for tests.

## Data contract and business rules

Each CSV row represents one sales line. Column names are case-sensitive. Columns may appear in any order, and extra columns are allowed.

| Required column | Meaning |
| --- | --- |
| `line_id` | Identifier for an individual sales line |
| `order_id` | Identifier shared by the sales lines in an order |
| `product_category` | Category assigned to the sales line |
| `line_revenue` | Sales-line amount supplied as decimal text |

- **Validation.** The loader reads fields as text to retain leading zeros and decimal digits. Cleaning trims surrounding whitespace from required fields and excludes rows with missing required values or invalid or non-finite amounts.
- **Duplicates and conflicts.** Exact duplicates match across the original row. Equivalent duplicates match after trimming required fields and comparing valid revenue as `Decimal`, so `12.5` and `12.50` are equivalent when the rest of the record matches. Extra columns participate in the comparison. The first eligible copy is kept. If distinct records share a trimmed `line_id`, all versions of that line are excluded and its ID is reported. Different lines may share an `order_id`.
- **Quality reporting.** Issue counts can overlap. Each excluded row counts once in the exclusion total. Any exclusions trigger a warning that the metrics may be incomplete.
- **Net revenue.** Negative amounts are valid and may represent refunds, returns, or adjustments. They reduce total and category revenue. Average order value divides net revenue by the number of unique valid orders, including orders with zero or negative net revenue.
- **Precision and empty results.** Revenue totals retain their full decimal precision. Average order value and category percentages are rounded to two decimal places using round-half-even. An empty dataset has zero revenue and no average. Category shares are undefined when net revenue is zero. With a nonzero net total, category shares can be negative or exceed 100%.

## Installation

From the project directory, create a virtual environment and install the pinned dependency.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**macOS or Linux**

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
```

## Run the sample analysis

From the project directory, start the Python interpreter in `.venv` using `.\.venv\Scripts\python.exe` on Windows or `./.venv/bin/python` on macOS or Linux. Enter the following code in the interpreter to run the sample.

```python
from sales_analysis import clean_sales_data, load_sales_csv
from sales_metrics import calculate_sales_metrics

sales = load_sales_csv("data/sample_sales.csv")
cleaned_sales, quality_report = clean_sales_data(sales)
metrics = calculate_sales_metrics(cleaned_sales)

print(quality_report)
print(metrics)
```

The sample retains all four sales lines across three unique orders. **Net revenue is 91.24** and **average order value is 30.41**.

| Product category | Net revenue | Share of net revenue |
| --- | ---: | ---: |
| Books, Maps & Guides | 8.75 | 9.59% |
| Electronics | 49.99 | 54.79% |
| Office Supplies | 32.50 | 35.62% |

## Testing

Run the suite from the project directory. The 19 tests cover CSV headers and text preservation, duplicates and conflicts, invalid revenue, signed revenue, rounding, empty input, and high-precision amounts.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On macOS or Linux, use `./.venv/bin/python -m unittest discover -s tests -v`.

## Roadmap

| Status | Scope |
| --- | --- |
| Complete | Stage 1 — CSV ingestion, required-header validation, and a synthetic sample dataset |
| Complete | Stage 2 — Data cleaning, duplicate and conflict detection, and data-quality reporting |
| Complete | Stage 3 — Net revenue, order and line counts, average order value, and category analysis |
| Planned | Stage 4 — A command-line entry point and JSON export for metrics and the quality report |
