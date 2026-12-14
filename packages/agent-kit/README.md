# MSS PyWeb Agent Kit

Authenticated persistent agent-run application API.

Build with `python -m build packages/agent-kit` and install the resulting wheel alongside the matching core wheel. Import `agent_kit_router`, `AgentRuns`, `AgentRun` from `mss_pyweb_agent_kit`.

Mount agent_kit_router with authenticated account services, a trusted agent registry, AgentRuns and admission policy. Apply the agent-run migration and configure retention of sensitive outputs. Existing synchronous execution is not a durable asynchronous worker or full browser starter.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
