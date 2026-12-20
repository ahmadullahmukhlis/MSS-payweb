# Add bounded service readiness evaluation and diagnostic policies

Ten operations:
- `validate_checks`
- `evaluate_check`
- `evaluate_checks`
- `failed_checks`
- `readiness_report`
- `require_ready`
- `select_checks`
- `merge_checks`
- `public_readiness_response`
- `DiagnosticReadinessProvider`

Run `python -m pytest -q tests/test_readiness_check_workflows_20261217.py`. CI pending.

Public endpoints disclose only overall readiness. Detailed reports are for trusted operators. Checks are synchronous, and must enforce their own deadlines.
