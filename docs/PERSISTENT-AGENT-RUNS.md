# Persistent AI agent execution records

Create AgentRun using an application migration. Record a run before queue dispatch, claim it in a worker, execute the existing Agent and persist a bounded output. Derive owner from authenticated identity. This is a lifecycle store, not a durable step checkpoint, crash-recovery lease or automatic agent scheduler. Avoid storing sensitive output without appropriate retention controls.

Run `pytest tests/test_persistent_agent_runs.py`.
