# Advanced query selection

The Query facade supports twelve additional methods:

- when(condition, callback, otherwise=None) and unless(condition, callback, otherwise=None): conditional composition; callbacks must return a Query for the same model and session.
- where_all(*expressions), where_none(*expressions): grouped SQL predicates. SQL NULL uses standard three-valued logic.
- where_column(left, comparison, right): comparison of two mapped columns.
- where_date(column, day), where_year(column, year): calendar ranges for date and datetime columns. Datetime boundaries are naive; use a consistent database/session timezone and explicit aware ranges for timezone-sensitive applications.
- latest(column='created_at'), oldest(column='created_at'): replace existing ordering.
- doesnt_exist(): negated existence query.
- find_many(identities): scoped lookup of up to 500 single-column primary keys; ordering is determined by the query.
- simple_page(page=1, per_page=20): fetch one extra row to detect the next page without a count query. Supply a deterministic unique order and an unpaginated query.

All helpers retain root query scopes and soft-delete behavior. They do not enforce application authorization.

Run regression tests with python -m pytest -q tests/test_query_selection.py.
