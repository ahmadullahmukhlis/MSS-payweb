# Add bounded partial request headers and page assertions

Ten implementation operations:
- `validate_prop_names`
- `validate_version`
- `checked_headers`
- `only_headers`
- `exclude_headers`
- `reset_headers`
- `read_page`
- `assert_props`
- `assert_component`
- `partial_report`

Run `python -m pytest -q tests/test_inertia_partial_test_contracts_20261219.py`. CI pending.

Assertions are for buffered server responses. Required and excluded props do not imply exact equality because always props may be present.
