from fastapi.routing import APIRoute
from .core_router_versioned_group import _http_route_inventory
class RouteContract:
    def __init__(self,required):
        self.required=frozenset((method.upper(),path) for method,path in required)
        if not self.required or any(not path.startswith("/") for _,path in self.required):raise ValueError("Required routes missing")
    def missing(self,app):
        found={(method,row['path']) for row in _http_route_inventory(app,api_only=True) for method in row['methods']}
        return sorted(self.required-found)
    def verify(self,app):
        missing=self.missing(app)
        if missing:raise RuntimeError("Required application routes missing")
        return True

def validate_route_spec(spec):
    if not isinstance(spec,dict) or set(spec)!={"method","path","name","in_schema"} or spec["method"] not in ("GET","POST","PUT","PATCH","DELETE","OPTIONS","HEAD") or not isinstance(spec["path"],str) or not spec["path"].startswith("/") or len(spec["path"])>512 or not isinstance(spec["name"],str) or not spec["name"] or type(spec["in_schema"]) is not bool:raise ValueError("Invalid route specification")
    return dict(spec)

def validate_route_specs(specs):
    if not isinstance(specs,(tuple,list)) or not 1<=len(specs)<=1000:raise ValueError("Invalid route selection")
    rows=tuple(validate_route_spec(s) for s in specs)
    if len({(r["method"],r["path"]) for r in rows})!=len(rows):raise ValueError("Duplicate route specification")
    return rows

def route_metadata(app):
    rows=[]
    for route in app.routes:
        if isinstance(route,APIRoute):
            rows.extend({"method":method,"path":route.path,"name":route.name,"in_schema":route.include_in_schema} for method in sorted(route.methods or ()))
    return tuple(rows)

def duplicate_registrations(rows):
    from collections import Counter
    counts=Counter((r["method"],r["path"]) for r in rows)
    return tuple(sorted(k for k,v in counts.items() if v>1))

def route_contract_report(app,specs):
    expected=validate_route_specs(specs);rows=route_metadata(app)
    by_key={(r["method"],r["path"]):r for r in rows};missing=[];changed=[]
    for r in expected:
        key=(r["method"],r["path"])
        if key not in by_key:missing.append(key)
        elif by_key[key]!=r:changed.append(key)
    duplicates=duplicate_registrations(rows)
    return {"ready":not missing and not changed and not duplicates,"missing":tuple(missing),"changed":tuple(changed),"duplicates":duplicates}

def require_route_metadata(app,specs):
    report=route_contract_report(app,specs)
    if not report["ready"]:raise RuntimeError("Deployment route contract failed")
    return report

def schema_routes(app):
    return tuple(r for r in route_metadata(app) if r["in_schema"] is True)

def route_metadata_changes(previous,current):
    a,b=({(r["method"],r["path"]):r for r in route_metadata(x)} for x in (previous,current))
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def require_absent_routes(app,forbidden):
    if not isinstance(forbidden,(list,tuple)) or len(forbidden)>1000 or any(not isinstance(p,str) or not p.startswith("/") for p in forbidden):raise ValueError("Invalid forbidden paths")
    if any(r["path"] in forbidden for r in route_metadata(app)):raise RuntimeError("Forbidden route registered")
    return True

from .core import ServiceProvider
class MetadataRouteGuard(ServiceProvider):
    def __init__(self,specs):self.specs=validate_route_specs(specs)
    def boot(self,app):require_route_metadata(app,self.specs)

def route_metadata_count(app):
    return len(route_metadata(app))

def route_metadata_for_path(app,path):
    if not isinstance(path,str) or not path.startswith('/'): raise ValueError('Invalid path')
    return tuple(r for r in route_metadata(app) if r['path']==path)

def route_metadata_methods(app,path):
    return tuple(sorted({r['method'] for r in route_metadata_for_path(app,path)}))

def route_metadata_names(app):
    return tuple(sorted({r['name'] for r in route_metadata(app)}))

def route_hidden_metadata(app):
    return tuple(r for r in route_metadata(app) if not r['in_schema'])

def route_metadata_prefix(app,prefix):
    if not isinstance(prefix,str) or not prefix.startswith('/'): raise ValueError('Invalid prefix')
    return tuple(r for r in route_metadata(app) if r['path']==prefix or r['path'].startswith(prefix.rstrip('/')+'/'))

def route_metadata_digest(app):
    import hashlib,json
    rows=sorted(route_metadata(app),key=lambda r:(r['path'],r['method'],r['name']))
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def route_contract_coverage(app,specs):
    rows=validate_route_specs(specs);report=route_contract_report(app,rows)
    return {'required':len(rows),'matched':len(rows)-len(report['missing'])-len(report['changed']),'ready':report['ready']}

def route_require_methods(app,path,methods):
    if not isinstance(methods,(tuple,list)) or not methods or any(v not in ('GET','POST','PUT','PATCH','DELETE','OPTIONS','HEAD') for v in methods): raise ValueError('Invalid methods')
    actual=route_metadata_methods(app,path)
    if not set(methods)<=set(actual): raise RuntimeError('Required method missing')
    return actual

def route_require_digest(app,expected):
    import hmac,re
    if not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected): raise ValueError('Invalid digest')
    actual=route_metadata_digest(app)
    if not hmac.compare_digest(actual,expected): raise RuntimeError('Route metadata changed')
    return actual
