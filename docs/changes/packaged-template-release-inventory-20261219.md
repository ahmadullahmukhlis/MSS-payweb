# Add bounded packaged template loading and release digest verification

- `validate_selection`
- `template_base`
- `output_path`
- `checked_templates`
- `template_manifest`
- `template_report`
- `verify_template_manifest`
- `template_release_changes`
- `select_templates`
- `require_template_files`

Test: `python -m pytest -q tests/test_packaged_template_release_inventory_20261219.py`. CI pending.

Read-only release checks for stable trusted packaged template trees. No output file writes.
