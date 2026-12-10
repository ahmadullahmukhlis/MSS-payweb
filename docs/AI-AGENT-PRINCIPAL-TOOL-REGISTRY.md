# Principal-specific typed agent tool registry

Construct a request-specific Agent containing only tools visible to the authenticated principal. Every tool still requires object-level authorization. Tool visibility is not a substitute for authorization on invocation.

Run `pytest tests/test_ai_agent_principal_tool_registry.py`.
