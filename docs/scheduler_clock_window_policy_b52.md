# Add minute-precision UTC execution windows and eager callback validation

Existing API enhancement; review stricter input validation.

## Regression contracts
1. legacy
2. start
3. before
4. end
5. same hour
6. overnight
7. timezone
8. invalid minute
9. eager
10. callback

Run `pytest tests/test_scheduler_clock_window_policy.py tests/test_scheduler_clock_window_policy_b52.py`.
