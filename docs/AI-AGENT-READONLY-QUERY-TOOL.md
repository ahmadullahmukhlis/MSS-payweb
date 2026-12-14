# Typed bounded database lookup agent tool

Register a bounded typed lookup using a trusted loader and per-record authorization policy. The loader must only read, and its field projections must be safe. Revalidate ownership inside the loader if permissions can change concurrently.

Run `pytest tests/test_ai_agent_readonly_query_tool.py`.
