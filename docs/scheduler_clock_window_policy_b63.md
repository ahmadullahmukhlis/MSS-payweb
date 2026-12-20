# Add timezone-aware scheduling windows and minute-level boundaries

Windows use local wall-clock minutes in the chosen timezone; repeated DST minutes are both eligible. UTC remains the default.

Ten regression cases.

Run `pytest tests/test_scheduler_clock_window_policy.py tests/test_scheduler_clock_window_policy_b63.py`.
