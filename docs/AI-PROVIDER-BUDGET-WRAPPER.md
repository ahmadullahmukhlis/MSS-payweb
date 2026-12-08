# Bounded AI provider request budgets

Wrap a provider passed to the existing Agent to bound calls and serialized input/output byte counts. Failed calls consume their reserved input and call budget. Output limits are enforced after generation and do not prevent provider charges; configure provider token limits and network timeouts separately. This is not a currency-cost guarantee.

Run `pytest tests/test_ai_provider_budget_wrapper.py`.
