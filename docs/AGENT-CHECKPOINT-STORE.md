# Versioned AI agent checkpoint storage

Create the checkpoint table using a reviewed migration. Save trusted agent execution state with optimistic version checks. A stale writer cannot overwrite a newer checkpoint. The existing Agent does not automatically resume from this store; application code must implement recovery and revalidate tool authorization. Protect stored state and implement retention.

Run `pytest tests/test_agent_checkpoint_store.py`.
