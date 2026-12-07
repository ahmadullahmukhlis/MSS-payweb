# Typed agent tools

Define a named-field Pydantic schema with ConfigDict(extra='forbid'), and register AgentTool(schema, handler, description). The handler receives a validated model; strict validation prevents coercion. Agent includes tool definitions in its provider prompt, rejects duplicate JSON keys and nonfinite literals, optionally applies a per-invocation authorize_tool(name, arguments) callback, and refuses malformed or oversized tool results instead of truncating JSON. Enable require_typed=True to reject legacy callables. The existing read-only callable API remains supported, but arbitrary non-JSON tool results are now rejected.

```python
from pydantic import BaseModel, ConfigDict
from pyweb.agents import Agent
from pyweb.agent_tools import AgentTool

class Lookup(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: int

tool = AgentTool(Lookup, lambda data: {'id': data.id}, 'Read a record')
agent = Agent(provider, {'lookup': tool}, require_typed=True,
              authorize_tool=lambda name, args: name == 'lookup' and args.get('id') == 7)
answer = agent.run('Find record seven')
```

Tool code is trusted application code: the framework cannot enforce read-only behavior, prevent network access or guarantee safe model output. Bind a real user/tenant authorization policy to the agent instance and enforce row-level access inside handlers. Do not send sensitive data to a model provider without authorization. Prompt instructions are not a security boundary. Each invocation remains bounded by max_steps; external calls need their own timeouts. This is a provider-neutral JSON protocol, not native provider tool calling or persistent agent orchestration. Tests use a simulated provider; no live AI usage or charges.
