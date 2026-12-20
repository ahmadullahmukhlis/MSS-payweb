# Add structured problem responses and validation error contracts

Ten implemented operations:
- `validation_problem`
- `authentication_problem`
- `authorization_problem`
- `missing_resource_problem`
- `conflict_problem`
- `precondition_problem`
- `rate_limit_problem`
- `service_unavailable_problem`
- `method_problem`
- `problem_with_trace`

Run `python -m pytest -q tests/test_problem_response_contracts_20261217.py`. CI pending.
