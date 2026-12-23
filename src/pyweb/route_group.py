"""Composable route group descriptors for FastAPI routers."""
import re
from dataclasses import dataclass, replace
from fastapi.params import Depends

_SEGMENTS = re.compile(r"(?:/[A-Za-z0-9_-]+)*")
_NAMES = re.compile(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*")


@dataclass(frozen=True)
class RouteGroup:
    path_prefix: str = ""
    name_prefix: str = ""
    dependencies: tuple = ()
    tags: tuple = ()

    def __post_init__(self):
        if not isinstance(self.path_prefix, str) or not _SEGMENTS.fullmatch(self.path_prefix):
            raise ValueError("Invalid static route prefix")
        if self.name_prefix and not _NAMES.fullmatch(self.name_prefix):
            raise ValueError("Invalid route name prefix")
        deps = tuple(self.dependencies)
        tags = tuple(self.tags)
        if any(not isinstance(dep, Depends) for dep in deps):
            raise TypeError("Expected FastAPI Depends instances")
        if any(not isinstance(tag, str) or not tag.strip() for tag in tags):
            raise ValueError("Invalid route tags")
        object.__setattr__(self, "dependencies", deps)
        object.__setattr__(self, "tags", tags)

    def prefix(self, value):
        if not isinstance(value, str) or not _SEGMENTS.fullmatch(value):
            raise ValueError("Invalid static route prefix")
        return replace(self, path_prefix=self.path_prefix + value)

    def named(self, value):
        if not isinstance(value, str) or not _NAMES.fullmatch(value):
            raise ValueError("Invalid route name prefix")
        return replace(self, name_prefix=".".join(filter(None, (self.name_prefix, value))))

    def with_dependencies(self, *dependencies):
        return replace(self, dependencies=self.dependencies + dependencies)

    def tagged(self, *tags):
        return replace(self, tags=tuple(dict.fromkeys(self.tags + tags)))

    def group(self, *, prefix="", name="", dependencies=(), tags=()):
        result = self.prefix(prefix)
        if name:
            result = result.named(name)
        return result.with_dependencies(*dependencies).tagged(*tags)

    def path(self, path):
        if not isinstance(path, str) or not path.startswith("/") or "//" in path:
            raise ValueError("Expected absolute route path")
        if any(c in path for c in ("\\", "?", "#")) or any(ord(c) < 32 or ord(c) == 127 for c in path):
            raise ValueError("Invalid route path")
        if any(part in (".", "..") for part in path.split("/")):
            raise ValueError("Invalid route path")
        return self.path_prefix + path

    def route_name(self, name):
        if not isinstance(name, str) or not _NAMES.fullmatch(name):
            raise ValueError("Invalid route name")
        return ".".join(filter(None, (self.name_prefix, name)))

    def add(self, router, methods, path, handler, *, name, **options):
        if isinstance(methods, str):
            methods = (methods,)
        methods = tuple(dict.fromkeys(method.upper() for method in methods))
        if not methods or not set(methods) <= {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS", "TRACE"}:
            raise ValueError("Invalid HTTP methods")
        if {"dependencies", "tags", "endpoint"} & options.keys():
            raise ValueError("Use the group to configure inherited route options")
        router.add_api_route(self.path(path), handler, methods=list(methods),
                             name=self.route_name(name), dependencies=list(self.dependencies),
                             tags=list(self.tags), **options)
        return handler

    def url_for(self, router, name, **parameters):
        return router.url_path_for(self.route_name(name), **parameters)

    def describe(self):
        return {"prefix": self.path_prefix, "name_prefix": self.name_prefix,
                "tags": self.tags, "dependency_count": len(self.dependencies)}

    def get(self, router, path, handler, *, name, **options):
        return self.add(router, ['GET'], path, handler, name=name, **options)

    def post(self, router, path, handler, *, name, **options):
        return self.add(router, ['POST'], path, handler, name=name, **options)

    def put(self, router, path, handler, *, name, **options):
        return self.add(router, ['PUT'], path, handler, name=name, **options)

    def patch(self, router, path, handler, *, name, **options):
        return self.add(router, ['PATCH'], path, handler, name=name, **options)

    def delete(self, router, path, handler, *, name, **options):
        return self.add(router, ['DELETE'], path, handler, name=name, **options)

    def head(self, router, path, handler, *, name, **options):
        return self.add(router, ['HEAD'], path, handler, name=name, **options)

    def options(self, router, path, handler, *, name, **options):
        return self.add(router, ['OPTIONS'], path, handler, name=name, **options)

    def route(self, router, methods, path, *, name, **options):
        def decorator(handler):
            self.add(router, methods, path, handler, name=name, **options)
            return handler
        return decorator

    def without_tags(self):
        from dataclasses import replace
        return replace(self, tags=())

    def without_dependencies(self):
        from dataclasses import replace
        return replace(self, dependencies=())

    def with_prefix(self,value):
        return replace(self,path_prefix=value)

    def with_name_prefix(self,value):
        if not isinstance(value,str): raise ValueError('Invalid name prefix')
        return replace(self,name_prefix=value)

    def with_tags(self,*tags):
        return replace(self,tags=tuple(dict.fromkeys(tags)))

    def remove_tags(self,*tags):
        return replace(self,tags=tuple(tag for tag in self.tags if tag not in tags))

    def replace_dependencies(self,*dependencies):
        return replace(self,dependencies=dependencies)

    def remove_dependencies(self,*callbacks):
        if any(not callable(c) for c in callbacks): raise TypeError('Expected dependency callbacks')
        return replace(self,dependencies=tuple(d for d in self.dependencies if not any(d.dependency is c for c in callbacks)))

    def has_tag(self,tag):
        return tag in self.tags

    def has_dependency(self,callback):
        return any(d.dependency is callback for d in self.dependencies)

    def relative_path(self,path):
        self.path('/')
        if not isinstance(path,str) or not path.startswith(self.path_prefix+'/'): raise ValueError('Path outside route group')
        relative=path[len(self.path_prefix):]
        self.path(relative)
        return relative

    def relative_name(self,name):
        prefix=self.name_prefix+'.' if self.name_prefix else ''
        if not isinstance(name,str) or not name.startswith(prefix): raise ValueError('Name outside route group')
        relative=name[len(prefix):]
        self.route_name(relative)
        return relative

    def compose(self,other):
        if not isinstance(other,RouteGroup):
            raise TypeError("Expected RouteGroup")
        return self.group(prefix=other.path_prefix,name=other.name_prefix,dependencies=other.dependencies,tags=other.tags)

    def has_all_tags(self,*tags):
        return all(tag in self.tags for tag in tags)

    def has_all_dependencies(self,*callbacks):
        return all(self.has_dependency(callback) for callback in callbacks)

    def dependency_callbacks(self):
        return tuple(dep.dependency for dep in self.dependencies)

    def unique_dependencies(self):
        result=[]
        for dep in self.dependencies:
            if not any(existing.dependency is dep.dependency and existing.use_cache==dep.use_cache and getattr(existing,"scope",None)==getattr(dep,"scope",None) for existing in result):
                result.append(dep)
        return replace(self,dependencies=tuple(result))

    def contains_path(self,path):
        try: self.relative_path(path)
        except ValueError: return False
        return True

    def contains_name(self,name):
        try: self.relative_name(name)
        except ValueError: return False
        return True

    def trace(self,router,path,handler,*,name,**options):
        return self.add(router,["TRACE"],path,handler,name=name,**options)

    def route_catalog(self,router):
        result=[]
        for route in router.routes:
            path=getattr(route,"path",None); name=getattr(route,"name",None)
            if self.contains_path(path) and self.contains_name(name):
                result.append({"path":path,"name":name,"methods":tuple(sorted(getattr(route,"methods",None) or ()))})
        return tuple(result)

    def route_conflicts(self,router):
        from collections import Counter
        rows=self.route_catalog(router)
        counts=Counter((row["path"],method) for row in rows for method in row["methods"])
        return tuple(sorted(key for key,count in counts.items() if count>1))
