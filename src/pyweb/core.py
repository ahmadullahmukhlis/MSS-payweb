from fastapi import FastAPI, APIRouter, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .config import Settings
from inspect import signature
from threading import RLock

class Router(APIRouter):
    def _method(self, method, path, handler=None, **kwargs):
        decorator = self.api_route(path, methods=[method], **kwargs)
        return decorator(handler) if handler is not None else decorator
    def get(self,path,handler=None,**kwargs): return self._method('GET',path,handler,**kwargs)
    def post(self,path,handler=None,**kwargs): return self._method('POST',path,handler,**kwargs)
    def put(self,path,handler=None,**kwargs): return self._method('PUT',path,handler,**kwargs)
    def patch(self,path,handler=None,**kwargs): return self._method('PATCH',path,handler,**kwargs)
    def delete(self,path,handler=None,**kwargs): return self._method('DELETE',path,handler,**kwargs)
    def group(self,prefix,router,**kwargs): self.include_router(router,prefix=prefix,**kwargs)
    def resource(self, path, controller, *, name=None, only=None):
        """Register explicit REST actions and stable route names from a controller instance."""
        if not path.startswith('/') or path == '/' or '{' in path or '}' in path:
            raise ValueError('Resource path must be a static, non-root path')
        path = path.rstrip('/')
        name = name or path.strip('/').replace('/', '.')
        actions = {'index': ('GET', ''), 'store': ('POST', ''),
                   'show': ('GET', '/{id}'), 'update': ('PUT', '/{id}'),
                   'destroy': ('DELETE', '/{id}')}
        selected = tuple(actions) if only is None else tuple(only)
        if len(set(selected)) != len(selected) or any(action not in actions for action in selected):
            raise ValueError('Unknown or duplicate resource action')
        endpoints = [(action, getattr(controller, action, None)) for action in selected]
        if any(not callable(handler) for _, handler in endpoints):
            raise ValueError('Controller must implement each selected resource action')
        for action, handler in endpoints:
            method, suffix = actions[action]
            self.add_api_route(path + suffix, handler, methods=[method], name=f'{name}.{action}')
        return self


class Container:
    def __init__(self): self._bindings={}; self._instances={}; self._lock=RLock()
    def bind(self,key,factory,*,singleton=False):
        with self._lock:
            self._bindings[key]=(factory,singleton); self._instances.pop(key,None)
    def instance(self,key,value):
        with self._lock: self._instances[key]=value
    def resolve(self,key):
        with self._lock:
            if key in self._instances: return self._instances[key]
            if key not in self._bindings: raise KeyError(key)
            factory,singleton=self._bindings[key]; value=factory(self)
            if singleton: self._instances[key]=value
            return value

class ServiceProvider:
    def register(self,container): pass
    def boot(self,app): pass

class Application(FastAPI):
    def __init__(self,router=None,*,settings=None,providers=(),debug=None,**kwargs):
        self.settings=settings or Settings.load()
        super().__init__(title=self.settings.name,debug=self.settings.debug if debug is None else debug,**kwargs)
        self.container=Container(); self.container.instance(Settings,self.settings)
        if self.settings.cors_origins:
            self.add_middleware(CORSMiddleware,allow_origins=list(self.settings.cors_origins),allow_methods=['*'],allow_headers=['*'])
        if router is not None: self.include_router(router)
        for provider in providers: provider.register(self.container)
        for provider in providers: provider.boot(self)
