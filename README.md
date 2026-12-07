# Business Data Analyzer

Business Data Analyzer is an ongoing Python and Pandas portfolio project that turns sales-line CSV files into a data-quality report and revenue metrics. It demonstrates how to validate records before reporting on them and how to preserve monetary precision throughout the analysis.

## Current functionality

- Load CSV files into Pandas and check for the required headers.
- Identify missing values, exact and equivalent duplicates, conflicting sales lines, and invalid or non-finite revenue. Return the cleaned data alongside issue counts and an exclusion warning when applicable.
- Calculate net revenue, unique orders, valid sales lines, average order value, and each product category’s net revenue and percentage of the total.
- Export metrics, data quality, and cleaned records as JSON and CSV from the command line.

## Architecture and technology

`main.py` runs the pipeline. `load_sales_csv()` reads the file, `clean_sales_data()` returns a cleaned DataFrame and `DataQualityReport`, and `calculate_sales_metrics()` returns a `SalesMetrics` result. `export_sales_results()` writes the reports and cleaned records. Cleaning preserves the input DataFrame, and the metrics and export functions read the cleaned data without modifying it.

| Path | Responsibility |
| --- | --- |
| [`sales_analysis.py`](sales_analysis.py) | CSV ingestion, data cleaning, and quality reporting |
| [`sales_metrics.py`](sales_metrics.py) | Revenue calculations and result dataclasses |
| [`sales_export.py`](sales_export.py) | JSON and CSV output |
| [`main.py`](main.py) | Command-line entry point |
| [`data/sample_sales.csv`](data/sample_sales.csv) | Synthetic sales data for a reproducible example |
| [`data/retail_sales.csv`](data/retail_sales.csv) | Synthetic retail transactions for dashboard development |
| [`scripts/generate_sales_data.py`](scripts/generate_sales_data.py) | Recreates the retail CSV using a fixed seed |
| [`tests/`](tests/) | Automated tests for ingestion, cleaning, metrics, and export |
| [`requirements.txt`](requirements.txt) | Pinned Pandas dependency |

The project was verified with Python 3.12 and Pandas 2.3.3. It uses `Decimal` for monetary calculations and the standard-library `unittest` framework for tests.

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
- **Precision and empty results.** Calculations assume ordinary business revenue amounts and Python’s default `Decimal` precision of 28 significant digits. Revenue totals are not rounded to cents. Average order value and category percentages are rounded to two decimal places using round-half-even. An empty dataset has zero revenue and no average. Category shares are undefined when net revenue is zero. With a nonzero net total, category shares can be negative or exceed 100%.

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

From the project directory in PowerShell, run the command with the included sample CSV.

```powershell
.\.venv\Scripts\python.exe main.py data/sample_sales.csv
```

On macOS or Linux, run `./.venv/bin/python main.py data/sample_sales.csv`.

The app creates `output/` when needed. Pass `--output-dir path/to/reports` to use a different directory. Running the export again replaces the four report files in the selected directory. Git ignores the default `output/` directory.

The sample retains all four sales lines across three unique orders. **Net revenue is 91.24** and **average order value is 30.41**.

| Product category | Net revenue | Share of net revenue |
| --- | ---: | ---: |
| Books, Maps & Guides | 8.75 | 9.59% |
| Electronics | 49.99 | 54.79% |
| Office Supplies | 32.50 | 35.62% |

## Synthetic retail dataset

[`data/retail_sales.csv`](data/retail_sales.csv) contains entirely synthetic retail data for January through December 2025. It includes 10,000 valid sales lines across eight product categories and four US regions. The generator assigns each order one date and region, creates single-line and multi-line orders, and increases sales-line volume in November and December. Amounts are in USD. Returns use negative quantities and revenue with positive unit prices.

The CSV also includes 48 intentionally problematic rows for demonstrating cleaning. There are 12 exact duplicates, 12 rows with a missing required value, 12 rows across six conflicting line IDs, and 12 rows with invalid revenue. The cleaned export retains all nine columns, including the date, product, region, quantity, and unit price.

Regenerate the dataset and run the analysis from the project directory in PowerShell. The generator uses Python’s standard library and seed `2025`.

```powershell
.\.venv\Scripts\python.exe scripts/generate_sales_data.py
.\.venv\Scripts\python.exe main.py data/retail_sales.csv --output-dir output/retail_sales
```

On macOS or Linux, replace `.\.venv\Scripts\python.exe` with `./.venv/bin/python`. For the dashboard, use `output/retail_sales/cleaned_sales.csv` and import `order_date` as a Date column.

## Exported files

| File | Contents |
| --- | --- |
| `summary.json` | `total_net_revenue`, `unique_orders`, `valid_sales_lines`, and `average_order_value` |
| `category_revenue.csv` | One row per category with `product_category`, `revenue`, and `percentage_of_total` |
| `data_quality.json` | All fields from `DataQualityReport`, including any exclusion warning and conflicting line IDs |
| `cleaned_sales.csv` | Every retained sales line with its original columns, leading zeros in IDs, and decimal revenue digits |

JSON stores `Decimal` amounts as strings and counts as numbers. Undefined metrics use JSON `null` or empty CSV fields. Both CSV files are UTF-8 and comma-delimited, with a header row and a period as the decimal separator. In `category_revenue.csv`, `9.59` means 9.59%.

In Power BI, import the CSVs with **Get Data → Text/CSV**, select UTF-8 file origin, and disable automatic type detection. Keep `line_id` and `order_id` as **Text** to retain leading zeros, then choose numeric types for the amount columns based on the precision your report needs. For Power BI’s Percentage type, divide `percentage_of_total` by 100 before changing the type. [Microsoft’s Text/CSV connector documentation](https://learn.microsoft.com/en-us/power-query/connectors/text-csv)

## Testing

Run the suite from the project directory. The tests cover ingestion, data quality, signed revenue, rounding, and export file contents, including undefined metrics, leading zeros, and fractional cents.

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
| Complete | Stage 4 — A command-line entry point and four JSON and CSV reports |
