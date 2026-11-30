# Previous Work Inventory — Python and Data Engineering

This document distinguishes code found in the connected GitHub account from projects that currently contain architecture or planning documents only.

## Included in this repository

### 1. Sales Analyzer
Path: [learning/project_01_sales_analyzer](../learning/project_01_sales_analyzer/README.md)

- The original CSV aggregation script was found in GitHub and preserved as `original_main.py`.
- The current `main.py` is a documented refactor with validation, `Decimal`, type hints, and separate functions.
- This is a beginner project, not evidence of production data-engineering experience.

### 2. Enterprise Data Platform
Path: [learning/project_02_enterprise_data_platform](../learning/project_02_enterprise_data_platform/README.md)

- Added as a new, runnable portfolio project.
- Uses synthetic ERP-style customer/order CSV files and SQLite.
- Implements extraction, validation, idempotent upserts, data-quality issue logging, run metadata, and tests.
- It does not connect to a real employer ERP.

## Related existing repositories (kept in their own source of truth)

### HRMS Platform
Repository: https://github.com/mhrhpr/hrms-platform

The repository contains HRMS database architecture and decision records, plus SQL migrations under `supabase/migrations`. These files remain in their original repository because they belong to a separate HRMS product and should not be copied blindly into a generic data-engineering project.

### OMIND Mobility Intelligence
Repository: https://github.com/mhrhpr/MOBILITY_LOGISTIC

The repository contains a detailed architecture and project-structure specification for an end-to-end mobility data/AI system. At the time of this inventory, the Python package folders were mostly scaffolding; this should be described as architecture work, not as a completed runnable pipeline.

### World Cup Data Pipeline
Repository: https://github.com/mhrhpr/worldcup-2026-data-pipeline

The repository currently has a minimal README and license in the inspected tree. No executable pipeline code was found in that tree, so it is not counted as a completed project.

### Python Engineering Journey
This repository also contains the personal portfolio site and the learning projects listed above.

## Retrieval boundary
The connected GitHub account and the user's searchable Library were inspected. The exact source code that was available in GitHub has been retained or linked above. Code that existed only in unrecorded past chat messages and was not present in the accessible repositories or files cannot be reproduced verbatim with confidence; it should be added when its original file or source is available.

## Privacy and evidence rules
- Do not commit real employee, payroll, medical, customer, or ERP records.
- Use synthetic fixtures for public demonstrations.
- Keep secrets in local environment variables or a secrets manager.
- Do not claim a project is production-ready unless deployment, monitoring, access controls, backup/restore, and operational testing have actually been completed.
