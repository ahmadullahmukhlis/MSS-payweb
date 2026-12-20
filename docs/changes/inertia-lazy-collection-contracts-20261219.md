# Add bounded lazy collection transformation and pagination loaders

Ten implementation operations:
- `validate_budget`
- `collect_items`
- `mapped_prop`
- `filtered_prop`
- `unique_prop`
- `window_prop`
- `counted_prop`
- `required_prop`
- `json_budget_prop`
- `grouped_prop`

Run `python -m pytest -q tests/test_inertia_lazy_collection_contracts_20261219.py`. CI pending.

Item budgets apply to input, not just accepted results. JSON size is measured after serialization. Use trusted loaders.
