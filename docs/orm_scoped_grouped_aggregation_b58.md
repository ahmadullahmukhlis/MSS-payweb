# Preserve scoped aggregate limits and add group non-null counts

NULL sums retain database-native semantics; count includes NULL rows while non_null excludes them.

Ten regression cases.

Run `pytest tests/test_orm_scoped_grouped_aggregation.py tests/test_orm_scoped_grouped_aggregation_b58.py`.
