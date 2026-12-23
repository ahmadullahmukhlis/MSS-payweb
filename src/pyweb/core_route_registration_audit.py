from collections import defaultdict
from fastapi.routing import APIRoute

def route_conflicts(app):
    names=defaultdict(list)
    paths=defaultdict(list)
    for route in app.routes:
        if not isinstance(route,APIRoute):continue
        names[route.name].append(route.path)
        for method in sorted(route.methods or ()):
            paths[(method,route.path_format)].append(route.name)
    return {"names":{k:v for k,v in names.items() if len(v)>1},"paths":[{"method":k[0],"path":k[1],"routes":v} for k,v in sorted(paths.items()) if len(v)>1]}

def route_shape(path):
    import re
    if not isinstance(path,str) or not path.startswith('/'):raise ValueError('Invalid route path')
    return re.sub(r'\{[A-Za-z_][A-Za-z0-9_]*(?::([^{}]+))?\}',lambda m:'{'+(m.group(1) or 'str')+'}',path)

def route_shape_conflicts(app):
    rows=defaultdict(list)
    for route in app.routes:
        if isinstance(route,APIRoute):
            for method in route.methods or ():rows[(method,route_shape(route.path))].append(route.name)
    return {key:tuple(names) for key,names in rows.items() if len(names)>1}

def route_static_shadows(app):
    rows=[r for r in app.routes if isinstance(r,APIRoute)];result=[]
    for index,route in enumerate(rows):
        if '{' in route.path:continue
        for earlier in rows[:index]:
            if '{' not in earlier.path or not earlier.path_regex.fullmatch(route.path):continue
            for method in sorted((earlier.methods or set())&(route.methods or set())):result.append({'method':method,'path':route.path,'shadowed':route.name,'by':earlier.name})
    return tuple(result)

def route_operation_ids(app):
    rows=defaultdict(list)
    for path,operations in app.openapi().get('paths',{}).items():
        for method,operation in operations.items():
            if isinstance(operation,dict) and isinstance(operation.get('operationId'),str):rows[operation['operationId']].append((method.upper(),path))
    return {k:tuple(v) for k,v in rows.items()}

def route_operation_conflicts(app):
    return {k:v for k,v in route_operation_ids(app).items() if len(v)>1}

def route_schema_methods(app):
    allowed={'get','post','put','patch','delete','head','options','trace'}
    return frozenset((method.upper(),path) for path,operations in app.openapi().get('paths',{}).items() for method in operations if method in allowed)

def route_require_operations(app,required):
    if not isinstance(required,(list,tuple)) or len(required)>1000 or any(not isinstance(r,(tuple,list)) or len(r)!=2 or not all(isinstance(v,str) for v in r) for r in required):raise ValueError('Invalid operation contract')
    missing=set(map(tuple,required))-route_schema_methods(app)
    if missing:raise ValueError('Required route operation missing')
    return tuple(sorted(set(map(tuple,required))))

def route_openapi_changes(before,after):
    a,b=map(route_schema_methods,(before,after))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b))}

def route_startup_report(app):
    return {'exact':route_conflicts(app),'shape':route_shape_conflicts(app),'shadows':route_static_shadows(app),'operation_ids':route_operation_conflicts(app)}

def require_route_startup(app):
    report=route_startup_report(app)
    if any(report['exact'].values()) or report['shape'] or report['shadows'] or report['operation_ids']:raise RuntimeError('Route registration conflict')
    return report
