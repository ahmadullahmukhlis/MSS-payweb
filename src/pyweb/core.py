from fastapi import FastAPI, APIRouter, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .config import Settings
from .container import Container, ScopeMiddleware

class Router(APIRouter):
    def _method(self, method, path, handler=None, **kwargs):
        decorator = self.api_route(path, methods=[method], **kwargs)
        return decorator(handler) if handler is not None else decorator
    def get(self,path,handler=None,**kwargs): return self._method('GET',path,handler,**kwargs)
    def head(self,path,handler=None,**kwargs): return self._method('HEAD',path,handler,**kwargs)
    def options(self,path,handler=None,**kwargs): return self._method('OPTIONS',path,handler,**kwargs)
    def post(self,path,handler=None,**kwargs): return self._method('POST',path,handler,**kwargs)
    def put(self,path,handler=None,**kwargs): return self._method('PUT',path,handler,**kwargs)
    def patch(self,path,handler=None,**kwargs): return self._method('PATCH',path,handler,**kwargs)
    def delete(self,path,handler=None,**kwargs): return self._method('DELETE',path,handler,**kwargs)
    def match(self,methods,path,handler=None,**kwargs):
        """Register one endpoint for an explicit set of HTTP methods."""
        supported={"GET","POST","PUT","PATCH","DELETE","HEAD","OPTIONS"}
        if not isinstance(methods,(list,tuple)) or not methods or any(not isinstance(m,str) or m.upper() not in supported for m in methods):
            raise ValueError("Invalid HTTP methods")
        normalized=[m.upper() for m in methods]
        if len(set(normalized))!=len(normalized):raise ValueError("Duplicate HTTP methods")
        decorator=self.api_route(path,methods=normalized,**kwargs)
        return decorator(handler) if handler is not None else decorator

    def any(self,path,handler=None,**kwargs):
        """Register all supported standard methods for a single endpoint."""
        return self.match(["GET","POST","PUT","PATCH","DELETE","HEAD","OPTIONS"],path,handler,**kwargs)

    def redirect(self,path,destination,*,status_code=307,name=None):
        """Register a GET redirect to a fixed application-local path."""
        from starlette.responses import RedirectResponse
        from urllib.parse import unquote
        if not isinstance(destination,str) or not destination.startswith("/") or destination.startswith("//") or any(c.isspace() or ord(c)<32 or ord(c)==127 or c==chr(92) for c in destination):
            raise ValueError("Invalid local redirect destination")
        decoded=unquote(destination)
        if decoded.startswith("//") or any(ord(c)<32 or ord(c)==127 or c==chr(92) for c in decoded):
            raise ValueError("Invalid local redirect destination")
        if type(status_code) is not int or status_code not in (301,302,303,307,308):
            raise ValueError("Invalid redirect status")
        def endpoint():
            return RedirectResponse(destination,status_code=status_code)
        self.get(path,endpoint,name=name,include_in_schema=False)
        return self

    def view(self,path,views,template,*,name=None,context=None):
        """Register a GET route rendering a fixed trusted template."""
        from collections.abc import Mapping
        if not isinstance(template,str) or not template or not callable(getattr(views,"render",None)):
            raise ValueError("Invalid view route")
        if context is not None and (not isinstance(context,Mapping) or any(not isinstance(key,str) for key in context)):
            raise ValueError("Invalid view context")
        data=dict(context or {})
        if "name" in data:raise ValueError("View context cannot contain reserved render argument name")
        def endpoint():
            return views.render(template,**data)
        self.get(path,endpoint,name=name,include_in_schema=False)
        return self

    def route_catalog(self):
        """Snapshot HTTP route metadata without exposing handlers."""
        return [{"name":route.name,"path":route.path,"methods":tuple(sorted(route.methods or ()))} for route in self.routes if getattr(route,"methods",None) is not None]

    def has_named_route(self,name):
        return isinstance(name,str) and any(row["name"]==name for row in self.route_catalog())

    def route_methods(self,path):
        if not isinstance(path,str):raise TypeError("Expected route path")
        return tuple(sorted({method for row in self.route_catalog() if row["path"]==path for method in row["methods"]}))

    def routes_for_method(self,method):
        if not isinstance(method,str) or method.upper() not in ("GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS"):raise ValueError("Invalid HTTP method")
        return tuple(row for row in self.route_catalog() if method.upper() in row["methods"])

    def no_content(self,path,*,name=None,method="GET"):
        """Register a fixed empty 204 endpoint."""
        from starlette.responses import Response
        def endpoint():return Response(status_code=204)
        self.match([method],path,endpoint,name=name,status_code=204,response_class=Response)
        return self

    def routes_for_name(self,name):
        if not isinstance(name,str):raise TypeError("Expected route name")
        return tuple(row for row in self.route_catalog() if row["name"]==name)

    def routes_under(self,prefix):
        if not isinstance(prefix,str) or not prefix.startswith("/"):raise ValueError("Invalid route prefix")
        prefix=prefix.rstrip("/")
        return tuple(row for row in self.route_catalog() if row["path"]==prefix or row["path"].startswith(prefix+"/"))

    def duplicate_route_names(self):
        from collections import Counter
        counts=Counter(row["name"] for row in self.route_catalog())
        return tuple(name for name,count in counts.items() if count>1)

    def text_response(self,path,text,*,name=None):
        from starlette.responses import PlainTextResponse
        if not isinstance(text,str):raise TypeError("Expected text")
        def endpoint():return PlainTextResponse(text)
        self.get(path,endpoint,name=name,response_class=PlainTextResponse)
        return self

    def json_response(self,path,value,*,name=None):
        import json
        from starlette.responses import JSONResponse
        encoded=json.dumps(value,allow_nan=False,ensure_ascii=False).encode("utf-8")
        if len(encoded)>1024*1024:raise ValueError("Static response exceeds budget")
        snapshot=json.loads(encoded)
        def endpoint():return JSONResponse(snapshot)
        self.get(path,endpoint,name=name,response_class=JSONResponse)
        return self

    def route_names(self):
        return tuple(dict.fromkeys(row['name'] for row in self.route_catalog()))

    def route_paths(self):
        return tuple(dict.fromkeys(row['path'] for row in self.route_catalog()))

    def route_count(self):
        return len(self.route_catalog())

    def has_route(self, path, method='GET'):
        return method.upper() in self.route_methods(path)

    def routes_with_name_prefix(self, prefix):
        if not isinstance(prefix, str) or not prefix: raise ValueError('Expected name prefix')
        return tuple(row for row in self.route_catalog() if row['name'] and row['name'].startswith(prefix))

    def route_method_counts(self):
        from collections import Counter
        return dict(Counter(method for row in self.route_catalog() for method in row['methods']))

    def duplicate_route_endpoints(self):
        from collections import Counter
        counts = Counter((row['path'], method) for row in self.route_catalog() for method in row['methods'])
        return tuple(endpoint for endpoint, count in counts.items() if count > 1)

    def dynamic_routes(self):
        return tuple(row for row in self.route_catalog() if '{' in row['path'])

    def static_routes(self):
        return tuple(row for row in self.route_catalog() if '{' not in row['path'])

    def named_path(self, name, **parameters):
        return str(self.url_path_for(name, **parameters))

    def group(self,prefix,router,**kwargs): self.include_router(router,prefix=prefix,**kwargs)
    def resource(self, path, controller, *, name=None, only=None, except_actions=None,
                 parameter='id', browser=False, dependencies=(), action_dependencies=None):
        """Register REST or opt-in browser resource actions atomically.

        Browser resources include create/edit forms; the default remains API-compatible.
        Common and action-specific FastAPI dependencies execute before the controller.
        """
        if not isinstance(path,str) or not path.startswith('/') or path == '/' or any(c in path for c in ("{","}","//","?","#",chr(92))) or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in path) or any(part in (".","..") for part in path.split("/")):
            raise ValueError('Resource path must be a static, non-root path')
        path = path.rstrip('/')
        if name is None:
            name = path.strip('/').replace('/', '.')
        import re
        from collections.abc import Mapping
        from fastapi.params import Depends
        from starlette.routing import Match
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*",name) or len(name)>200:
            raise ValueError("Invalid resource name")
        if not isinstance(parameter,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}",parameter):
            raise ValueError("Invalid resource identifier parameter")
        if type(browser) is not bool:
            raise ValueError("Invalid resource mode")
        suffix="/{"+parameter+"}"
        actions = {'index': ('GET', ''), 'create': ('GET', '/create'),
                   'store': ('POST', ''), 'show': ('GET', suffix),
                   'edit': ('GET', suffix+'/edit'), 'update': ('PUT', suffix),
                   'destroy': ('DELETE', suffix), 'partial_update': ('PATCH', suffix)}
        if only is not None and (not isinstance(only,(list,tuple)) or any(not isinstance(action,str) for action in only)):
            raise ValueError("Invalid resource action selection")
        selected = tuple(action for action in actions
                         if (browser or action not in ('create','edit'))
                         and (action != 'partial_update' or callable(getattr(controller, action, None)))) if only is None else tuple(only)
        if except_actions is not None:
            if only is not None:
                raise ValueError('Select only or except_actions, not both')
            if not isinstance(except_actions,(list,tuple)) or any(not isinstance(action,str) or action not in actions for action in except_actions) or len(set(except_actions))!=len(except_actions):
                raise ValueError('Unknown or duplicate excluded action')
            selected=tuple(action for action in selected if action not in except_actions)
        if len(set(selected)) != len(selected) or any(action not in actions for action in selected):
            raise ValueError('Unknown or duplicate resource action')
        # Static create must precede show even for an explicitly reordered selection.
        selected=tuple(sorted(selected,key=lambda action: action!='create'))
        endpoints = [(action, getattr(controller, action, None)) for action in selected]
        if any(not callable(handler) for _, handler in endpoints):
            raise ValueError('Controller must implement each selected resource action')
        def checked_dependencies(values):
            if not isinstance(values,(list,tuple)) or len(values)>100 or any(not isinstance(dep,Depends) for dep in values):
                raise ValueError("Invalid resource dependencies")
            return tuple(values)
        common=checked_dependencies(dependencies)
        action_dependencies={} if action_dependencies is None else action_dependencies
        if not isinstance(action_dependencies,Mapping) or not set(action_dependencies)<=set(selected):
            raise ValueError("Unknown resource action dependencies")
        per_action={action:checked_dependencies(values) for action,values in action_dependencies.items()}
        def shape(value):
            return re.sub(r"\{[^}:]+(?::([^}]+))?\}",lambda m:"{:"+(m.group(1) or "str")+"}",value)
        original=list(self.routes)
        names={getattr(route,"name",None) for route in original}
        existing={(shape(route.path),method) for route in original
                  if getattr(route,"path",None) for method in (getattr(route,"methods",None) or ())}
        for action,_ in endpoints:
            method,tail=actions[action]
            full_path=self.prefix+path+tail
            if name+"."+action in names or (shape(full_path),method) in existing:
                raise ValueError("Resource route collision")
            if "{" not in full_path:
                scope={"type":"http","path":full_path,"root_path":"","method":method}
                if any(route.matches(scope)[0] is Match.FULL for route in original):
                    raise ValueError("Resource route shadowed by existing route")
        try:
            for action, handler in endpoints:
                method, tail = actions[action]
                self.add_api_route(path + tail, handler, methods=[method], name=f'{name}.{action}',
                                   dependencies=[*common,*per_action.get(action,())])
        except Exception:
            self.routes[:]=original
            raise
        return self

    def api_resource(self,path,controller,**options):
        """Register API-only resource routes, excluding browser form actions."""
        if "browser" in options:
            raise ValueError("API resource cannot select browser mode")
        if options.get("only") is not None and any(action in ("create","edit") for action in options["only"]):
            raise ValueError("API resource cannot select browser actions")
        return self.resource(path,controller,browser=False,**options)

    def schema_routes(self):
        return tuple(r for r in self.routes if getattr(r, "include_in_schema", False) and getattr(r, "methods", None))

    def hidden_routes(self):
        return tuple(r for r in self.routes if hasattr(r, "include_in_schema") and not r.include_in_schema and getattr(r, "methods", None))

    def deprecated_routes(self):
        return tuple(r for r in self.routes if getattr(r, "deprecated", False))

    def routes_with_tag(self, tag):
        if not isinstance(tag, str) or not tag:
            raise ValueError("Expected tag")
        return tuple(r for r in self.routes if tag in (getattr(r, "tags", None) or ()))

    def route_parameter_names(self, name):
        routes = [r for r in self.routes if getattr(r, "name", None) == name]
        if len(routes) != 1:
            raise LookupError("Expected exactly one named route")
        return tuple(routes[0].param_convertors)

    def require_unique_routes(self):
        if self.duplicate_route_names() or self.duplicate_route_endpoints():
            raise ValueError("Duplicate route registration")
        return self

    def route_path_matches(self, path, method='GET'):
        from starlette.routing import Match
        if not isinstance(path, str) or not path.startswith("/") or not isinstance(method, str):
            raise ValueError("Invalid route lookup")
        scope = {"type": "http", "path": path, "root_path": "", "method": method.upper()}
        return tuple(r.name for r in self.routes if r.matches(scope)[0] is Match.FULL)

    def html_response(self, path, html, *, name=None):
        from starlette.responses import HTMLResponse
        if not isinstance(html, str) or len(html.encode("utf-8")) > 1048576:
            raise ValueError("Invalid static HTML")
        def endpoint():
            return HTMLResponse(html)
        self.get(path, endpoint, name=name, response_class=HTMLResponse)
        return self

    def permanent_redirect(self, path, destination, *, name=None):
        return self.redirect(path, destination, status_code=308, name=name)

    def head_no_content(self, path, *, name=None):
        return self.no_content(path, name=name, method="HEAD")



class ServiceProvider:
    def register(self,container): pass
    def boot(self,app): pass

class Application(FastAPI):
    def __init__(self,router=None,*,settings=None,providers=(),debug=None,**kwargs):
        from .core_provider_dependency_order import ordered_providers
        providers=ordered_providers(providers)
        self.settings=settings or Settings.load()
        super().__init__(title=self.settings.name,debug=self.settings.debug if debug is None else debug,**kwargs)
        self.container=Container(); self.container.instance(Settings,self.settings)
        self.add_middleware(ScopeMiddleware,container=self.container)
        from .maintenance import Maintenance, MaintenanceMiddleware
        self.add_middleware(MaintenanceMiddleware,maintenance=Maintenance())
        if self.settings.cors_origins:
            self.add_middleware(CORSMiddleware,allow_origins=list(self.settings.cors_origins),allow_methods=['*'],allow_headers=['*'])
        if router is not None: self.include_router(router)
        for provider in providers: provider.register(self.container)
        for provider in providers: provider.boot(self)
