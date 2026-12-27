from fastapi import Request,HTTPException
_METHODS=frozenset({"GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS"})
def require_methods(*methods,head_with_get=False):
    if type(head_with_get) is not bool or not 1<=len(methods)<=64 or any(not isinstance(m,str) or m not in _METHODS for m in methods):raise ValueError("Invalid HTTP methods")
    allowed=set(methods)
    if head_with_get and "GET" in allowed:allowed.add("HEAD")
    header=", ".join(sorted(allowed))
    async def dependency(request:Request):
        if request.method not in allowed:raise HTTPException(405,"Method not allowed",headers={"Allow":header})
        return request.method
    return dependency

def normalize_methods(methods):
    if not isinstance(methods,(tuple,list,set,frozenset)) or not methods or any(not isinstance(m,str) or m not in {"GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS"} for m in methods):raise ValueError("Invalid HTTP methods")
    return tuple(sorted(set(methods)))

def allow_value(methods):
    return ", ".join(normalize_methods(methods))

def method_allowed(method,methods):
    return method in normalize_methods(methods)

def with_head(methods):
    allowed=set(normalize_methods(methods))
    if "GET" in allowed:allowed.add("HEAD")
    return tuple(sorted(allowed))

def intersect_methods(left,right):
    return tuple(sorted(set(normalize_methods(left))&set(normalize_methods(right))))

def method_report(method,methods):
    allowed=normalize_methods(methods)
    return {"method":method,"allowed":method in allowed,"allow":", ".join(allowed)}

def require_safe_methods():
    return require_methods("GET","HEAD","OPTIONS")

def require_with_head(*methods):
    return require_methods(*with_head(methods))

def require_intersection(left,right):
    return require_methods(*intersect_methods(left,right))

def method_policy(methods,*,allow_head=False):
    if type(allow_head) is not bool:raise ValueError("Invalid policy")
    allowed=with_head(methods) if allow_head else normalize_methods(methods)
    return {"methods":allowed,"allow":allow_value(allowed),"dependency":require_methods(*allowed)}

def method_union(left,right):
    return tuple(sorted(set(normalize_methods(left)) | set(normalize_methods(right))))


def method_difference(left,right):
    return tuple(sorted(set(normalize_methods(left)) - set(normalize_methods(right))))


def method_is_safe(method):
    return method in {"GET","HEAD","OPTIONS"}


def method_is_idempotent(method):
    return method in {"GET","HEAD","OPTIONS","PUT","DELETE"}


def method_require_subset(methods,allowed):
    selected=normalize_methods(methods)
    if not set(selected)<=set(normalize_methods(allowed)):
        raise ValueError("method outside policy")
    return selected


def method_policy_table(routes):
    if not isinstance(routes,dict) or len(routes)>1000:
        raise ValueError("invalid route policy")
    if any(not isinstance(path,str) or not path.startswith("/") for path in routes):
        raise ValueError("invalid route path")
    return {path:normalize_methods(methods) for path,methods in routes.items()}


def method_route_policy(routes,path):
    table=method_policy_table(routes)
    if path not in table:
        raise KeyError(path)
    return method_policy(table[path])


def method_route_dependency(routes,path):
    return method_route_policy(routes,path)["dependency"]


def method_route_report(routes,path,method):
    table=method_policy_table(routes)
    if path not in table:
        return {"path":path,"known":False,"allowed":False,"allow":""}
    return {"path":path,"known":True,**method_report(method,table[path])}


def method_policy_conflicts(routes,allowed):
    table=method_policy_table(routes)
    allowed=set(normalize_methods(allowed))
    return {path:tuple(m for m in methods if m not in allowed)
            for path,methods in table.items() if not set(methods)<=allowed}

def method_safe_subset(methods):
    return tuple(v for v in normalize_methods(methods) if method_is_safe(v))

def method_unsafe_subset(methods):
    return tuple(v for v in normalize_methods(methods) if not method_is_safe(v))

def method_idempotent_subset(methods):
    return tuple(v for v in normalize_methods(methods) if method_is_idempotent(v))

def method_routes_for(routes,method):
    normalize_methods([method])
    return tuple(sorted(k for k,v in method_policy_table(routes).items() if method in v))

def method_policy_inventory(routes):
    from collections import Counter
    return dict(Counter(method for values in method_policy_table(routes).values() for method in values))

def method_policy_difference(previous,current):
    a,b=map(method_policy_table,(previous,current))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':{k:{'added':tuple(sorted(set(b[k])-set(a[k]))),'removed':tuple(sorted(set(a[k])-set(b[k])))} for k in sorted(a.keys()&b.keys()) if a[k]!=b[k]}}

def method_policy_require_allowed(routes,allowed):
    table=method_policy_table(routes)
    if method_policy_conflicts(table,allowed): raise ValueError('Route outside method policy')
    return table

def method_policy_require_safe(routes):
    return method_policy_require_allowed(routes,['GET','HEAD','OPTIONS'])

def method_policy_head_expansion(routes):
    return {k:with_head(v) for k,v in method_policy_table(routes).items()}

def method_policy_audit(routes):
    table=method_policy_table(routes)
    return {'routes':len(table),'methods':method_policy_inventory(table),'unsafe_routes':tuple(sorted(k for k,v in table.items() if method_unsafe_subset(v))),'non_idempotent_routes':tuple(sorted(k for k,v in table.items() if any(not method_is_idempotent(i) for i in v)))}

class RouteMethodMiddleware:
    """Exact-path opt-in method restrictions, not a replacement for routing."""
    def __init__(self,app,*,routes,head_with_get=False,enabled=True):
        from types import MappingProxyType
        if not callable(app) or type(enabled) is not bool or type(head_with_get) is not bool:raise ValueError("Invalid middleware policy")
        table=method_policy_table(routes)
        if any(len(p)>2048 or p.startswith("//") or any(ord(c)<32 or ord(c)==127 or c in "?#" for c in p) for p in table):raise ValueError("Invalid route path")
        self.routes=MappingProxyType({p:with_head(m) if head_with_get else m for p,m in table.items()})
        self.app,self.enabled=app,enabled

    async def __call__(self,scope,receive,send):
        if not self.enabled or scope.get("type")!="http":
            return await self.app(scope,receive,send)
        allowed=self.routes.get(scope.get("path"))
        if allowed is None or scope.get("method") in allowed:
            return await self.app(scope,receive,send)
        from starlette.responses import JSONResponse
        response=JSONResponse({"detail":"Method not allowed"},status_code=405,headers={"Allow":allow_value(allowed),"Cache-Control":"no-store"})
        return await response(scope,receive,send)

def install_route_method_policy(app,**options):
    app.add_middleware(RouteMethodMiddleware,**options)
    return app
