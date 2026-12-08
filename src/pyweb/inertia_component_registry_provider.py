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
