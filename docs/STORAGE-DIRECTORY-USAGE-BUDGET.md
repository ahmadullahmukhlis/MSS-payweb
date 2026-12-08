# Local storage directory quota diagnostics

Use on trusted local storage roots to estimate logical file sizes. Temporary files count toward usage. Concurrent modifications may make the result inconsistent; this is not an enforcement mechanism or a reservation of disk space.

Run `pytest tests/test_storage_directory_usage_budget.py`.
