# Harden HTTP retry configuration with finite limits and optional Retry-After delays

Existing module enhancement. Review new validation boundaries when upgrading.

```python
RetryPolicy(respect_retry_after=True).execute('GET',send)
```

## Regression contracts
1. default retry
2. close before retry
3. unsafe method
4. header opt in
5. header capped
6. invalid header
7. attempt bound
8. finite delay
9. status validation
10. method validation

Run `python -m pytest tests/test_http_retry_policy.py tests/test_http_retry_policy_b43.py`.
