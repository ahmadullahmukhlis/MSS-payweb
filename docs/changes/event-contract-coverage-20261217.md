# Add event listener contract inventory and scoped readiness reports

Ten operations:
- `event_names`
- `required_for`
- `registered_for`
- `missing_for`
- `is_registered`
- `event_ready`
- `require_event`
- `coverage`
- `report`
- `listen_many`

Run `python -m pytest -q tests/test_event_contract_coverage_20261217.py`. CI pending.
Batch registration validates before dispatch; underlying bus failures may leave partial registrations.
