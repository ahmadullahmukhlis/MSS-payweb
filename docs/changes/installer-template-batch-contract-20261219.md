# Add bounded template variable inspection and all-or-nothing render planning

- `template_variables`
- `validate_values`
- `validate_template_paths`
- `variable_inventory`
- `variable_report`
- `prepare_render`
- `render_digest`
- `render_report`
- `template_changes`
- `require_render_digest`

Test: `python -m pytest -q tests/test_installer_template_batch_contract_20261219.py`. CI pending.

Rendering only, no filesystem writes. Values must be trusted and appropriate for the destination language; substitution is not escaping.
