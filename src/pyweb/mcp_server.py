"""MCP server factory for trusted local processes, using SDK v1."""
import re
from dataclasses import dataclass
from collections.abc import Callable
from itertools import islice
from types import MappingProxyType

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

def registration_plan(name, *, tools=(), resources=(), prompts=()):
    """Validate a bounded registry before loading the optional SDK."""
    _name(name)
    remaining=100
    rows=[]
    for collection in (tools,resources,prompts):
        from collections.abc import Mapping
        if isinstance(collection,(str,bytes,Mapping)):
            raise ValueError("Invalid registration inventory")
        try:
            entries=tuple(islice(iter(collection),remaining+1))
        except TypeError:
            raise ValueError("Invalid registration inventory") from None
        if len(entries)>remaining:raise ValueError("MCP registration limit exceeded")
        rows.append(entries)
        remaining-=len(entries)
    tools,resources,prompts=rows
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
            if any(ord(c)<32 or ord(c)==127 for c in value):
                raise ValueError("Invalid MCP registration identifier")
            if value in seen:
                raise ValueError("Duplicate MCP registration")
            seen.add(value)
            if isinstance(entry,Tool) and (not isinstance(entry.description,str)
                    or len(entry.description.encode("utf-8"))>4096 or any((ord(c)<32 and c not in "\n\t") or ord(c)==127 for c in entry.description)):
                raise ValueError("Invalid tool description")
    return MappingProxyType({"name":name,"tools":tools,"resources":resources,"prompts":prompts})


def registration_inventory(plan):
    """Describe registered capabilities without exposing callable references."""
    return {"name":plan["name"],"tools":tuple({"name":t.name,"description":t.description}
            for t in plan["tools"]),"resources":tuple(r.uri for r in plan["resources"]),
            "prompts":tuple(p.name for p in plan["prompts"])}


def restrict_registration(plan, *, tools=(), resources=(), prompts=()):
    """Build a new validated registry containing only explicitly selected capabilities."""
    original=registration_plan(plan["name"],tools=plan["tools"],resources=plan["resources"],prompts=plan["prompts"])
    selected={}
    for kind,names,key in (("tools",tools,"name"),("resources",resources,"uri"),("prompts",prompts,"name")):
        if not isinstance(names,(tuple,list)) or len(names)>100 or any(not isinstance(n,str) for n in names):
            raise ValueError("Invalid capability selection")
        if len(set(names))!=len(names):
            raise ValueError("Duplicate capability selection")
        index={getattr(item,key):item for item in original[kind]}
        if any(name not in index for name in names):
            raise LookupError("Unknown MCP capability")
        selected[kind]=tuple(index[name] for name in names)
    return registration_plan(original["name"],**selected)


def registration_changes(previous,current):
    def snapshot(plan):
        verified=registration_plan(plan["name"],tools=plan["tools"],resources=plan["resources"],prompts=plan["prompts"])
        return {"tools":{t.name:t.description for t in verified["tools"]},
                "resources":{r.uri for r in verified["resources"]},
                "prompts":{p.name for p in verified["prompts"]}}
    if previous["name"]!=current["name"]:
        raise ValueError("Registry names differ")
    before,after=snapshot(previous),snapshot(current)
    report={}
    for kind in before:
        old,new=before[kind],after[kind]
        report[kind]={"added":tuple(sorted(set(new)-set(old))),"removed":tuple(sorted(set(old)-set(new)))}
    report["tools"]["description_changed"]=tuple(sorted(n for n in before["tools"].keys()&after["tools"].keys() if before["tools"][n]!=after["tools"][n]))
    return report

def require_no_new_capabilities(previous,current):
    report=registration_changes(previous,current)
    if any(entry["added"] for entry in report.values()):
        raise PermissionError("MCP capability expansion requires review")
    return report

def require_unchanged_capabilities(previous,current,*,allow_removal=False):
    if type(allow_removal) is not bool:raise ValueError("Invalid removal policy")
    report=registration_changes(previous,current)
    if any(entry["added"] for entry in report.values()):
        raise PermissionError("MCP capability expansion requires review")
    if not allow_removal and any(entry["removed"] for entry in report.values()):
        raise PermissionError("MCP capability removal requires review")
    if report["tools"]["description_changed"]:
        raise PermissionError("MCP tool description changed")
    return report

def registration_fingerprint(plan):
    import hashlib,json
    checked=registration_plan(plan["name"],tools=plan["tools"],resources=plan["resources"],prompts=plan["prompts"])
    inventory=registration_inventory(checked)
    inventory["tools"]=sorted(inventory["tools"],key=lambda t:t["name"])
    inventory["resources"]=sorted(inventory["resources"])
    inventory["prompts"]=sorted(inventory["prompts"])
    return hashlib.sha256(json.dumps(inventory,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def require_registration_fingerprint(plan,expected):
    import hmac
    if not isinstance(expected,str) or not re.fullmatch(r"[a-f0-9]{64}",expected):raise ValueError("Invalid fingerprint")
    actual=registration_fingerprint(plan)
    if not hmac.compare_digest(actual,expected):raise PermissionError("Registration metadata changed")
    return actual

def compose_registrations(name,*plans):
    if not 1<=len(plans)<=20:
        raise ValueError("Invalid registry selection")
    merged={"tools":[],"resources":[],"prompts":[]}
    for plan in plans:
        checked=registration_plan(plan["name"],tools=plan["tools"],resources=plan["resources"],prompts=plan["prompts"])
        for kind in merged:
            merged[kind].extend(checked[kind])
        if sum(map(len,merged.values()))>100:
            raise ValueError("Registry capacity exceeded")
    return registration_plan(name,**merged)

def namespace_tools(plan,prefix):
    """Rename tool identifiers for application-controlled namespace isolation."""
    _name(prefix)
    checked=registration_plan(plan["name"],tools=plan["tools"],resources=plan["resources"],prompts=plan["prompts"])
    tools=[Tool(prefix+"_"+entry.name,entry.handler,entry.description) for entry in checked["tools"]]
    return registration_plan(checked["name"],tools=tools,resources=checked["resources"],prompts=checked["prompts"])

def create_server(name, *, tools=(), resources=(), prompts=()):
    plan=registration_plan(name,tools=tools,resources=resources,prompts=prompts)
    tools,resources,prompts=(plan[k] for k in ("tools","resources","prompts"))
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
