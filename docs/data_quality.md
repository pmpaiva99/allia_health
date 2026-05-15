# Part 4 – Data Quality & Engineering Thinking

The following checks represent the minimum production-grade validation layer for this dataset. In a dbt project these would be implemented as `dbt test` assertions (built-in or `dbt_expectations`); in a standalone pipeline they would run as Python assertions or SQL queries that raise alerts on failure.

---

## Check 1: Null Validation on Required Fields

**What it tests:**  
Every column declared as NOT NULL in the schema must have no null values. For this dataset: `order_id`, `customer_id`, `order_date`, `amount`, and `status` in `orders`; `subscription_id`, `customer_id`, `start_date`, `monthly_price`, and `status` in `subscriptions`.

```sql
-- Example: detect nulls in orders required fields
select count(*) as null_count
from orders
where order_id is null
   or customer_id is null
   or order_date is null
   or amount is null
   or status is null;
-- Expected result: 0
```

**Why it matters:**  
Null values in required fields break downstream aggregations silently. A null `amount` on a `completed` order means that order is excluded from revenue totals without any error — it is the worst kind of data quality failure because it produces wrong numbers without raising an exception.

---

## Check 2: Referential Integrity — Orders → Customers

**What it tests:**  
Every `customer_id` in `orders` must exist in `customers`. Orders referencing deleted or unknown customers are orphaned records.

```sql
-- Detect orphaned orders
select o.order_id, o.customer_id
from orders o
left join customers c using (customer_id)
where c.customer_id is null;
-- Expected result: 0 rows
```

**Why it matters:**  
Orphaned orders appear in revenue totals but cannot be attributed to any customer, making the `customer_summary` table inconsistent with the `monthly_revenue` table. In a subscription business this also means churn and LTV calculations are wrong. In our synthetic dataset this is deliberately violated by the C999 order.

---

## Check 3: Duplicate Detection

**What it tests:**  
Each `order_id` should appear exactly once in the raw orders table. Exact duplicate rows (same `order_id` and all fields) indicate double-ingestion from the source system.

```sql
-- Detect duplicate order_ids
select order_id, count(*) as occurrences
from orders
group by order_id
having count(*) > 1;
-- Expected result: 0 rows
```

**Why it matters:**  
Duplicate rows inflate order counts and revenue figures. A 1% duplication rate on a £10M revenue dataset overstates revenue by £100K. This is especially damaging for invoicing and financial reporting. Our synthetic dataset contains one deliberate duplicate (O0006).

---

## Check 4: Revenue Validation — Completed Orders Must Have Positive Amounts

**What it tests:**  
Any order with `status = 'completed'` must have `amount > 0`. Negative or zero amounts on completed orders indicate data entry errors or system bugs.

```sql
-- Detect completed orders with invalid amounts
select order_id, customer_id, amount, status
from orders
where status = 'completed'
  and amount <= 0;
-- Expected result: 0 rows
```

**Why it matters:**  
A negative `amount` on a completed order reduces revenue totals incorrectly. It can masquerade as a refund but without the `refunded` status, making reconciliation against payment processor data impossible. This is a common failure mode when payment gateway webhooks are mis-mapped during integration. Our dataset includes one deliberate example (amount = -10.00).

---

## Check 5: Subscription Date Consistency

**What it tests:**  
For any subscription where `end_date` is not null, `end_date` must be greater than or equal to `start_date`. Additionally, `active` subscriptions must have a null `end_date`.

```sql
-- Detect subscriptions with end_date before start_date
select subscription_id, start_date, end_date, status
from subscriptions
where end_date is not null
  and end_date < start_date;
-- Expected result: 0 rows

-- Detect active subscriptions that incorrectly have an end_date set
select subscription_id, status, end_date
from subscriptions
where status = 'active'
  and end_date is not null;
-- Expected result: 0 rows
```

**Why it matters:**  
An `end_date < start_date` produces a negative subscription duration, breaking churn rate and average subscription length calculations. The `active` + `end_date` combination is logically contradictory and would cause double-counting in MRR (Monthly Recurring Revenue) models. These inconsistencies typically arise from timezone mishandling or bugs in cancellation workflows. Our dataset contains one deliberate example (S100).

---

## Check 6: Subscription Status Vocabulary (Accepted Values)

**What it tests:**  
`status` fields must only contain values from the defined vocabulary: `completed`, `cancelled`, `refunded` for orders; `active`, `cancelled`, `expired` for subscriptions. Any unknown value suggests a schema migration or ETL bug.

```sql
-- Detect unexpected order statuses
select distinct status
from orders
where status not in ('completed', 'cancelled', 'refunded');
-- Expected result: 0 rows

-- Detect unexpected subscription statuses
select distinct status
from subscriptions
where status not in ('active', 'cancelled', 'expired');
-- Expected result: 0 rows
```

**Why it matters:**  
An unexpected status (e.g., `'complete'` from a new API version, or `'CANCELLED'` from a case-sensitive migration) causes those records to fall through all `WHERE status = 'completed'` filters silently. Revenue and subscription count metrics become understated with no error raised.

---

## Check 7: Row Count Anomaly Detection

**What it tests:**  
The number of new rows ingested in each daily load is compared against a rolling baseline. A load that is more than 2 standard deviations above or below the 30-day rolling average is flagged.

```sql
-- Example: flag today's order ingestion if it deviates >2σ from the 30-day mean
with daily_counts as (
    select
        cast(order_date as date) as load_date,
        count(*) as row_count,
    from orders
    group by load_date
),

stats as (
    select
        avg(row_count) as mean_count,
        stddev(row_count) as std_count,
    from daily_counts
    where load_date >= current_date - interval '30 days'
)

select
    d.load_date,
    d.row_count,
    s.mean_count,
    s.std_count,
    abs(d.row_count - s.mean_count) / nullif(s.std_count, 0) as z_score,
from daily_counts d, stats s
where d.load_date = current_date
  and abs(d.row_count - s.mean_count) > 2 * s.std_count;
-- Expected result: 0 rows on a normal ingestion day
```

**Why it matters:**  
Numeric validation checks (nulls, negative amounts) only catch *content* errors. Volume checks catch *structural* failures: a silent truncation in the ETL that delivers 10 rows instead of 10,000, or a runaway insert that duplicates an entire day's worth of data. These are the failure modes most likely to go undetected until a stakeholder notices that "the dashboard looks wrong." A 2σ threshold catches genuine anomalies while tolerating normal weekend/holiday dips.

---

## Summary Table

| Check | Table(s) | Severity | Failure Action |
|---|---|---|---|
| Null required fields | orders, subscriptions | Critical | Block pipeline, alert on-call |
| Referential integrity | orders → customers | High | Quarantine orphan rows, alert |
| Duplicate order_ids | orders | High | Deduplicate in staging, alert |
| Negative completed amounts | orders | High | Quarantine rows, alert |
| Subscription date consistency | subscriptions | High | Quarantine rows, alert |
| Status vocabulary | orders, subscriptions | Medium | Log warning, flag for review |
| Row count anomaly | orders, subscriptions | High | Alert on-call, pause promotion |
