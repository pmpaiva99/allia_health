# Allia Health Group – Data Engineer Technical Exercise

## Overview

This repository contains the full solution to the Allia Health Group Data Engineer technical exercise:

| Part | Description | Files |
|---|---|---|
| 1 | Data Simulation | `generate_data.py`, `data/` |
| 2 | SQL Transformations | `sql/`, `run_queries.py` |
| 3 | Data Modeling | `docs/data_modeling.md` |
| 4 | Data Quality | `docs/data_quality.md` |
| 5 | Engineering Practices | `docs/engineering_practices.md` |

Supporting documentation: `assumptions.md`

---

## Prerequisites

- Python 3.10+
- [`uv`](https://docs.astral.sh/uv/) (recommended) **or** pip

---

## Setup

### Option A — with uv (recommended)

```bash
# Create and activate a virtual environment
uv venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install dependencies
uv pip install faker duckdb pandas
```

### Option B — with pip

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install faker duckdb pandas
```

---

## Running the Solution

### Step 1 — Generate Data

```bash
python generate_data.py
```

**Output:**

```
customers.csv    → 75 rows
orders.csv       → 301 rows (includes duplicates/imperfections)
subscriptions.csv → 100 rows
```

Files are written to `data/`. The script uses a fixed random seed (`42`) and is fully reproducible.

### Step 2 — Run SQL Transformations

```bash
python run_queries.py
```

This executes all three SQL files against the generated CSVs using DuckDB (in-memory, no server required) and prints a preview of each result table.

**Expected output:**

```
=================================================================
  01_cleaned_orders.sql  →  cleaned_orders
=================================================================
[10-row preview]
Total rows: ~218

=================================================================
  02_customer_summary.sql  →  customer_summary
=================================================================
[10-row preview]
Total rows: 75

=================================================================
  03_monthly_revenue.sql  →  monthly_revenue
=================================================================
[10-row preview]
Total rows: ~33
```

---

## File Structure

```
sandbox/
├── generate_data.py          # Part 1 — generates data/ CSVs
├── run_queries.py            # Part 2 — runs SQL via DuckDB, prints results
├── data/
│   ├── customers.csv         # 75 rows
│   ├── orders.csv            # 301 rows (includes imperfections)
│   └── subscriptions.csv     # 100 rows
├── sql/
│   ├── 01_cleaned_orders.sql     # Completed orders, deduplicated, valid amounts
│   ├── 02_customer_summary.sql   # One row per customer with LTV + sub status
│   └── 03_monthly_revenue.sql    # Monthly revenue KPIs
├── docs/
│   ├── data_modeling.md          # Part 3 — star schema design
│   ├── data_quality.md           # Part 4 — production DQ checks
│   └── engineering_practices.md  # Part 5 — version control, deployment, monitoring
├── assumptions.md            # All assumptions + intentional data imperfections
└── README.md                 # This file
```

---

## SQL Queries

All SQL targets **DuckDB** dialect. Queries read CSVs directly via `read_csv_auto()` and create in-memory tables.

| File | Output Table | Description |
|---|---|---|
| `01_cleaned_orders.sql` | `cleaned_orders` | Completed orders, deduped, `amount > 0`, adds `order_month` |
| `02_customer_summary.sql` | `customer_summary` | One row per customer; LTV, order dates, active subscriber flag |
| `03_monthly_revenue.sql` | `monthly_revenue` | Monthly total revenue, unique customers, AOV |

---

## Intentional Data Imperfections

Five deliberate data quality issues are included to demonstrate real-world handling. See `assumptions.md` for full details.

| # | Type | Location |
|---|---|---|
| 1 | Duplicate order row | `orders.csv` — `O0006` appears twice |
| 2 | Null country | `customers.csv` — 5 customers missing country |
| 3 | Negative amount | `orders.csv` — one order with `amount = -10.00` |
| 4 | Orphaned customer reference | `orders.csv` — one order with `customer_id = C999` |
| 5 | Inconsistent subscription dates | `subscriptions.csv` — `S100` has `end_date < start_date` |

---

## Dependencies

| Package | Purpose |
|---|---|
| `faker` | Realistic name/email generation |
| `duckdb` | In-process SQL execution on CSV files |
| `pandas` | DataFrame display in `run_queries.py` |
