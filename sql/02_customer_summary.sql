-- =============================================================
-- customer_summary
-- Purpose: one row per customer with lifetime order metrics and
--          current subscription status. Suitable as the primary
--          customer-level mart for BI dashboards.
--
-- Transformations applied:
--   1. Concatenate first_name + last_name into full_name.
--   2. Count and sum from cleaned_orders (already deduped, completed,
--      positive amounts) — single source of truth for order metrics.
--   3. LEFT JOIN from customers → orders so customers with zero orders
--      still appear (total_completed_orders = 0, total_revenue = 0).
--   4. is_active_subscriber is TRUE if the customer has at least one
--      subscription with status = 'active'.
--
-- Assumptions:
--   - Revenue is the raw order amount; no currency conversion applied.
--   - A customer can have multiple active subscriptions (e.g., two
--      brands); is_active_subscriber is TRUE if ANY subscription is
--      active regardless of count.
--   - Orphaned orders (C999 etc.) are excluded because they have no
--      matching customer row — the LEFT JOIN drives from customers.
-- =============================================================

create or replace table customer_summary as

with

customers as (
    select
        customer_id,
        first_name || ' ' || last_name as full_name,
        country,
    from read_csv_auto('data/customers.csv')
),

completed_orders as (
    -- Aggregate from cleaned_orders (already deduped, filtered to completed,
    -- positive amounts). Referencing the materialised intermediate table
    -- rather than raw CSV guarantees consistency with cleaned_orders metrics
    -- and avoids re-applying deduplication logic here.
    select
        customer_id,
        count(*) as total_completed_orders,
        round(sum(amount), 2) as total_revenue,
        min(order_date) as first_order_date,
        max(order_date) as last_order_date,
    from cleaned_orders
    group by customer_id
),

active_subs as (
    -- One row per customer who has at least one active subscription.
    select distinct customer_id
    from read_csv_auto('data/subscriptions.csv')
    where status = 'active'
)

select
    c.customer_id,
    c.full_name,
    c.country,
    coalesce(o.total_completed_orders, 0) as total_completed_orders,
    coalesce(o.total_revenue, 0.0)        as total_revenue,
    o.first_order_date,
    o.last_order_date,
    -- Boolean: true when the customer appears in active_subs
    (s.customer_id is not null)           as is_active_subscriber,
from customers c
left join completed_orders o using (customer_id)
left join active_subs s using (customer_id)
order by c.customer_id
;
