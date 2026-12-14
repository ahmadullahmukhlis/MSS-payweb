# Add bounded resumable Scout import execution with confirmed batch progress

Run bounded batches in a trusted worker and persist the returned cursor after each successful invocation. Every batch is confirmed by the provider before progressing. If an invocation fails midway, resume from the last persisted cursor; previously confirmed records may be reindexed. Imports are not a transactional snapshot of concurrent source changes.
