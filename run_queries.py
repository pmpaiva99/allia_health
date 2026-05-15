"""Execute all SQL transformations via DuckDB and print results.

Reads CSVs from data/ and runs each SQL file in sql/ in order.
Each query creates a table in an in-memory DuckDB database and
prints a preview of the results to stdout.

Usage:
    python run_queries.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import pandas as pd

SQL_DIR = Path("sql")
DATA_DIR = Path("data")

QUERIES: list[tuple[str, str]] = [
    ("01_cleaned_orders.sql", "cleaned_orders"),
    ("02_customer_summary.sql", "customer_summary"),
    ("03_monthly_revenue.sql", "monthly_revenue"),
]


def check_prerequisites() -> None:
    """Raise with a clear message if required files are missing."""
    missing = [
        f for f in ["customers.csv", "orders.csv", "subscriptions.csv"]
        if not (DATA_DIR / f).exists()
    ]
    if missing:
        raise FileNotFoundError(
            f"Missing data files: {missing}\n"
            "Run `python generate_data.py` first to create them."
        )


def run_query(con: duckdb.DuckDBPyConnection, sql_path: Path, table_name: str) -> None:
    """Execute a SQL file and print a preview of the resulting table."""
    sql = sql_path.read_text()
    print(f"\n{'=' * 65}")
    print(f"  {sql_path.name}  →  {table_name}")
    print("=" * 65)

    con.execute(sql)

    row_count: int = con.execute(f"select count(*) from {table_name}").fetchone()[0]
    preview: pd.DataFrame = con.execute(
        f"select * from {table_name} limit 10"
    ).df()

    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 120)
    pd.set_option("display.float_format", "{:.2f}".format)

    print(preview.to_string(index=False))
    print(f"\n  Total rows: {row_count}")


def main() -> None:
    """Run all transformations and display results."""
    check_prerequisites()
    con = duckdb.connect()
    try:
        for filename, table_name in QUERIES:
            run_query(con, SQL_DIR / filename, table_name)
    finally:
        con.close()

    print("\nAll queries completed successfully.")


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
