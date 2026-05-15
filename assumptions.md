# Assumptions & Intentional Data Imperfections

This document records every modelling assumption and every deliberate data imperfection introduced into the synthetic dataset, as required by the exercise brief.

---

## Data Generation Assumptions

### Customers (75 rows)

- Customer IDs are sequential strings: `C001`–`C075`.
- `created_at` is uniformly distributed between 2022-01-01 and 2024-12-31.
- Countries are drawn from: GB, US, IE, AU, CA — representative of a UK-based wellness brand with international customers.
- Email addresses are randomly generated (Faker library); they are not derived from names to avoid PII patterns.
- No `phone` field was added; the exercise schema does not require it and including it without a clear use case violates YAGNI.

### Orders (301 rows)

- Order IDs are sequential strings: `O0001`–`O0301`.
- Each order's `order_date` is on or after the placing customer's `created_at` — customers cannot place orders before they exist.
- Order amounts are uniformly distributed between £10.00 and £200.00, reflecting realistic health product prices.
- Status distribution (approximate): 70% completed, 20% cancelled, 10% refunded — modelling a healthy subscription business with some expected churn/refunds.
- Products are drawn from a fixed catalogue of 5 items to allow meaningful aggregation by product.
- The date range for orders extends to 2025-03-31, allowing some 2025 data for the monthly metrics query.

### Subscriptions (100 rows)

- Subscription IDs are sequential strings: `S001`–`S100`.
- A customer can have multiple subscriptions (e.g., one per wellness brand).
- Status distribution (approximate): 40% active, 35% cancelled, 25% expired.
- `active` subscriptions have a null `end_date` — an open-ended subscription has no known end date.
- `expired` subscriptions have an `end_date` on or before 2024-12-31 (they have definitively ended before the data extraction date).
- `monthly_price` is drawn from: £9.99, £19.99, £29.99, £49.99 — a typical four-tier subscription pricing model.

---

## Intentional Data Imperfections

The following five imperfections were deliberately introduced to test data quality handling. Each is documented with its location in the data, the type of issue, and its real-world significance.

---

### Imperfection 1 — Duplicate Order Row

**Location:** `orders.csv` — `order_id O0006` appears twice with identical values in all columns.

**Type:** Exact duplicate record (all fields match).

**Why it matters in production:**  
Double-ingestion from a source system (e.g., a webhook firing twice, an idempotency bug in the ETL pipeline) is one of the most common raw-data issues. Without deduplication in the staging or intermediate layer, every downstream metric — order counts, revenue totals, customer LTV — is overstated. A 1% duplicate rate on £10M annual revenue silently inflates figures by £100K.

**How it is handled:** The `cleaned_orders` SQL uses `ROW_NUMBER() OVER (PARTITION BY order_id, ...)` to retain exactly one copy.

---

### Imperfection 2 — Null Country on ~5 Customers

**Location:** `customers.csv` — customers `C010`, `C023`, `C045`, `C058`, `C071` have `country = NULL`.

**Type:** Null value in a non-critical field.

**Why it matters in production:**  
Geographic segmentation is a core dimension in health/wellness analytics (regulatory requirements differ by country; marketing spend is allocated by region). A null `country` means those customers are excluded from country-level dashboards or grouped incorrectly into an "Unknown" bucket. Depending on the BI tool, they may silently disappear from totals that filter on country.

**How it is handled:** `customer_summary` surfaces the null `country` as-is. A production pipeline would impute from billing address or flag for CRM enrichment.

---

### Imperfection 3 — Negative Order Amount

**Location:** `orders.csv` — one order (near the end of the file) has `amount = -10.00` with `status = 'completed'`.

**Type:** Invalid monetary value — negative amount on a completed sale.

**Why it matters in production:**  
Negative amounts on completed orders reduce revenue totals and can indicate mis-mapped payment gateway events (e.g., a refund event incorrectly creating a new "completed" order rather than updating the existing one's status to "refunded"). They are particularly dangerous because they pass most simple null checks and only reveal themselves in revenue reconciliation against payment processor statements.

**How it is handled:** `cleaned_orders` and `customer_summary` both apply `WHERE amount > 0`. The `data_quality.md` check flags this explicitly.

---

### Imperfection 4 — Order Referencing Non-Existent Customer

**Location:** `orders.csv` — one order has `customer_id = 'C999'`, which does not exist in `customers.csv`.

**Type:** Referential integrity violation.

**Why it matters in production:**  
An orphaned order cannot be attributed to a customer, breaking LTV calculations, cohort analysis, and any join between orders and customers. This happens in production when: a customer is hard-deleted from the CRM without cascading to order history; an order is created for a guest checkout that never converted to a registered account; or different systems use different customer ID formats.

**How it is handled:** The referential integrity check in `data_quality.md` catches this. In `customer_summary`, the orphaned order is excluded because the query drives from `customers` via LEFT JOIN — a deliberate design decision that prevents orphaned orders from creating phantom customer rows.

---

### Imperfection 5 — Subscription with end_date Before start_date

**Location:** `subscriptions.csv` — subscription `S100` has `start_date = 2024-06-01` and `end_date = 2024-03-01` (end is 3 months before start).

**Type:** Logically impossible date range.

**Why it matters in production:**  
An `end_date < start_date` produces a negative subscription duration, causing churn rate and average subscription length calculations to underflow. It also corrupts any active subscriber count at a point in time if the check is `WHERE start_date <= :date AND (end_date IS NULL OR end_date >= :date)`. This pattern typically arises from timezone bugs in cancellation webhooks or from data migrations where timestamps were converted incorrectly.

**How it is handled:** The subscription consistency check in `data_quality.md` detects this. The `customer_summary` query counts `S100`'s customer (`C001`) as not an active subscriber (correct — the subscription has `status = 'expired'`), so this imperfection does not corrupt the mart output in this case.
