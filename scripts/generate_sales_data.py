"""Generate the synthetic 2025 retail sales CSV for Business Data Analyzer."""

from calendar import monthrange
import csv
from datetime import date
from decimal import Decimal
from itertools import count
from pathlib import Path
from random import Random


SEED = 2025
YEAR = 2025
OUTPUT_PATH = Path(__file__).resolve().parents[1] / "data" / "retail_sales.csv"
COLUMNS = (
    "line_id", "order_id", "order_date", "product_category", "product_name",
    "region", "quantity", "unit_price", "line_revenue",
)

# Monthly sales-line targets from January through December, with a holiday peak.
MONTHLY_LINE_COUNTS = (650, 600, 700, 690, 720, 720, 750, 760, 760, 850, 1200, 1600)
REGIONS = ("Northeast", "Midwest", "South", "West")
PRODUCTS = {
    "Apparel": (("Cotton T-Shirt", "19.99"), ("Denim Jeans", "54.99"), ("Fleece Hoodie", "44.50")),
    "Books & Media": (("Paperback Novel", "14.99"), ("Cookbook", "27.95"), ("Audiobook", "18.50")),
    "Electronics": (("Wireless Earbuds", "79.99"), ("USB-C Charger", "24.99"), ("Bluetooth Speaker", "59.95")),
    "Health & Beauty": (("Face Moisturizer", "18.99"), ("Shampoo", "11.49"), ("Skincare Gift Set", "34.95")),
    "Home & Kitchen": (("Coffee Maker", "89.99"), ("Ceramic Mug", "12.50"), ("Chef Knife", "39.95")),
    "Office Supplies": (("Notebook Set", "12.99"), ("Desk Lamp", "32.50"), ("Gel Pen Pack", "7.99")),
    "Sports & Outdoors": (("Yoga Mat", "29.99"), ("Water Bottle", "21.50"), ("Hiking Backpack", "69.99")),
    "Toys & Games": (("Board Game", "34.99"), ("Building Set", "49.95"), ("Jigsaw Puzzle", "16.99")),
}


def _make_sales(randomizer: Random) -> list[dict[str, str]]:
    sales = []
    order_number = 0
    categories = tuple(PRODUCTS)

    for month, remaining_lines in enumerate(MONTHLY_LINE_COUNTS, start=1):
        days_in_month = monthrange(YEAR, month)[1]
        while remaining_lines:
            order_number += 1
            order_date = date(YEAR, month, randomizer.randint(1, days_in_month)).isoformat()
            region = randomizer.choices(REGIONS, weights=(22, 20, 33, 25))[0]
            order_size = min(remaining_lines, randomizer.choice((1, 1, 2, 2, 3, 4)))
            direction = -1 if randomizer.random() < 0.05 else 1

            for _ in range(order_size):
                category = randomizer.choice(categories)
                product, price = randomizer.choice(PRODUCTS[category])
                quantity = direction * randomizer.choice((1, 1, 1, 2, 2, 3, 4))
                sales.append({
                    "line_id": f"{len(sales) + 1:06d}",
                    "order_id": f"{order_number:06d}",
                    "order_date": order_date,
                    "product_category": category,
                    "product_name": product,
                    "region": region,
                    "quantity": str(quantity),
                    "unit_price": price,
                    "line_revenue": f"{quantity * Decimal(price):.2f}",
                })

            remaining_lines -= order_size

    return sales


def _make_problem_records(sales: list[dict[str, str]], randomizer: Random) -> list[dict[str, str]]:
    examples = iter(randomizer.sample(sales, 42))
    new_ids = count(len(sales) + 1)
    problems = [next(examples).copy() for _ in range(12)]

    for field in ("line_id", "order_id", "product_category", "line_revenue"):
        for _ in range(3):
            row = next(examples) | {"line_id": f"{next(new_ids):06d}"}
            row[field] = ""
            problems.append(row)

    # Give both versions a new ID so conflicts leave the 10,000 valid rows intact.
    for _ in range(6):
        row = next(examples) | {"line_id": f"{next(new_ids):06d}"}
        alternate_quantity = int(row["quantity"]) * 2
        problems.extend((row, row | {
            "quantity": str(alternate_quantity),
            "line_revenue": f"{alternate_quantity * Decimal(row['unit_price']):.2f}",
        }))

    for invalid_amount in ("free", "invalid", "12..50") * 4:
        problems.append(next(examples) | {
            "line_id": f"{next(new_ids):06d}", "line_revenue": invalid_amount,
        })

    return problems


def generate_sales_data(output_path: Path = OUTPUT_PATH) -> None:
    randomizer = Random(SEED)
    sales = _make_sales(randomizer)
    problem_records = _make_problem_records(sales, randomizer)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(sales)
        writer.writerows(problem_records)


if __name__ == "__main__":
    generate_sales_data()
    print(f"Wrote synthetic retail sales to {OUTPUT_PATH}")
