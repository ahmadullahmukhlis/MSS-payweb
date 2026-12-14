# Billing webhook signature and replay regression coverage

Use synthetic signed fixtures to exercise the existing webhook handler's tamper detection, timestamp tolerance and duplicate processing. Do not use production signing secrets in tests. No provider requests are made.

Run `pytest tests/test_billing_webhook_signature_regression.py`.
