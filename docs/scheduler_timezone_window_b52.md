# Validate local scheduling weekday selections and expose local window state

Existing API enhancement; review stricter input validation.

## Regression contracts
1. night
2. midnight
3. end
4. origin day
5. wrong day
6. daytime
7. naive
8. boolean
9. duplicate
10. infinite

Run `pytest tests/test_scheduler_timezone_window.py tests/test_scheduler_timezone_window_b52.py`.
