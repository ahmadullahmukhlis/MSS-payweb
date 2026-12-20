# Add schema check constraint inventories and expression drift detection

Ten operations:
- `named_checks`
- `unnamed_checks`
- `missing_checks`
- `extra_checks`
- `expression_mismatches`
- `constraint_changes`
- `check_summary`
- `check_report`
- `require_expressions`
- `require_named_checks`

Run `python -m pytest -q tests/test_check_constraint_contracts_20261217.py`. CI pending.
Expressions are compared literally, not for semantic equivalence.
