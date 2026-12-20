# Add explicit queue delay limits and authorize normalized payload snapshots

Snapshot authorization is opt-in. It authorizes a separate copy of the normalized JSON payload. Default mode retains existing authorization order.

Ten regression cases.

Run `pytest tests/test_queue_dispatch_admission.py tests/test_queue_dispatch_admission_b65.py`.
