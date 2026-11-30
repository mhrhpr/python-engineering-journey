# Project 02 — Enterprise Data Platform

**Status:** Phase 1 — implemented local vertical slice  
**Language:** Python 3.12+  
**Database:** SQLite  
**Data:** Synthetic ERP-style customer and order exports  
**Dependencies:** Python standard library only

## 1. Business problem
A business stores customer and sales-order data in an ERP system. Analysts need a reliable, repeatable dataset for reporting, but manual spreadsheet consolidation creates duplicates, inconsistent values, and weak traceability.

This project demonstrates a small but complete workflow:
1. extract customer and order records from CSV exports;
2. validate required fields and business rules;
3. load customers before orders to preserve referential integrity;
4. perform idempotent upserts so reruns do not duplicate records;
5. record rejected rows as data-quality issues;
6. store execution metadata in an ETL run log.

The input data is fictional. It is not a copy of Sepidar, an employer database, or a customer dataset.

## 2. Architecture
```text
Synthetic ERP exports (CSV)
          |
          v
      CSV Extract
          |
          v
  Validation & Transform
   |                 |
   | valid rows      | invalid rows
   v                 v
SQLite warehouse   Quality issue log
   |
   +--> dim_customer
   +--> fact_order
   +--> etl_runs
```
See [docs/architecture.md](docs/architecture.md) for data flow, guarantees, and limitations.

## 3. Repository layout
```text
project_02_enterprise_data_platform/
├── data/raw/                       # synthetic input CSVs
├── data/processed/                 # local SQLite DB (git-ignored)
├── docs/architecture.md
├── src/enterprise_data_platform/
│   ├── extract.py                  # CSV reading and schema checks
│   ├── transform.py                # typed records and validation rules
│   ├── database.py                 # SQLite connection and DDL
│   ├── load.py                     # idempotent SQL upserts
│   └── pipeline.py                 # orchestration and CLI
└── tests/test_pipeline.py
```

## 4. Run locally
From this directory.

PowerShell:
```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
python -m enterprise_data_platform.pipeline
```

macOS / Linux:
```bash
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m enterprise_data_platform.pipeline
```

The default database is created at `data/processed/enterprise_warehouse.sqlite`. It is intentionally excluded from Git.

Override paths:
```bash
PYTHONPATH=src python -m enterprise_data_platform.pipeline --data-dir data/raw --database data/processed/demo.sqlite
```

## 5. Data model
### `dim_customer`
One current row per customer: stable customer key, customer name, segment, region, source update timestamp in UTC, and the ETL run that last changed it.

### `fact_order`
One current row per order: stable order key, customer foreign key, order date, status, amount in integer EUR cents, source update timestamp, and last load run.

The first version deliberately supports EUR with two decimal places. Multi-currency minor-unit rules are not implemented yet.

### `etl_runs` and `data_quality_issues`
These tables make pipeline execution and rejected rows observable: when did a run start, did it succeed, how many records were read, and why was a row rejected?

## 6. Implemented engineering guarantees
- **Idempotency:** rerunning unchanged input does not create duplicate customers or orders.
- **Incremental-style upsert:** an incoming record updates a target row only when its source timestamp is newer.
- **Referential integrity:** an order is loaded only when its customer exists.
- **Data-quality traceability:** invalid rows are recorded with source file, row number, record key, field, issue code, and explanation.
- **Transaction boundary:** each load is committed as one database transaction.
- **No secrets:** no API key or external service is required.

## 7. Known limitations
This is a portfolio Phase 1, not a production-ready enterprise platform:
- input is CSV rather than a live ERP connection;
- no scheduler or distributed orchestration yet;
- no row-level access-control layer;
- EUR is the only supported currency;
- no automatic source schema evolution;
- SQLite is used to keep the project easy to run; PostgreSQL is a planned next step.

## 8. Next engineering milestones
1. Add unit tests for every validation rule and loader.
2. Add structured logging and a run summary.
3. Add a source watermark / CDC strategy with documented deletion semantics.
4. Add dbt models and data tests.
5. Add Airflow orchestration.
6. Add PostgreSQL, Docker Compose, and GitHub Actions CI.
7. Add a read-only ERP connector behind a source adapter.
8. Add performance measurements on a documented synthetic dataset.

## 9. Interview talking points
Be prepared to explain:
- why source timestamps are normalized to UTC;
- why stable business keys are used;
- how the upsert prevents stale updates;
- why customers are loaded before orders;
- which failures reject a row and which abort the whole run;
- what changes when the target moves from SQLite to PostgreSQL;
- how to handle deletes, late-arriving records, and schema changes.

A technology is not considered implemented just because it appears in the roadmap. The status above reflects only the current CSV-to-SQLite implementation.
