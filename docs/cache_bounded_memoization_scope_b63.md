# Add scoped memoization cycle detection and bounded bulk loading

MemoScope is synchronous and intended for one request or task. Bulk loader failures may leave already loaded values.

Ten regression cases.

Run `pytest tests/test_cache_bounded_memoization_scope.py tests/test_cache_bounded_memoization_scope_b63.py`.
