Technical Exercise – Data Engineer 
Allia Health Group

Overview
Thank you for your interest in the Data Engineer role at Allia Health Group.
This technical exercise is designed to evaluate:
SQL proficiency


Data transformation and modeling skills


Understanding of ETL/ELT processes


Data quality awareness


Clarity of documentation and assumptions


You are expected to generate your own sample data and clearly document any assumptions you make.
We are not looking for perfection. We are looking for structured thinking, correctness, and clarity.
Estimated time: 3–5 hours.

Scenario
Allia Health Group operates multiple wellness brands offering subscription-based health products and one-time purchases.
You are tasked with designing and preparing a foundational dataset to support:
Analytics & BI reporting


Subscription performance analysis


Revenue tracking


Future AI use cases


You will simulate raw operational data and transform it into analytics-ready datasets.

Part 1 – Data Simulation 
You must generate your own synthetic dataset using Python.
Your Python script should generate and export three CSV files:
customers.csv


orders.csv


subscriptions.csv


Your script must be reproducible (e.g., set a random seed).
Use realistic assumptions and document them clearly.
1. Customers
Table: customers
Suggested fields (you may expand if justified):
customer_id


first_name


last_name


email


created_at


country


Minimum size: 50+ customers


2. Orders
Table: orders
Suggested fields:
order_id


customer_id


order_date


product_name


amount


status (completed, cancelled, refunded)


Minimum size: 200+ orders
Include:
Multiple orders per customer


Different statuses


At least some realistic data issues (see below)



3. Subscriptions
Table: subscriptions
Suggested fields:
subscription_id


customer_id


start_date


end_date (nullable)


monthly_price


status (active, cancelled, expired)


Minimum size: 75+ subscriptions
Include:
Some active subscriptions


Some cancelled subscriptions


Some expired subscriptions



Required Data Imperfections
Your dataset must intentionally include realistic issues such as:
Duplicate records


Null values in non-critical fields


A negative or zero monetary value


An order referencing a non-existent customer


A subscription with inconsistent dates


Clearly document:
Which issues you introduced


Why they matter in real-world systems



Part 2 – SQL Transformations
Using SQL (BigQuery, PostgreSQL, Snowflake, SQLite, etc.), complete the following tasks.
Add comments to your queries.

1. Cleaned Orders Dataset
Create a cleaned_orders table that:
Includes only completed orders


Removes duplicates


Ensures monetary values are valid


Adds order_month (YYYY-MM format)


Explain your logic and assumptions.

2. Customer Summary Table (One Row Per Customer)
Create a customer_summary table with:
customer_id


full_name


country


total_completed_orders


total_revenue


first_order_date


last_order_date


is_active_subscriber (true/false)


Ensure:
Revenue excludes cancelled/refunded orders


Customers with no orders still appear



3. Monthly Revenue Metrics
Create a query that returns:
order_month


total_revenue


unique_customers


average_order_value


Make sure calculations are logically correct.



Part 3 – Data Modeling (Conceptual)
In 1–2 pages (Markdown or PDF), explain:
How you would model this in a data warehouse.


Whether you would use a star schema or another approach.


What would be your fact table(s).


What would be your dimension table(s).


How you would handle slowly changing dimensions.


How you would structure staging, intermediate, and mart layers.


A simple diagram is optional but appreciated.

Part 4 – Data Quality & Engineering Thinking
List at least 5 production-level data quality checks you would implement.
Examples:
Null validation


Referential integrity checks


Duplicate detection


Revenue validation rules


Subscription status consistency


For each check:
Describe what it tests


Explain why it matters



Part 5 – Engineering Practices
Briefly describe:
How you would version control this work


How you would deploy it in production


How you would monitor failures in pipelines


How you would document transformations


Keep this section concise but thoughtful.

Deliverables
Please submit:
Python script(s) used to generate data


Generated dataset files (CSV or SQL inserts)


SQL files


A short explanation document (Markdown or PDF)


A README explaining how to run your solution
