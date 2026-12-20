# Add strict bounded output projection and authorized typed tools

- `validate_fields`
- `validate_output_budget`
- `project_output`
- `projection_report`
- `project_rows`
- `projection_handler`
- `strict_projected_tool`
- `row_projection_handler`
- `strict_row_tool`
- `projection_changes`

Test: `python -m pytest -q tests/test_agent_output_budget_projection_20261219.py`. CI pending.

Top-level projection only; selected nested values must be safe to disclose. Tool authorization remains mandatory; do not expose secrets.
