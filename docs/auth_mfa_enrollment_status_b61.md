# Expose optional MFA recovery readiness without revealing recovery secrets

Recovery readiness reports enrollment and remaining-code availability only; it does not validate the MFA secret.

Ten regression cases added.

Run `pytest tests/test_auth_mfa_enrollment_status.py tests/test_auth_mfa_enrollment_status_b61.py`.
