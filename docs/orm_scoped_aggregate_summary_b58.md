# Preserve limited aggregate scopes and add optional average and null counts

Database-native average and sum semantics apply, including NULL on empty input.

Ten regression cases.

Run `pytest tests/test_orm_scoped_aggregate_summary.py tests/test_orm_scoped_aggregate_summary_b58.py`.
