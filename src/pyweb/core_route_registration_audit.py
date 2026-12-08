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
