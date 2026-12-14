# Stripe price catalog compatibility verification

Inspect configured fixed-amount Stripe prices in trusted deployment or catalog tooling. Tiered or custom-amount prices are rejected. Do not treat this lookup as a final tax-inclusive checkout quote. Provider calls are simulated in tests.

Run `pytest tests/test_billing_provider_price_catalog.py`.
