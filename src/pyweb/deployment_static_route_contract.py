from fastapi.routing import APIRoute
class RouteContract:
    def __init__(self,required):
        self.required=frozenset((method.upper(),path) for method,path in required)
        if not self.required or any(not path.startswith("/") for _,path in self.required):raise ValueError("Required routes missing")
    def missing(self,app):
        found={(method,route.path) for route in app.routes if isinstance(route,APIRoute) for method in route.methods or ()}
        return sorted(self.required-found)
    def verify(self,app):
        missing=self.missing(app)
        if missing:raise RuntimeError("Required application routes missing")
        return True
