-- =============================================================
-- monthly_revenue
-- Purpose: one row per calendar month with aggregate revenue KPIs.
--          Intended as the primary time-series metric mart for BI
--          dashboards and subscription performance reporting.
--
-- Transformations applied:
--   1. Filter to completed orders with positive amounts (same rules
--      as cleaned_orders and customer_summary for consistency).
--   2. Group by YYYY-MM month string.
--   3. Compute total_revenue, unique_customers, average_order_value.
--
-- Assumptions:
--   - A customer placing 3 orders in a month counts as 1 unique_customer
--     for that month (COUNT DISTINCT on customer_id).
--   - average_order_value is the mean order amount, not total_revenue /
--     unique_customers. This is the standard e-commerce AOV definition.
--   - Months with zero completed orders do not appear in the output
--     (no date-spine applied here; add one if gaps must be surfaced).
-- =============================================================

create or replace table monthly_revenue as

with

completed as (
    select
        customer_id,
        amount,
        -- Derive the month grain the same way as cleaned_orders
        strftime(cast(order_date as date), '%Y-%m') as order_month,
    from read_csv_auto('data/orders.csv')
    where status = 'completed'
      and amount > 0
)

select
    order_month,
    round(sum(amount), 2)         as total_revenue,
    count(distinct customer_id)   as unique_customers,
    round(avg(amount), 2)         as average_order_value,
from completed
group by order_month
order by order_month
;
