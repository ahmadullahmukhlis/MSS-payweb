from fastapi import Request

def resolve_service(key):
    def dependency(request:Request):
        container=request.app.container
        return container.resolve(key)
    return dependency
