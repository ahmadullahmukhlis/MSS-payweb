# Bounded abandoned storage upload cleanup

Use only during a maintenance window when upload writers are stopped, with a trusted local storage root. The cutoff uses modification time and cannot distinguish a slow active writer. Dry-run by default. Directory traversal work is not bounded by the deletion limit.

Run `pytest tests/test_storage_expiring_temporary_cleanup.py`.
