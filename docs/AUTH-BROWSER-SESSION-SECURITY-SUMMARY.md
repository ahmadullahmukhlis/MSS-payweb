# Browser session account verification status

Mount session_status_router(auth) for cookie-authenticated security settings. It delegates session validation to the existing session dependency and does not expose secrets. The test overrides that dependency; real cookie authentication requires separate integration tests.

Run `pytest tests/test_auth_browser_session_security_summary.py`.
