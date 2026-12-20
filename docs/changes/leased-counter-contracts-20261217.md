# Add lease-scoped counter mutations and bounded reads

Ten operations:
- `counter_key`
- `value`
- `mutate`
- `decrement`
- `reset`
- `increment_bounded`
- `compare_and_set`
- `values`
- `with_lifetimes`
- `require_value`

Run `python -m pytest -q tests/test_leased_counter_contracts_20261217.py`. CI pending.

Lease-backed operations require a backend with safe token release and a TTL longer than the operation. Expired leases can allow races; this is not a native atomic counter.
