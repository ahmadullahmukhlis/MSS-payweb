# Add optional active-session inventory to browser security summaries

Optional session counts require the BrowserSession table. No token digests or CSRF values are exposed.

Ten regression cases added.

Run `pytest tests/test_auth_browser_session_security_summary.py tests/test_auth_browser_session_security_summary_b61.py`.
