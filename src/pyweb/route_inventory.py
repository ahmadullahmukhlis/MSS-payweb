"""Route inventory compatible with both flat and deferred included routers."""
def routes(app):
    # OpenAPI is the public interface that resolves included HTTP routers.
    # Direct route objects supply names, hidden routes and WebSocket entries
    # where the installed FastAPI version exposes them.
    items = {}
    covered = set()
    for route in app.routes:
        path = getattr(route, 'path', None)
        if not isinstance(path, str):
            continue
        methods = sorted(getattr(route, 'methods', None) or ['WS'])
        for method in methods:
            covered.add((method, path))
        items[(','.join(methods), path)] = getattr(route, 'name', '') or ''
    for path, operations in app.openapi().get('paths', {}).items():
        for method, operation in operations.items():
            if method.upper() not in {'GET','POST','PUT','PATCH','DELETE','HEAD','OPTIONS','TRACE'}:
                continue
            if (method.upper(), path) not in covered:
                items[(method.upper(), path)] = operation.get('operationId', '')
    return [(methods, path, name) for (methods, path), name in sorted(items.items(), key=lambda pair: (pair[0][1], pair[0][0]))]


def filter_routes(app, *, method=None, prefix=None):
    """Filter by exact HTTP method and path segment boundary."""
    if method is not None and method not in {"GET","POST","PUT","PATCH","DELETE","HEAD","OPTIONS","TRACE","WS"}:
        raise ValueError("Unknown route method")
    if prefix is not None and (not isinstance(prefix, str) or not prefix.startswith("/") or "?" in prefix or "#" in prefix):
        raise ValueError("Invalid route prefix")
    prefix = prefix.rstrip("/") if prefix is not None else None
    return [(methods, path, name) for methods, path, name in routes(app)
            if (method is None or method in methods.split(","))
            and (prefix is None or path == prefix or path.startswith(prefix + "/"))]
