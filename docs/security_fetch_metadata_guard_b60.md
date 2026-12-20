# Add strict configurable Fetch Metadata checks for mutation routes

Strict header presence is opt-in for compatible clients. Fetch Metadata supplements, rather than replaces, CSRF controls.

Ten regression cases added.

Run `pytest tests/test_security_fetch_metadata_guard.py tests/test_security_fetch_metadata_guard_b60.py`.
