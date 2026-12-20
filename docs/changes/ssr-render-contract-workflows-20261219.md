# Add SSR page admission, opt-in render budgets and safe diagnostics

- `validate_limits`
- `encode_page`
- `validate_markup`
- `render_checked`
- `BoundedRenderer`
- `render_report`
- `prepare_pages`
- `render_suite`
- `suite_summary`
- `require_render_suite`

Test: `python -m pytest -q tests/test_ssr_render_contract_workflows_20261219.py`. CI pending.

Trusted renderers only, not a sanitizer or sandbox. Output budget is enforced after rendering; existing NodeRenderer still buffers subprocess output. Use process resource limits separately.
