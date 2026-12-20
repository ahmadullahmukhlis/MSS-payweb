# Add configurable lock namespaces and explicit skip observation

Lock namespaces are explicit; workers coordinating the same task must share the namespace. Lease expiry can allow overlap. Skip observer exceptions propagate.

Ten regression cases.

Run `pytest tests/test_scheduler_lease_overlap_guard.py tests/test_scheduler_lease_overlap_guard_b65.py`.
