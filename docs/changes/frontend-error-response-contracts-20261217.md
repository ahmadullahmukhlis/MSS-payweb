# Add safe client error envelopes and opt-in response handlers

Ten operations:
- `safe_source`
- `safe_errors`
- `validation_payload`
- `validation_response`
- `error_payload`
- `safe_error_response`
- `error_source_counts`
- `install_bounded_validation`
- `install_safe_status`
- `install_frontend_errors`

Run `python -m pytest -q tests/test_frontend_error_response_contracts_20261217.py`. CI pending.

Opt-in handlers replace existing handlers for the selected statuses. Only generic messages are exposed; application-specific headers require separate handling.
