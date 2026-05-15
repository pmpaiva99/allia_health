# Part 5 – Engineering Practices

## Version Control

All SQL transformations, Python scripts, and documentation live in a **Git repository**. The branching strategy follows trunk-based development:

- `main` is the production branch. Direct commits are blocked; all changes go through pull requests.
- Feature branches are short-lived (`feat/add-monthly-revenue-model`, `fix/dedup-orders`).
- Each PR must pass CI checks before merging (linting, tests, dbt compile).

In a dbt project, the repo structure mirrors the layer architecture:

```
models/
  staging/
    stg_customers.sql
    stg_orders.sql
    stg_subscriptions.sql
  intermediate/
    int_orders_cleaned.sql
  marts/
    customer_summary.sql
    monthly_revenue.sql
  schema.yml          ← column descriptions + dbt tests
```

`schema.yml` serves as the single source of truth for column definitions and inline data quality tests, making documentation and validation inseparable from the code itself.

---

## Deployment in Production

The pipeline runs on a **scheduled orchestrator** (Airflow, Prefect, or dbt Cloud's native scheduler):

1. **Ingestion job** — pulls raw data from source systems (CRM, billing API) into the warehouse staging schema. Typically incremental (append new records) using a `created_at` or `updated_at` watermark.
2. **Transformation job** — runs `dbt run` to execute staging → intermediate → mart models in dependency order.
3. **Test job** — runs `dbt test` immediately after. On failure, downstream mart tables are **not promoted** and stakeholders are alerted.

Environment promotion follows: `dev` → `staging` → `prod`. dbt environments are configured with separate target schemas (`dev_<user>`, `staging`, `prod`) so a developer's experimental models never pollute production tables.

---

## Incremental Models & Idempotency

In production, running a full table scan on every pipeline execution is too slow and too expensive once data grows beyond a few million rows. Transformation models should be **incremental** and **idempotent** — re-running them on the same input must produce the same output, with no double-counting.

**Incremental strategy (dbt):**

```yaml
# models/intermediate/int_orders_cleaned.sql
{{ config(
    materialized='incremental',
    unique_key='order_id',
    on_schema_change='sync_all_columns'
) }}

select ...
from {{ source('raw', 'orders') }}
{% if is_incremental() %}
  -- Only process rows newer than the latest record already in the model.
  -- This watermark relies on order_date being set at insert time, not update time.
  where order_date > (select max(order_date) from {{ this }})
{% endif %}
```

Setting `unique_key='order_id'` tells dbt to `MERGE` (upsert) rather than append, so a late-arriving or corrected record for an existing `order_id` updates the existing row instead of creating a duplicate.

**Idempotency contract:** Every model must produce the same output whether run once or ten times on the same watermark. For mart tables that use `INSERT OVERWRITE` (e.g., partitioned by month in BigQuery), overwriting the partition is the idempotency mechanism — re-running replaces the partition cleanly rather than appending to it.

**Backfill strategy:** When schema changes or logic corrections require a full historical rerun, set `dbt run --full-refresh` to drop and rebuild all incremental models from scratch. Backfills should run in a separate `dbt run` target (not the scheduled job) to avoid blocking the nightly load.

---

## Monitoring Pipeline Failures

Three layers of observability:

**1. Orchestrator-level alerting**  
Airflow/Prefect send a Slack/PagerDuty alert on any DAG task failure. The alert includes the task name, error message, and a link to the run logs.

**2. dbt test failures**  
Failed dbt tests produce a structured JSON report. A post-run step parses this and posts a summary to a `#data-quality` Slack channel, distinguishing between `warn` severity (log only) and `error` severity (block + alert).

**3. Data freshness monitoring**  
dbt's `source freshness` command checks that source tables have been updated within an expected window (e.g., `orders` should have rows loaded within the last 25 hours). A stale source triggers an alert before any downstream model runs, so failures are caught at ingestion rather than discovered by an analyst the next morning.

For production, **Grafana + dbt artifacts** or a dedicated tool like **Elementary Data** provides a dashboard of test pass rates, row count trends, and model run times — enabling proactive detection of data drift before it reaches dashboards.

---

## Documenting Transformations

Documentation lives as close to the code as possible:

**SQL/dbt models** — every model has a `description` in `schema.yml` explaining its purpose, grain, and key assumptions. Every column has a description for non-obvious fields.

```yaml
models:
  - name: customer_summary
    description: >
      One row per customer with lifetime order metrics and current
      subscription status. Customers with no orders are included
      (total_revenue = 0). Revenue excludes cancelled/refunded orders.
    columns:
      - name: is_active_subscriber
        description: >
          True if the customer has at least one subscription with
          status = 'active' at the time of last model run.
```

**Inline SQL comments** — used sparingly for non-obvious logic (e.g., the ROW_NUMBER deduplication strategy, or why a particular filter is applied at staging vs. intermediate).

**A data dictionary** — generated automatically from `dbt docs generate` and hosted at an internal URL, so analysts can self-serve without pinging the data team.

**Runbooks** — for each pipeline, a short Markdown file in `docs/runbooks/` describes: what the pipeline does, how to trigger a backfill, and how to investigate common failure modes. This file is updated whenever a new failure mode is discovered in production.
