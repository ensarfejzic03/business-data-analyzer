import argparse
from pathlib import Path

from sales_analysis import clean_sales_data, load_sales_csv
from sales_export import export_sales_results
from sales_metrics import calculate_sales_metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze a sales CSV and export the results.")
    parser.add_argument("input_csv", type=Path, help="Path to the input sales CSV")
    parser.add_argument(
        "--output-dir", type=Path, default=Path("output"), help="Output directory (default: output)"
    )
    args = parser.parse_args()

    try:
        sales = load_sales_csv(args.input_csv)
        cleaned_sales, quality_report = clean_sales_data(sales)
        metrics = calculate_sales_metrics(cleaned_sales)
        export_sales_results(cleaned_sales, metrics, quality_report, args.output_dir)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print(f"Reports written to {args.output_dir}")


if __name__ == "__main__":
    main()
