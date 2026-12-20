# Bound broadcast channel rule registration and reject duplicate pattern shapes

Existing API enhancement; stricter inputs may reject legacy configuration.

## Regression contracts
1. allowed
2. denied
3. anonymous
4. literal
5. ambiguous
6. duplicate shape
7. duplicate parameter
8. invalid pattern
9. long pattern
10. strict result

Run `pytest tests/test_broadcast_channel_pattern_policy.py tests/test_broadcast_channel_pattern_policy_b52.py`.
