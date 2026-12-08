# Timezone-aware scheduler execution windows

Evaluate execution windows before dispatching a scheduled task. Weekdays refer to the starting day of an overnight window. Repeated local hours during daylight-saving changes can both qualify; use existing durable scheduling and overlap prevention for deduplication.

Run `pytest tests/test_scheduler_timezone_window.py`.
