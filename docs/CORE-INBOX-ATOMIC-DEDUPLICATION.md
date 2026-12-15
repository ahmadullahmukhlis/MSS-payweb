# Make concurrent webhook duplicate insertion recoverable within a savepoint

Use consume inside a caller-owned transaction. The savepoint isolates a duplicate insert conflict and preserves the content-digest check. The handler remains transactional. Real multi-connection database concurrency tests are required; SQLite transaction configuration must support savepoint rollback.
