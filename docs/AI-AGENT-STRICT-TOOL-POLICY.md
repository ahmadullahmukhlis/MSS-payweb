# Fail-closed typed agent tool factory

Build typed read-only AgentTool instances with literal True policy results. Do not register mutation or external side-effect tools through this factory. The existing AgentTool API is unchanged.

Run `pytest tests/test_ai_agent_strict_tool_policy.py`.
