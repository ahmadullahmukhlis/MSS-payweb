# Add bounded digest comparison and conditional object replacement

- `validate_digest`
- `bounded_digest`
- `matches_digest`
- `require_digest`
- `replacement_plan`
- `replace_bounded`
- `replace_required`
- `replace_authorized`
- `version_comparison_report`
- `replace_report`

Test: `python -m pytest -q tests/test_storage_version_conditions_20261219.py`. CI pending.

All writers must respect the same lock; digest comparisons are not provider-native atomic CAS.
