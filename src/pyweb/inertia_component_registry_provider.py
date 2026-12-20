from .inertia import Inertia
from .core import ServiceProvider
import re
class Pages:
    def __init__(self,inertia,names):
        self.inertia=inertia
        self.names=frozenset(names)
        if not self.names or any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",n) for n in self.names):raise ValueError("Invalid component names")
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
    if not callable(authorize) or authorize(request,name) is not True:
        raise PermissionError("Page denied")
    return pages.render(request,name,props,**options)

def registry_report(pages):
    names=component_names(pages)
    return {"components":names,"count":len(names),"namespaces":tuple(sorted({n.split("/")[0] for n in names if "/" in n}))}
