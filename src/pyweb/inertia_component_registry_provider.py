from .inertia import Inertia
from .core import ServiceProvider
import re
class Pages:
    def __init__(self,inertia,names):
        self.inertia=inertia
        self.names=frozenset(validate_names(names))
    def render(self,request,name,props=None,**options):
        if name not in self.names:raise ValueError("Unregistered page")
        return self.inertia.render(request,name,props,**options)
class PagesProvider(ServiceProvider):
    def __init__(self,names,**options):self.pages=Pages(Inertia(**options),names)
    def register(self,container):container.instance(Pages,self.pages)

def validate_names(names):
    from itertools import islice
    if isinstance(names,str):
        raise ValueError("Expected component collection")
    names=tuple(islice(names,501))
    if not 1<=len(names)<=500 or any(not isinstance(n,str) or len(n)>200 or not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",n) for n in names) or len(set(names))!=len(names):
        raise ValueError("Invalid components")
    return names

def component_names(pages):
    return tuple(sorted(pages.names))

def components_under(pages,prefix):
    validate_names([prefix])
    return tuple(n for n in component_names(pages) if n.startswith(prefix+"/"))

def require_component(pages,name):
    validate_names([name])
    if name not in pages.names:
        raise LookupError("Unregistered component")
    return name

def missing_components(pages,names):
    return tuple(n for n in validate_names(names) if n not in pages.names)

def component_changes(previous,current):
    a,b=previous.names,current.names
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

def restrict_pages(pages,names):
    names=validate_names(names)
    if missing_components(pages,names):
        raise LookupError("Component not registered")
    return Pages(pages.inertia,names)

def extend_pages(pages,names):
    return Pages(pages.inertia,validate_names((*component_names(pages),*validate_names(names))))

def render_authorized(pages,request,name,props=None,*,authorize,**options):
    require_component(pages,name)
    from .orm_tools import sync_call
    if not callable(authorize) or sync_call(authorize,request,name) is not True:
        raise PermissionError("Page denied")
    return pages.render(request,name,props,**options)

def registry_report(pages):
    names=component_names(pages)
    return {"components":names,"count":len(names),"namespaces":tuple(sorted({n.split("/")[0] for n in names if "/" in n}))}

def page_route_contract(pages,routes):
    if not isinstance(routes,dict) or not 1<=len(routes)<=500:raise ValueError("Invalid route inventory")
    result={}
    for route,row in routes.items():
        if not isinstance(route,str) or not route.startswith("/") or not isinstance(row,dict) or set(row)!={"component","required"}:raise ValueError("Invalid page route")
        require_component(pages,row["component"])
        required=row["required"]
        if not isinstance(required,(list,tuple)) or len(required)>100 or any(not isinstance(k,str) or not k for k in required) or len(set(required))!=len(required):raise ValueError("Invalid required props")
        result[route]={"component":row["component"],"required":tuple(required)}
    return result

def page_route_component(pages,routes,route):
    return page_route_contract(pages,routes)[route]["component"]

def page_route_props(pages,routes,route,props):
    row=page_route_contract(pages,routes)[route]
    if not isinstance(props,dict) or not set(row["required"])<=props.keys():raise ValueError("Required prop missing")
    return dict(props)

def page_route_render(pages,routes,route,request,props,*,authorize,**options):
    name=page_route_component(pages,routes,route)
    return render_authorized(pages,request,name,page_route_props(pages,routes,route,props),authorize=authorize,**options)

def page_route_loader(pages,routes,route,loader,authorize):
    from .orm_tools import sync_call
    contract=page_route_contract(pages,routes)[route]
    name,required=contract["component"],frozenset(contract["required"])
    if not callable(loader) or not callable(authorize):raise TypeError("Expected callbacks")
    def endpoint(request):
        if sync_call(authorize,request,name) is not True:raise PermissionError("Page denied")
        props=sync_call(loader,request)
        if not isinstance(props,dict) or not required<=props.keys():raise ValueError('Required prop missing')
        return pages.render(request,name,dict(props))
    return endpoint

def page_route_inventory(pages,routes):
    rows=page_route_contract(pages,routes)
    return {name:tuple(sorted(k for k,v in rows.items() if v["component"]==name)) for name in component_names(pages)}

def page_route_unused(pages,routes):
    return tuple(k for k,v in page_route_inventory(pages,routes).items() if not v)

def page_route_require_coverage(pages,routes):
    if page_route_unused(pages,routes):raise ValueError("Unmapped component")
    return page_route_contract(pages,routes)

def page_route_changes(pages,previous,current):
    a,b=map(lambda x:page_route_contract(pages,x),(previous,current))
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def page_route_report(pages,routes):
    rows=page_route_contract(pages,routes)
    return {"routes":len(rows),"components":len({r["component"] for r in rows.values()}),"unused":page_route_unused(pages,routes),"required_props":sum(len(r["required"]) for r in rows.values())}
