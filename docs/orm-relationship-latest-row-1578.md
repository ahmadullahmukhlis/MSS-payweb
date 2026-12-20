# orm-relationship-latest-row

Select the latest related row per parent using a window function. Requires a database with window-function support and non-null ordering columns with a unique tie-breaker. Supply authorization predicates before ranking.

Import from `pyweb.orm_relationship_latest_row`. Run `python -m pytest tests/test_orm_relationship_latest_row_1578.py`.
