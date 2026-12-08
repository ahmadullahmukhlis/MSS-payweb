from fastapi.routing import APIRoute

def unprotected_routes(app,*,authentication,public=()):
    accepted=tuple(authentication)
    if not accepted:raise ValueError("Authentication dependencies required")
    exempt=set(public)
    def covered(dependant):
        return any(any(child.call is check for check in accepted) or covered(child) for child in dependant.dependencies)
    missing=[]
    for route in app.routes:
        if isinstance(route,APIRoute):
            for method in sorted(route.methods or ()):
                if (method,route.path) not in exempt and not covered(route.dependant):
                    missing.append((method,route.path))
    return sorted(missing)
