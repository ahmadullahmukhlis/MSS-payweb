# Add repeatable storage fault schedules and per-operation counters

Counters track selected attempted operations. Faults are injected before the underlying operation; this does not simulate partial I/O failure.

Ten regression cases.

Run `pytest tests/test_testing_storage_failure_adapter.py tests/test_testing_storage_failure_adapter_b65.py`.
