# Add database query budget reporting and bounded statement observation

Ten operations:
- `validate_budget`
- `remaining_queries`
- `budget_report`
- `assert_query_count`
- `observe_queries`
- `statement_category`
- `observe_categories`
- `query_delta`
- `run_with_budget`
- `assert_no_queries`

Run `python -m pytest -q tests/test_query_budget_diagnostics_20261217.py`. CI pending.
Query categories describe the first SQL keyword, not a SQL parser or security classifier. Statistics do not include SQL text or parameters. Query limits are not transaction rollbacks.
