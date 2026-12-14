"""MCP server factory for trusted local processes, using SDK v1."""
import re
from dataclasses import dataclass
from collections.abc import Callable

@dataclass(frozen=True)
class Tool:
    name: str
    handler: Callable
    description: str = ""

@dataclass(frozen=True)
class Resource:
    uri: str
    handler: Callable

@dataclass(frozen=True)
class Prompt:
    name: str
    handler: Callable

def _name(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]{0,63}", value):
        raise ValueError("Invalid MCP name")
    return value

def create_server(name, *, tools=(), resources=(), prompts=()):
    _name(name)
    tools, resources, prompts = tuple(tools), tuple(resources), tuple(prompts)
    if sum(map(len, (tools, resources, prompts))) > 100:
        raise ValueError("MCP registration limit exceeded")
    for entries, cls, key in [(tools, Tool, "name"), (resources, Resource, "uri"), (prompts, Prompt, "name")]:
        seen = set()
        for entry in entries:
            if not isinstance(entry, cls) or not callable(entry.handler):
                raise TypeError("Invalid MCP registration")
            value = getattr(entry, key)
            if key == "name":
                _name(value)
            elif not isinstance(value, str) or not re.fullmatch(r"[a-z][a-z0-9+.-]{0,20}://[^\s]{1,512}", value):
                raise ValueError("Invalid MCP resource URI")
            if value in seen:
                raise ValueError("Duplicate MCP registration")
            seen.add(value)
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise RuntimeError("Install the reviewed MCP SDK v1: pip install 'mcp>=1,<2'") from exc
    server = FastMCP(name)
    for tool in tools:
        server.tool(name=tool.name, description=tool.description or None)(tool.handler)
    for resource in resources:
        server.resource(resource.uri)(resource.handler)
    for prompt in prompts:
        server.prompt(name=prompt.name)(prompt.handler)
    return server

def run_stdio(server):
    """Never expose a local server on a public network implicitly."""
    server.run(transport="stdio")
