# Shared scheduler overlap prevention

Wrap callbacks registered with DistributedScheduler using existing Leases. The lease must exceed maximum execution duration; expired leases permit overlapping execution. This adapter does not renew leases or fence writes.

Run `pytest tests/test_scheduler_lease_overlap_guard.py`.
