# Add owner-scoped heartbeat for running persistent agent jobs

AgentRuns.heartbeat refreshes the timestamp of a running owner-scoped job without changing its state or output. It does not provide lease fencing or worker recovery by itself.
