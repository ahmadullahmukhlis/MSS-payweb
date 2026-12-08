# Validated external tax quote adapter

Connect a trusted tax provider through a synchronous callback that returns integer tax amounts per line. The adapter validates totals and line correspondence; it does not determine legal tax rates, exemptions, inclusive pricing or jurisdiction. Obtain authoritative provider quotes and persist them before billing.

Run `pytest tests/test_billing_tax_quote_adapter.py`.
