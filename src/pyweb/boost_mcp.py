"""Local-only developer context tools with a static application catalog."""
import json
from itertools import islice
from .boost import ProjectContext
from .mcp_server import Tool,create_server
def context_tools(context,app,*,route_names=(),enabled=('packages','routes','documentation'),maximum=262144):
    if not isinstance(context,ProjectContext):raise TypeError("ProjectContext required")
    if isinstance(route_names,(str,bytes)):raise ValueError('Expected route sequence')
    route_names=tuple(islice(route_names,101))
    if len(route_names)>100 or any(not isinstance(n,str) or not 1<=len(n)<=200 for n in route_names) or len(set(route_names))!=len(route_names):raise ValueError("Invalid route allowlist")
    if type(maximum) is not int or not 1<=maximum<=262144:raise ValueError('Invalid context budget')
    if not isinstance(enabled,(tuple,list)) or not 1<=len(enabled)<=3 or any(not isinstance(n,str) or n not in ('packages','routes','documentation') for n in enabled) or len(set(enabled))!=len(enabled):raise ValueError('Invalid tool selection')
    def bounded(value):
        if len(json.dumps(value,allow_nan=False).encode())>maximum:raise ValueError("Context exceeds budget")
        return value
    def packages()->dict:
        return bounded(context.roster())
    def routes()->dict:
        from .frontend_route_map_export import frontend_routes
        return bounded(frontend_routes(app,names=route_names)) if route_names else {}
    def documentation()->dict:
        return bounded(context.docs())
    tools=(Tool("packages",packages,"List configured installed package versions."),
        Tool("routes",routes,"List explicitly allowlisted application routes."),
        Tool("documentation",documentation,"Read explicitly allowlisted local Markdown documentation."))
    return tuple(tool for name,tool in zip(('packages','routes','documentation'),tools) if name in enabled)
def boost_server(context,app,*,route_names=(),enabled=('packages','routes','documentation'),maximum=262144):
    return create_server("pyweb-boost",tools=context_tools(context,app,route_names=route_names,enabled=enabled,maximum=maximum))
