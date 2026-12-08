# Managed distributed lease scope

Use with the existing Leases interface to acquire and release an owned lease around bounded work, including exceptional exits. Lease expiry can permit concurrent ownership; the caller must use fencing or transactional protections for correctness-critical writes.

Run `pytest tests/test_distributed_lease_context_manager.py`.
