---
title: SQL Query Agent Environment
emoji: 🗃️
colorFrom: blue
colorTo: green
sdk: docker
app_port: 8000
tags:
  - openenv
pinned: false
---

# SQL Query Agent Environment

A production-grade OpenEnv environment where AI agents learn to write increasingly complex SQL queries against a realistic e-commerce analytics database. The agent receives natural-language analytical questions across **4 difficulty tiers** and iteratively refines SQL queries using execution feedback, partial-credit scoring, and targeted diagnostic hints.

## Motivation

Text-to-SQL is among the most commercially valuable AI applications — every data analyst, BI engineer, and product manager writes SQL daily. This environment models the **real iterative workflow**: write a query → execute → inspect results and errors → refine → repeat. Unlike static benchmarks (Spider, WikiSQL), this environment provides **dense reward signal** suitable for RL training.

## Architecture

**8 interconnected tables** modeling a complete e-commerce platform with customers, products, orders, order line items, reviews, support tickets, marketing campaigns, and campaign conversion tracking. 150+ rows of realistic, internally-consistent seed data.

**9 tasks across 4 difficulty levels** testing progressively advanced SQL skills:

| Difficulty | Tasks | SQL Concepts Required |
|---|---|---|
| **Easy** (2) | Filtering, sorting | `WHERE`, `ORDER BY`, compound predicates |
| **Medium** (3) | Aggregation, multi-table joins | `JOIN`, `GROUP BY`, `HAVING`, `SUM`, `AVG`, `LIMIT`, subqueries |
| **Hard** (2) | Profit margins, correlated analysis | Multiple subqueries, calculated fields, `(unit_price - cost) * qty`, cross-table correlation |
| **Expert** (2) | Time series, marketing ROI | **CTEs** (`WITH...AS`), **window functions** (`LAG()`), month-over-month growth, campaign attribution through junction tables |

## Task Catalog

### Easy 1: VIP Customer Listing
> List all VIP customers with name, country, signup_date. Order by signup_date.

### Easy 2: Active Electronics Products
> Find active Electronics products. Return name, subcategory, price. Order by price descending.

### Medium 1: Top Products by Revenue
> Top 5 products by total revenue from completed orders. Requires 3-table JOIN + GROUP BY + LIMIT.

### Medium 2: Segment-Level Order Analytics
> Per-segment metrics: customer count, order count, average order value. Requires subquery for per-order totals.

### Medium 3: Low-Rated Products
> Products with avg rating < 4.5 and 2+ reviews. Requires GROUP BY + HAVING with two conditions.

### Hard 1: Category Profit Margins
> Profit margin per category using product cost data. Requires `(unit_price - cost) * quantity` calculation + HAVING filter on revenue threshold.

### Hard 2: At-Risk High-Value Customers
> Customers with high/critical support tickets AND low review ratings. Requires 3 correlated subqueries joined to customers + spending aggregation.

### Expert 1: Month-over-Month Revenue Growth
> MoM revenue growth with percentage change. Requires **CTE + LAG() window function** + `strftime()` for month grouping.

### Expert 2: Marketing Campaign ROI
> Calculate ROI per campaign through the conversion attribution chain. Requires **CTE + multi-hop JOIN** (campaigns → conversions → orders → order_items) + ROI percentage.

## Observation Space

| Field | Type | Description |
|---|---|---|
| `task_id` | `str` | Task identifier (e.g. `easy_1`, `expert_2`) |
| `task_description` | `str` | Natural language question |
| `schema_description` | `str` | Full 8-table schema with column types and comments |
| `query_result` | `str` | Formatted result table or error message |
| `query_error` | `bool` | Whether last query had an error |
| `row_count` | `int` | Rows returned |
| `column_names` | `list[str]` | Column names |
| `steps_remaining` | `int` | Steps left (max 10) |
| `current_score` | `float` | Best score so far (0.0–1.0) |
| `hint` | `str` | Diagnostic feedback |
| `previous_queries` | `list[str]` | Last 5 attempted queries |

## Reward Design

Dense, trajectory-aware reward signal (not just binary):

- **Perfect answer** (≥ 0.95): **+1.0**
- **Improvement** over best score: **(improvement + 0.05 bonus)**
- **No improvement**: 0.0
- **SQL syntax error**: **-0.05**
- **Repeated query**: **-0.1**
- Clamped to [-0.2, 1.0]

### Partial-Credit Grading

| Component | Weight | Details |
|---|---|---|
| Column count | 10% | Correct number of output columns |
| Column names | 10% | Exact name match (order-sensitive) |
| Row count | 15% | Correct cardinality |
| Data content | 55% | Jaccard similarity (unordered) or positional match (ordered) |
| Bonus | 10% | Awarded when score ≥ 0.8 |

Order-sensitive grading for tasks requiring specific sort orders.

## Setup

```bash
pip install openenv-core[core]
cd sql_query_env
PYTHONPATH=. uvicorn server.app:app --host 0.0.0.0 --port 8000
```

## Inference

```bash
export API_BASE_URL="https://router.huggingface.co/v1"
export MODEL_NAME="Qwen/Qwen2.5-72B-Instruct"
export HF_TOKEN="hf_..."
python inference.py
```

## Baseline Scores (Qwen2.5-72B-Instruct)

| Task | Difficulty | Score | Steps |
|---|---|---|---|
| easy_1 | Easy | 1.0 | 1 |
| easy_2 | Easy | 1.0 | 1 |
| medium_1 | Medium | 1.0 | 1 |
| medium_2 | Medium | 1.0 | 1 |
| medium_3 | Medium | 1.0 | 1 |
| hard_1 | Hard | 1.0 | 1 |
| hard_2 | Hard | 1.0 | 1-2 |
| expert_1 | Expert | 0.8-1.0 | 2-4 |
| expert_2 | Expert | 0.8-1.0 | 2-4 |

Expert tasks genuinely challenge frontier models requiring CTEs and window functions.

## Project Structure

```
sql_query_env/
├── models.py                     # SQLAction, SQLObservation (Pydantic)
├── tasks.py                      # 8-table schema, 150+ rows, 9 graded tasks
├── client.py                     # WebSocket client
├── inference.py                  # Baseline agent (OpenAI client)
├── openenv.yaml                  # OpenEnv manifest
├── Dockerfile                    # HF Spaces deployment
└── server/
    ├── sql_query_environment.py  # Environment with reward shaping
    └── app.py                    # FastAPI server
```

## License

BSD 3-Clause
