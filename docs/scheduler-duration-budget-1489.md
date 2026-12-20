# Scheduler duration budget

Use `DurationBudget` with nonnegative elapsed and estimated timedeltas from a monotonic clock. It computes remaining capacity and admission decisions but does not interrupt running tasks. Run `python -m pytest tests/test_scheduler_duration_budget_1489.py`.
