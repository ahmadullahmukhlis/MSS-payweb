# Add transactional per-subject feature override batches

Assignments.set_many applies up to 100 explicit boolean feature overrides for a single subject in one transaction. Validation completes before database mutation. Concurrent write conflicts remain the caller's retry responsibility.
