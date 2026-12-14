# Add scoped worker fleet state inspection with exact selected identities

Use worker_selection after an operator selects specific authorized worker identities. All requested identifiers must pass the policy before the query. A stale state reflects an expired heartbeat, not proof the process has stopped. Missing IDs are reported only after authorization.
