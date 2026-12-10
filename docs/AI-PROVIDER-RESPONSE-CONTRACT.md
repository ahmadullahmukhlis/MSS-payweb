# Validated AI provider output adapter

Wrap the existing provider interface to enforce embedding dimensions, finite coordinates and completion size before application consumption. Output validation is not moderation or semantic correctness; network responses are still read by the underlying provider.

Run `pytest tests/test_ai_provider_response_contract.py`.
