# Typed AI agent tools

AgentTool adds a Pydantic input schema, a trusted read-only handler and a required authorization callback. The model receives tool names, descriptions and JSON schemas, never the server-supplied authorization context. Each invocation validates arguments strictly and checks authorize(context, data) before calling handler(data). Use context obtained from the authenticated application, never from model output. Define all nested schemas to reject unwanted fields and validate object ownership. Register only safe read-only tools; the framework cannot verify that a Python function is side-effect-free. Avoid exposing secrets through schemas, descriptions or results.

```python
from pydantic import BaseModel, ConfigDict
from pyweb.agents import Agent, AgentTool

class Lookup(BaseModel):
    model_config = ConfigDict(extra='forbid')
    record_id: int

tool = AgentTool(Lookup, lookup_record, can_read_record, 'Read one record')
answer = Agent(provider, {'lookup': tool}).run(question, context=authenticated_user)
```

The agent rejects duplicate JSON keys, non-finite JSON numbers, unknown tools and malformed action envelopes. It bounds steps, catalog, question, serialized tool output and conversation context. These are byte limits, not provider token/cost estimates or execution timeouts. Configure provider and tool timeouts independently. Oversized tool output fails instead of being silently truncated. Legacy callable tools remain supported but do not receive framework-level schema validation or authorization; migrate them to AgentTool. This is a provider-neutral bounded loop, not a guarantee against prompt injection, a durable agent runtime or full autonomous task execution.

Set require_typed=True on Agent to reject legacy callables at registration. All typed tools still require their own authorization callback and receive server-provided context; the stricter main-branch API is retained.
