"""Explicit application-owned component registration for GET pages."""
import re
from fastapi import APIRouter,Request,Depends
from pyweb.inertia import Inertia

class PageRouter:
    def __init__(self,inertia,*,dependencies=()):
        if not isinstance(inertia,Inertia):raise TypeError("Inertia adapter required")
        self.inertia=inertia
        self.router=APIRouter(dependencies=list(dependencies))
        self._paths=set()
        self._names=set()

    def page(self,path,component,*,name,props=None,authorize=None):
        if not isinstance(path,str) or not re.fullmatch(r"/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]*",path):
            raise ValueError("Expected static local route")
        if not isinstance(component,str) or len(component)>200 or not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",component):
            raise ValueError("Invalid component")
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,127}",name) or path in self._paths or name in self._names:
            raise ValueError("Invalid or duplicate page")
        if props is not None and not callable(props):raise TypeError("Request-scoped prop loader required")
        if authorize is not None and not callable(authorize):raise TypeError("Authorization dependency required")
        def endpoint(request:Request):
            return self.inertia.render(request,component,props(request) if props else None)
        self.router.add_api_route(path,endpoint,methods=["GET"],name=name,dependencies=[Depends(authorize)] if authorize is not None else [])
        self._paths.add(path);self._names.add(name)
        return self
