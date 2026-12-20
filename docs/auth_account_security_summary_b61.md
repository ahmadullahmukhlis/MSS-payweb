# Add optional linked-provider counts and sensitive summary response controls

The default response fields are unchanged. Counts are optional and provider subjects and MFA secrets are not returned.

Ten regression cases added.

Run `pytest tests/test_auth_account_security_summary.py tests/test_auth_account_security_summary_b61.py`.
