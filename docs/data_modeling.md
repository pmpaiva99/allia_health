# Part 3 – Data Modeling

## Approach: Star Schema

For an analytics use case centered on subscription performance and revenue tracking, a **star schema** is the right choice. It optimises for read performance, makes BI tool integration straightforward, and gives analysts an intuitive mental model (facts = things that happened; dimensions = the who/what/where).

An event-sourced or Data Vault approach would be warranted for highly volatile entities or strict audit requirements, but adds engineering complexity that isn't justified here. A plain star schema with SCD Type 2 for customer attributes provides the right balance.

---

## Fact Tables

### `fact_orders`
The primary transactional fact table. One row per order.

| Column | Type | Notes |
|---|---|---|
| order_sk | INT | Surrogate key |
| order_id | VARCHAR | Natural key (from source) |
| customer_sk | INT | FK → dim_customer |
| product_sk | INT | FK → dim_product |
| date_sk | INT | FK → dim_date |
| amount | DECIMAL(10,2) | Revenue amount |
| status | VARCHAR | completed / cancelled / refunded |

### `fact_subscriptions`
Tracks subscription lifecycle events. One row per subscription–status change (not per billing cycle), making it suitable for churn analysis.

| Column | Type | Notes |
|---|---|---|
| subscription_sk | INT | Surrogate key |
| subscription_id | VARCHAR | Natural key |
| customer_sk | INT | FK → dim_customer |
| start_date_sk | INT | FK → dim_date |
| end_date_sk | INT | FK → dim_date (NULL if active) |
| monthly_price | DECIMAL(8,2) | |
| status | VARCHAR | active / cancelled / expired |

---

## Dimension Tables

### `dim_customer`
Slowly changing dimension (see SCD section below).

| Column | Type | Notes |
|---|---|---|
| customer_sk | INT | Surrogate key |
| customer_id | VARCHAR | Natural key |
| full_name | VARCHAR | |
| email | VARCHAR | |
| country | VARCHAR | |
| valid_from | DATE | SCD Type 2 effective date |
| valid_to | DATE | NULL = current record |
| is_current | BOOLEAN | |

### `dim_product`
Product catalogue. Relatively static.

| Column | Type | Notes |
|---|---|---|
| product_sk | INT | Surrogate key |
| product_name | VARCHAR | Natural key |
| category | VARCHAR | e.g. Vitamins, Subscription Box |

### `dim_date`
Pre-generated date spine. One row per calendar day for the full operating range of the business.

| Column | Type | Notes |
|---|---|---|
| date_sk | INT | Surrogate key (YYYYMMDD integer) |
| full_date | DATE | |
| year | INT | |
| quarter | INT | |
| month | INT | |
| month_name | VARCHAR | |
| week_of_year | INT | |
| day_of_week | VARCHAR | |
| is_weekend | BOOLEAN | |

---

## Slowly Changing Dimensions (SCD)

`dim_customer` uses **SCD Type 2** to preserve history when a customer's attributes change (e.g., they update their country or email address).

**How it works:**

- When a customer record changes, the current row is closed by setting `valid_to = today - 1` and `is_current = FALSE`.
- A new row is inserted with `valid_from = today`, `valid_to = NULL`, and `is_current = TRUE`.
- Fact tables join on `customer_sk` (the surrogate key), so historical orders retain the customer's attributes as they were at the time of the transaction.

**Implementation:** In dbt this is handled with `dbt_utils.generate_surrogate_key` + a `snapshot` model using `strategy: timestamp` on an `updated_at` column. In SQL a MERGE statement achieves the same result.

`dim_product` is treated as **SCD Type 1** (overwrite) since product name changes are rare and historical accuracy on product names is not a business requirement here.

---

## Layer Structure

```
┌─────────────────────────────────────────────────────────────┐
│  SOURCE SYSTEMS  (CRM, billing, e-commerce platform)        │
└──────────────────────────┬──────────────────────────────────┘
                           │ raw ingestion (full/incremental load)
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  STAGING  (stg_*)                                           │
│  • One model per source table                               │
│  • Light casting: strings → dates, normalise column names   │
│  • No joins, no business logic                              │
│  • Materialised as views (cheap, always fresh)              │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  INTERMEDIATE  (int_*)                                      │
│  • Data quality checks + deduplication                      │
│  • Joins that combine staging models                        │
│  • Enrichment (e.g., compute is_active_subscriber)          │
│  • Materialised as tables (transformation cost paid once)   │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  MART  (dim_*, fact_*, rpt_*)                               │
│  • Star schema tables consumed by BI tools                  │
│  • Report-level aggregations (monthly_revenue, etc.)        │
│  • Optimised for query performance (clustering, partitions) │
└─────────────────────────────────────────────────────────────┘
```

The staging → intermediate → mart pattern follows the dbt best-practice conventions and maps directly to the three SQL files in this exercise: `cleaned_orders` is an intermediate model; `customer_summary` and `monthly_revenue` are mart models.

---

## Schema Diagram

```
            ┌────────────────┐
            │   dim_date     │
            │────────────────│
            │ date_sk (PK)   │
            │ full_date      │
            │ year / month / │
            │ quarter / week │
            └───────┬────────┘
                    │
     ┌──────────────┼──────────────┐
     │              │              │
┌────▼────┐   ┌─────▼──────┐  ┌───▼──────────┐
│dim_cust │   │ fact_orders│  │fact_subscript│
│─────────│   │────────────│  │──────────────│
│cust_sk  │◄──│customer_sk │  │customer_sk   │►──┐
│cust_id  │   │order_id    │  │sub_id        │   │
│full_name│   │product_sk  │──►dim_product   │   │
│country  │   │date_sk     │  │start_date_sk │   │
│email    │   │amount      │  │end_date_sk   │   │
│valid_from│  │status      │  │monthly_price │   │
│valid_to │   └────────────┘  │status        │   │
└─────────┘                   └──────────────┘   │
     ▲                                            │
     └────────────────────────────────────────────┘
```
