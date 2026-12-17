# Add OpenAPI contract evolution and compatibility diagnostics

Ten operations:
- `operation_map`
- `added_operations`
- `response_codes`
- `removed_responses`
- `required_parameters`
- `new_required_parameters`
- `required_body_changes`
- `contract_report`
- `breaking_candidates`
- `require_no_detected_breaks`

Run `python -m pytest -q tests/test_openapi_contract_evolution_20261217.py`. CI pending.

Heuristic only; does not resolve references, inherited parameters, schema or security changes.
