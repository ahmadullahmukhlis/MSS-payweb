# validation-collections

Opt-in APIs in `pyweb.validation_collections`.

Pure validation predicates for trusted callbacks. Unique checks are quadratic; bound input size before use.

- `min_items`
- `max_items`
- `exact_items`
- `unique_items`
- `all_items`
- `any_item`
- `none_items`
- `required_keys`
- `allowed_keys`
- `exact_keys`
- `distinct_by`
- `item_errors`

Run `python -m pytest -q tests/test_validation_collections.py`.
