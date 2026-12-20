# Add explicit SPA navigation admission, reserved path exclusions and response policies

- `validate_prefix`
- `validate_shell`
- `validate_reserved`
- `navigation_path`
- `navigation_allowed`
- `accepts_html`
- `shell_response`
- `strict_spa_router`
- `navigation_report`
- `install_spa`

Test: `python -m pytest -q tests/test_spa_navigation_admission_20261219.py`. CI pending.

Register after actual routes, use trusted static HTML. Only explicit HTML Accept is admitted. This is not authorization; protected pages require separate controls.
