# Implement atomic shared database cache retrieval and removal

DatabaseCache.pull atomically consumes a live namespaced entry using DELETE RETURNING (PostgreSQL or SQLite 3.35+). Expired rows remain eligible for ordinary pruning.
