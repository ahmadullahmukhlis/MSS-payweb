from fastapi.routing import APIRoute
from starlette.routing import Mount
from collections.abc import Mapping
from itertools import islice
import re

def unexpected_methods(app,*,approved,include_safe=False,include_mounts=False):
    if not isinstance(approved,Mapping) or len(approved)>1000 or type(include_safe) is not bool or type(include_mounts) is not bool:raise ValueError("Invalid route method policy")
    allowed={}
    for path,methods in approved.items():
        if not isinstance(path,str) or not path.startswith("/") or len(path)>2048 or isinstance(methods,(str,bytes)):raise ValueError("Invalid route inventory")
        raw=tuple(islice(methods,33))
        if len(raw)>32 or any(not isinstance(m,str) or not re.fullmatch(r"[A-Z]{1,32}",m) for m in raw):raise ValueError("Invalid method inventory")
        allowed[path]=frozenset(raw)
    missing=[]
    def walk(routes,prefix="",ancestors=frozenset(),depth=0):
        if depth>32:raise ValueError("Mount depth exceeds budget")
        for route in routes:
            if isinstance(route,APIRoute):
                path=prefix+route.path
                for method in route.methods or ():
                    if (include_safe or method not in ("GET","HEAD","OPTIONS")) and method not in allowed.get(path,()):missing.append((path,method))
            elif include_mounts and isinstance(route,Mount) and id(route) not in ancestors:
                walk(route.routes,prefix+route.path,ancestors|{id(route)},depth+1)
    walk(app.routes)
    return sorted(missing)
