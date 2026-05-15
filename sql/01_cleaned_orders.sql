-- =============================================================
-- cleaned_orders
-- Purpose: production-ready orders dataset for analytics use.
--
-- Transformations applied:
--   1. Keep only `completed` orders (cancelled/refunded excluded).
--   2. Deduplicate exact duplicate rows using ROW_NUMBER — an order_id
--      appearing more than once with identical data is a raw-layer
--      ingestion duplicate and only the first occurrence is kept.
--   3. Exclude rows where amount <= 0 (negative/zero values are data
--      entry errors with no business meaning for a completed sale).
--   4. Add order_month (YYYY-MM) for downstream time-series analysis.
--
-- Assumptions:
--   - "Duplicate" means all six fields are identical. An order_id
--     appearing twice with *different* amounts would indicate a data
--     integrity problem that should be escalated rather than silently
--     dropped — this query does NOT handle that case.
--   - Orphaned orders (customer_id not in customers) are not removed
--     here; referential integrity is validated separately (see
--     docs/data_quality.md).
-- =============================================================

create or replace table cleaned_orders as

with

raw as (
    select *
    from read_csv_auto('data/orders.csv')
),

deduped as (
    -- Assign row number within each group of identical rows.
    -- rn = 1 keeps exactly one copy of each duplicate.
    select
        order_id,
        customer_id,
        cast(order_date as date) as order_date,
        product_name,
        amount,
        status,
        row_number() over (
            partition by order_id, customer_id, order_date, product_name, amount, status
            order by (select null)   -- order within duplicates is arbitrary
        ) as rn,
    from raw
),

completed as (
    -- Restrict to completed orders and drop duplicate rows
    select
        order_id,
        customer_id,
        order_date,
        product_name,
        amount,
        status,
    from deduped
    where status = 'completed'
      and rn = 1
),

valid_amounts as (
    -- Drop rows where amount is zero or negative
    select
        order_id,
        customer_id,
        order_date,
        product_name,
        amount,
        status,
        -- YYYY-MM string used as the canonical month grain throughout marts
        strftime(order_date, '%Y-%m') as order_month,
    from completed
    where amount > 0
)

select * from valid_amounts
;
