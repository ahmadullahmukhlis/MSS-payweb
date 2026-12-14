# Explicit agent tool result projection

Register a typed read-only tool with an explicit top-level result projection to reduce accidental disclosure. Nested values must be independently projected. Tool handlers must enforce data ownership.

Run `pytest tests/test_ai_agent_tool_output_projection.py`.
