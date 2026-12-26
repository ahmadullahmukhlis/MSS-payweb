"""Issue and verify signed read-only URLs for explicitly registered routes."""
from dataclasses import dataclass
from collections.abc import Mapping
from urllib.parse import urlsplit
from types import MappingProxyType
from fastapi import Request,HTTPException
from .orm_tools import sync_call
import re
from .signed_urls import SignedURLs

@dataclass(frozen=True)
class SignedRoute:
    path: str
    required: tuple = ()
    optional: tuple = ()
    ttl: int = 300

class SignedRouteRegistry:
    def __init__(self, signer, routes):
        if not isinstance(signer,SignedURLs) or not isinstance(routes,Mapping) or not 1<=len(routes)<=100:
            raise ValueError("Invalid signed route registry")
        self.signer=signer
        self.routes=MappingProxyType(dict(routes))
        paths=set()
        for name,route in self.routes.items():
            if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}",name) or not isinstance(route,SignedRoute):
                raise ValueError("Invalid route entry")
            if not isinstance(route.path,str) or not re.fullmatch(r"/[A-Za-z0-9_./~-]{0,1023}",route.path) or "//" in route.path or any(p in (".","..") for p in route.path.split("/")) or route.path in paths:
                raise ValueError("Invalid or duplicate route path")
            if type(route.ttl) is not int or not 1<=route.ttl<=signer.max_ttl:
                raise ValueError("Invalid route TTL")
            if type(route.required) is not tuple or type(route.optional) is not tuple:
                raise ValueError("Expected immutable query schema")
            keys=route.required+route.optional
            if len(keys)>20 or any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z0-9_.~-]{1,80}",k) or k=="signature" for k in keys) or len(set(keys))!=len(keys):
                raise ValueError("Invalid route query schema")
            paths.add(route.path)

    def _check(self,name,params):
        if not isinstance(name,str) or name not in self.routes:
            raise ValueError("Unknown signed route")
        route=self.routes[name]
        if not isinstance(params,Mapping) or not set(route.required)<=params.keys() or not params.keys()<=set(route.required+route.optional):
            raise ValueError("Unexpected signed route parameters")
        return route

    def issue(self,name,params):
        route=self._check(name,params)
        return self.signer.temporary(route.path,params,ttl=route.ttl)

    def verify(self,name,url,*,method="GET"):
        if not isinstance(name,str) or name not in self.routes or not isinstance(url,str) or len(url)>17000 or any(ord(c)<32 or ord(c)==127 for c in url):
            raise ValueError("Invalid signed route URL")
        route=self.routes[name]
        parsed=urlsplit(url)
        if parsed.scheme or parsed.netloc or parsed.fragment or parsed.path!=route.path:
            raise ValueError("Unexpected signed route path")
        result=self.signer.verify_url(url,method=method)
        self._check(name,result)
        return result

    def catalog(self):
        return {name:{"path":route.path,"required":route.required,"optional":route.optional,"ttl":route.ttl}
                for name,route in self.routes.items()}

    def issue_many(self,requests):
        if not isinstance(requests,(list,tuple)) or not 1<=len(requests)<=100:
            raise ValueError("Invalid signed route batch")
        if any(not isinstance(row,(tuple,list)) or len(row)!=2 for row in requests):
            raise ValueError("Invalid signed route entry")
        return tuple(self.issue(name,params) for name,params in requests)

    def verify_many(self,requests):
        if not isinstance(requests,(list,tuple)) or not 1<=len(requests)<=100:
            raise ValueError("Invalid signed route batch")
        if any(not isinstance(row,(tuple,list)) or len(row)!=2 for row in requests):
            raise ValueError("Invalid signed route entry")
        return tuple(self.verify(name,url) for name,url in requests)

    def dependency(self,name,*,authorize=None):
        if not isinstance(name,str) or name not in self.routes:
            raise ValueError("Unknown signed route")
        if authorize is not None and not callable(authorize):raise TypeError("Expected route policy")
        route=self.routes[name]
        def require(request:Request):
            try:
                if request.scope.get("path")!=route.path:raise ValueError("Unexpected path")
                params=self.signer.require(request)
                self._check(name,params)
                if authorize is not None and sync_call(authorize,request,dict(params)) is not True:
                    raise ValueError("Route denied")
                return params
            except (ValueError,PermissionError):
                raise HTTPException(403,"Invalid or expired signed route",headers={"Cache-Control":"private, no-store"}) from None
        return require
