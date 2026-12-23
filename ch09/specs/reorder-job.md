# Spec: nightly reorder job (reorder_job.py)

Status: approved for 1.8.1 (Chapter 9, issue #231).

## Purpose
Every night at 02:00 UTC, open one purchase order for each active product whose
available stock is below its reorder point and that has no open purchase order.

## Acceptance criteria
- AC-R1: Every active product below its reorder point has exactly one open purchase
  order after a run.
- AC-R2: A run never opens a purchase order for an inactive product.
- AC-R3: Two runs that overlap open at most one purchase order per product.
- AC-R4: Unit cost comes from the supplier quote, in integer cents.
- AC-R5: An order placed while the job runs succeeds. The job never holds the
  database write lock across a network call.
- AC-R6: The job logs "reorder job started" when it begins and "reorder job
  finished" when it ends, with the version, so work in progress is visible.

Tests: code/ch09/pipeline/repo_tests.py covers AC-R3 and AC-R5.
