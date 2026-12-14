"""Local-only developer context tools with a static application catalog."""
import json
from .boost import ProjectContext
from .mcp_server import Tool,create_server
def context_tools(context,app,*,route_names=()):
    if not isinstance(context,ProjectContext):raise TypeError("ProjectContext required")
    route_names=tuple(route_names)
    if len(route_names)>100 or any(not isinstance(n,str) or not 1<=len(n)<=200 for n in route_names):raise ValueError("Invalid route allowlist")
    def bounded(value):
        if len(json.dumps(value,allow_nan=False).encode())>262144:raise ValueError("Context exceeds budget")
        return value
    def packages()->dict:
        return bounded(context.roster())
    def routes()->list:
        from .frontend_route_map_export import frontend_routes
        return bounded(frontend_routes(app,names=route_names)) if route_names else []
    def documentation()->dict:
        return bounded(context.docs())
    return (Tool("packages",packages,"List configured installed package versions."),
        Tool("routes",routes,"List explicitly allowlisted application routes."),
        Tool("documentation",documentation,"Read explicitly allowlisted local Markdown documentation."))
def boost_server(context,app,*,route_names=()):
    return create_server("pyweb-boost",tools=context_tools(context,app,route_names=route_names))
