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

def method_inventory(app):
    result={}
    for route in app.routes:
        if isinstance(route,APIRoute):
            result.setdefault(route.path,set()).update(route.methods or ())
    return {path:tuple(sorted(methods)) for path,methods in sorted(result.items())}

def validate_approved(approved):
    if not isinstance(approved,dict) or len(approved)>1000:
        raise ValueError("Invalid route policy")
    valid={"GET","HEAD","OPTIONS","POST","PUT","PATCH","DELETE","TRACE","CONNECT"}
    for path,methods in approved.items():
        if not isinstance(path,str) or not path.startswith("/") or len(path)>2048 or not isinstance(methods,(tuple,list,set,frozenset)) or not methods or any(m not in valid for m in methods):
            raise ValueError("Invalid route method declaration")
    return {path:tuple(sorted(set(methods))) for path,methods in approved.items()}

def write_routes(app):
    return tuple((p,m) for p,methods in method_inventory(app).items() for m in methods if m not in ("GET","HEAD","OPTIONS"))

def missing_approved(app,approved):
    actual=method_inventory(app)
    return tuple(sorted((p,m) for p,methods in validate_approved(approved).items() for m in methods if m not in actual.get(p,())))

def exact_method_diff(app,approved):
    approved=validate_approved(approved)
    actual=method_inventory(app)
    return {"missing":missing_approved(app,approved),"unexpected":tuple(sorted((p,m) for p,methods in actual.items() for m in methods if m not in approved.get(p,())))}

def duplicate_methods(app):
    from collections import Counter
    counts=Counter((r.path,m) for r in app.routes if isinstance(r,APIRoute) for m in r.methods or ())
    return tuple(sorted(k for k,v in counts.items() if v>1))

def method_changes(previous,current):
    a={(p,m) for p,ms in method_inventory(previous).items() for m in ms}
    b={(p,m) for p,ms in method_inventory(current).items() for m in ms}
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

def method_report(app,approved):
    approved=validate_approved(approved)
    return {"routes":len(method_inventory(app)),"writes":write_routes(app),"unapproved_writes":tuple(unexpected_methods(app,approved=approved)),"missing":missing_approved(app,approved),"duplicates":duplicate_methods(app)}

def require_write_policy(app,approved):
    report=method_report(app,approved)
    if report["unapproved_writes"] or report["missing"] or report["duplicates"]:
        raise ValueError("Route method policy failed")
    return report

def require_exact_methods(app,approved):
    report=exact_method_diff(app,approved)
    if any(report.values()) or duplicate_methods(app):
        raise ValueError("Exact route policy failed")
    return report


def mounted_method_pairs(app,*,limit=10000):
    if type(limit) is not int or not 1<=limit<=100000:raise ValueError('Invalid route budget')
    rows=[];visited=0
    def walk(routes,prefix,ancestors,depth):
        nonlocal visited
        if depth>32:raise ValueError('Mount depth exceeded')
        for route in routes:
            visited+=1
            if visited>limit:raise ValueError('Route budget exceeded')
            if isinstance(route,APIRoute):
                rows.extend((prefix+route.path,m) for m in sorted(route.methods or ()))
                if len(rows)>limit:raise ValueError('Method budget exceeded')
            elif isinstance(route,Mount):
                if id(route) in ancestors:raise ValueError('Cyclic mount')
                walk(route.routes,prefix+route.path,ancestors|{id(route)},depth+1)
    walk(app.routes,'',set(),0)
    return tuple(rows)


def mounted_method_inventory(app,**options):
    rows={}
    for path,method in mounted_method_pairs(app,**options):rows.setdefault(path,set()).add(method)
    return {k:tuple(sorted(v)) for k,v in sorted(rows.items())}


def mounted_duplicate_methods(app,**options):
    from collections import Counter
    return tuple(sorted(k for k,v in Counter(mounted_method_pairs(app,**options)).items() if v>1))


def mounted_exact_diff(app,approved,**options):
    actual=set(mounted_method_pairs(app,**options));expected={(p,m) for p,ms in validate_approved(approved).items() for m in ms}
    return {'missing':tuple(sorted(expected-actual)),'unexpected':tuple(sorted(actual-expected))}


def mounted_policy_report(app,approved,**options):
    return {**mounted_exact_diff(app,approved,**options),'duplicates':mounted_duplicate_methods(app,**options)}


def require_mounted_policy(app,approved,**options):
    report=mounted_policy_report(app,approved,**options)
    if any(report.values()):raise ValueError('Mounted route policy failed')
    return report


def mounted_methods_for(app,path,**options):
    if not isinstance(path,str) or not path.startswith('/'):raise ValueError('Invalid path')
    return mounted_method_inventory(app,**options).get(path,())


def mounted_write_pairs(app,**options):
    return tuple(sorted(set((p,m) for p,m in mounted_method_pairs(app,**options) if m not in ('GET','HEAD','OPTIONS'))))


def mounted_method_changes(previous,current,**options):
    a=set(mounted_method_pairs(previous,**options));b=set(mounted_method_pairs(current,**options))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b))}


def mounted_method_counts(app,**options):
    from collections import Counter
    return dict(sorted(Counter(m for p,m in mounted_method_pairs(app,**options)).items()))
