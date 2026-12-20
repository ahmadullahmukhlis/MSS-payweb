# Add validated ORM column selection and loading contracts

Ten operations:
- `mapped_column_names`
- `validate_selection`
- `select_columns`
- `exclude_columns`
- `unknown_columns`
- `selection_report`
- `require_selected`
- `merge_selection`
- `select_groups`
- `select_allowed`

Run `python -m pytest -q tests/test_orm_column_selection_20261217.py`. CI pending.
ORM projection is not an authorization or serialization boundary; identity-map state and primary keys can still be present.
