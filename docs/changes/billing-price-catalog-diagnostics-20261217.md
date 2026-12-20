# Add read-only billing price catalog selection and comparison

Ten operations:
- `plan_names`
- `has_plan`
- `price_identity`
- `plan_selection`
- `inspect_many`
- `currency_prices`
- `recurring_prices`
- `one_time_prices`
- `require_price`
- `catalog_report`

Run `python -m pytest -q tests/test_billing_price_catalog_diagnostics_20261217.py`. CI pending.
Read-only inspection; provider price objects can change between calls. Interval alone does not establish equivalent billing cadence or total cost.
