# Architecture — Enterprise Data Platform (Phase 1)

## 1. Scope
This document describes the implemented Phase 1 vertical slice. It does not claim that a live ERP connector, cloud deployment, or distributed scheduler exists.

## 2. Data flow
1. **Extract:** `extract.py` reads UTF-8 CSV files and checks their headers.
2. **Transform:** `transform.py` validates required values, parses timestamps and dates, checks order status, and converts EUR amounts to integer cents.
3. **Load:** `load.py` writes customer and order records with SQLite `INSERT ... ON CONFLICT DO UPDATE`.
4. **Observe:** `etl_runs` records run status and counts; `data_quality_issues` stores rejected rows.
5. **Serve:** the relational tables are ready for downstream SQL queries and BI tools.

## 3. Why customers load before orders
Orders reference customers. The pipeline first upserts valid customers, then checks that each order's customer exists in the target dimension. Orders with unknown customers are rejected and logged rather than inserted with broken references.

## 4. Idempotency and stale updates
Each customer and order has a stable key. The loader updates a row only when the incoming `source_updated_at` timestamp is newer than the stored timestamp.

Consequences:
- rerunning unchanged input does not duplicate records;
- an older source extract cannot overwrite newer target data;
- a newer source record updates the target row.

This is an upsert strategy, not a complete CDC implementation. Deletes and hard-deleted source records are not handled in Phase 1.

## 5. Data quality rules
| Entity | Rule | Action |
|---|---|---|
| Customer | ID, name, segment, region, timestamp required | reject row |
| Customer | duplicate ID in one extract | reject later duplicate |
| Order | ID, customer ID, date, status, amount, currency, timestamp required | reject row |
| Order | status must be pending/completed/cancelled/returned | reject row |
| Order | amount must be finite, non-negative, and have at most 2 decimal places | reject row |
| Order | currency must be EUR in Phase 1 | reject row |
| Order | referenced customer must exist | reject row |

A missing required CSV column is a file-level contract failure and aborts the run. A bad value in an individual row is a row-level quality issue and does not prevent other valid rows from loading.

## 6. Transaction and failure behavior
A run is first written with status `running`. The data load, quality issue writes, and successful run summary are committed in one transaction. If the load fails, the data transaction is rolled back and the run is marked `failed` separately.

The pipeline does not silently swallow database exceptions.

## 7. Security
- Input rows are synthetic and contain no personal or employer-confidential data.
- The SQLite database is a local runtime artifact and is git-ignored.
- A real ERP adapter should use a read-only database account or a controlled replica.
- Credentials must be supplied through environment/secret management, never committed to Git.
- Production use would require access control, backup/restore, monitoring, retention rules, and security review.

## 8. Architectural decisions
| Decision | Rationale | Revisit when |
|---|---|---|
| Python standard library only | easy local execution and transparent fundamentals | a real integration justifies dependencies |
| SQLite target | portable first vertical slice | concurrent writers or production deployment require PostgreSQL |
| CSV source adapter | deterministic, reproducible test input | a real ERP/API connector is approved |
| integer EUR cents | exact money arithmetic in SQLite | multiple currencies require currency-specific minor-unit metadata |
| stable source keys | repeatable upsert | upstream identifiers are not stable |
