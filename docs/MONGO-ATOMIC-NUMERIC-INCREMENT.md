# Add optimistic atomic numeric field increments for MongoDB documents

Call increment(store, identity, expected_version, {'count': 1}, allowed={'count'}). The atomic update matches tenant, document ID, optimistic version and existing numeric fields. Stale or mismatched records return false. Configure application-level numerical bounds separately; the per-operation delta is bounded but cumulative values are not. Real MongoDB concurrency testing remains required.
