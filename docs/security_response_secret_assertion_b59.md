# Bound synthetic secret assertions and detect optional encoded exposure

Use synthetic test secrets only. Optional encoding checks cover standard Base64 and percent encoding, not arbitrary transforms.

Ten regression cases added.

Run `pytest tests/test_security_response_secret_assertion.py tests/test_security_response_secret_assertion_b59.py`.
