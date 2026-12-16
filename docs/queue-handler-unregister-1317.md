# Implement explicit worker handler removal

Remove a job handler from a worker's registry without modifying persisted jobs. Configure handlers before starting workers; concurrent registry mutation is not supported.
