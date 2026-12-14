# Per-worker history
Use worker_history(db, operator, worker_id, authorize, minutes=60) to summarize a selected worker's attempts and mean runtime. The policy must authorize the exact worker ID; no payloads, exception messages or unrelated worker records are read. Requires queue history migration and enabled telemetry. Reports cover retained attempts, not currently executing jobs.
