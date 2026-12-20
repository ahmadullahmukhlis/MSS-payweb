# Add verified-before-write download mode and chunk budgets

Existing API enhancement. Opt into verify_before_write to stage data before invoking the destination writer. This does not guarantee atomicity if the destination writer fails.

## Regression contracts
1. legacy
2. staged
3. digest failure
4. size failure
5. chunk budget
6. empty
7. exact
8. wrong type
9. invalid policy
10. invalid digest

Run `pytest tests/test_http_streamed_response_digest.py tests/test_http_streamed_response_digest_b53.py`.
