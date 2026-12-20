# Add optional individual query field size limits and no-store errors

Field budgets are measured on raw encoded query bytes, not decoded values.

Ten regression cases added.

Run `pytest tests/test_security_request_query_budget.py tests/test_security_request_query_budget_b59.py`.
