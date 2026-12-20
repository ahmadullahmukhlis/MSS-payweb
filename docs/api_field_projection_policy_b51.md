# Add strict projection availability checks and bounded field selections

Existing API enhancement.

## Regression contracts
1. selected
2. required
3. dedupe
4. private denied
5. missing legacy
6. strict missing
7. strict present
8. scalar
9. infinite
10. invalid flag

Run `pytest tests/test_api_field_projection_policy.py tests/test_api_field_projection_policy_b51.py`.
