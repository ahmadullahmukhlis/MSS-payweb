"""Opt-in route-specific POST method overrides with explicit authorization."""
from collections.abc import Mapping
from inspect import isawaitable, iscoroutinefunction

from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse

from .http_method_override import override_allowed_methods, override_header_values, override_strip


def override_routes(routes):
    if not isinstance(routes, Mapping) or not 1 <= len(routes) <= 200:
        raise ValueError("Invalid override routes")
    result = {}
    for path, methods in routes.items():
        if (not isinstance(path, str) or not path.startswith("/") or path.startswith("//")
                or len(path) > 2048 or any(c in path for c in ("?", "#", chr(92), "%"))
                or any(ord(c) < 33 or ord(c) == 127 for c in path)
                or any(part in (".", "..") for part in path.split("/"))):
            raise ValueError("Invalid override path")
        result[path] = override_allowed_methods(methods)
    return result


class RouteMethodOverride:
    def __init__(self, app, *, routes, authorize, reject_non_post=True):
        if not callable(app) or not callable(authorize):
            raise TypeError("Application and authorization required")
        if type(reject_non_post) is not bool:
            raise ValueError("Invalid method policy")
        self.app = app
        self.routes = override_routes(routes)
        self.authorize = authorize
        self.reject_non_post = reject_non_post

    @staticmethod
    def error(status):
        message = "Method override denied" if status == 403 else "Invalid method override"
        return JSONResponse({"detail": message}, status_code=status,
                            headers={"Cache-Control": "no-store"})

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            return await self.app(scope, receive, send)
        try:
            values = override_header_values(scope.get("headers", []))
        except (ValueError, TypeError):
            return await self.error(400)(scope, receive, send)
        if not values:
            return await self.app(scope, receive, send)
        if scope.get("method") != "POST":
            if self.reject_non_post:
                return await self.error(400)(scope, receive, send)
            return await self.app(override_strip(scope), receive, send)
        if len(values) != 1 or not isinstance(values[0], bytes):
            return await self.error(400)(scope, receive, send)
        try:
            target = values[0].decode("ascii")
        except UnicodeError:
            return await self.error(400)(scope, receive, send)
        if target not in ("PUT", "PATCH", "DELETE"):
            return await self.error(400)(scope, receive, send)
        path = scope.get("path")
        if target not in self.routes.get(path, ()):
            return await self.error(403)(scope, receive, send)
        # Reject encoded aliases where the raw URL disagrees with the route.
        raw = scope.get("raw_path")
        if raw is not None and raw != path.encode("utf-8"):
            return await self.error(400)(scope, receive, send)
        if iscoroutinefunction(self.authorize):
            permitted = await self.authorize(scope, target)
        else:
            permitted = await run_in_threadpool(self.authorize, scope, target)
            if isawaitable(permitted):
                permitted = await permitted
        if permitted is not True:
            return await self.error(403)(scope, receive, send)
        resolved = override_strip(scope)
        resolved["method"] = target
        await self.app(resolved, receive, send)


def install_route_method_override(app, **options):
    app.add_middleware(RouteMethodOverride, **options)
    return app
