"""Authorized asynchronous pagination using existing resource contracts."""
from inspect import isawaitable, iscoroutinefunction
from itertools import islice

from fastapi import Depends, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from starlette.responses import Response

from .pagination_resource_contract import (
    checked_resource, expected_page_rows, page_query_options, page_offset,
)
from .storage_atomic_json_document import document_bytes

_PRIVATE = {"Cache-Control": "private, no-store"}


async def _call(callback, *args):
    value = await callback(*args) if iscoroutinefunction(callback) else await run_in_threadpool(callback, *args)
    return await value if isawaitable(value) else value


async def _take_async(items, count):
    iterator = aiter(items)
    result = []
    try:
        for _ in range(count):
            try:
                result.append(await anext(iterator))
            except StopAsyncIteration:
                break
    finally:
        close = getattr(iterator, "aclose", None)
        if callable(close):
            await close()
    return result


def _take_sync(items, count):
    iterator = iter(items)
    try:
        return list(islice(iterator, count))
    finally:
        close = getattr(iterator, "close", None)
        if callable(close):
            close()


class AsyncPageResource:
    """Fetch principal-scoped pages with bounded rows and response bytes."""

    def __init__(self, fetch, serialize, authorize, *, url, default_size=20,
                 maximum_size=100, maximum_bytes=1048576, identity=None):
        if not all(callable(fn) for fn in (fetch, serialize, authorize)):
            raise TypeError("Expected page callbacks")
        if identity is not None and not callable(identity):
            raise TypeError("Expected identity callback")
        page_query_options({}, default_size=default_size, maximum_size=maximum_size)
        if type(maximum_bytes) is not int or not 1 <= maximum_bytes <= 16777216:
            raise ValueError("Invalid response budget")
        # Validate trusted application URL before the first request.
        checked_resource([], total=0, page=1, size=default_size, url=url,
                         serialize=lambda item: item, maximum_size=maximum_size)
        self.fetch = fetch
        self.serialize = serialize
        self.authorize = authorize
        self.identity = identity
        self.url = url
        self.default_size = default_size
        self.maximum_size = maximum_size
        self.maximum_bytes = maximum_bytes

    def options(self, query):
        return page_query_options(query, default_size=self.default_size,
                                  maximum_size=self.maximum_size)

    async def resource(self, principal, *, page=1, size=None):
        if principal is None or await _call(self.authorize, principal) is not True:
            raise PermissionError("Page denied")
        options = self.options({"page": page, "size": size})
        page, size = options["page"], options["size"]
        result = await _call(self.fetch, principal, page_offset(page, size), size)
        if not isinstance(result, (tuple, list)) or len(result) != 2:
            raise ValueError("Expected total and items")
        total, items = result
        expected = expected_page_rows(total, page, size, maximum_size=self.maximum_size)
        rows = (await _take_async(items, expected + 1) if hasattr(items, "__aiter__")
                else await run_in_threadpool(_take_sync, items, expected + 1))
        if len(rows) != expected:
            raise ValueError("Page row count differs from metadata")
        if self.identity is not None:
            seen = set()
            for item in rows:
                key = await _call(self.identity, principal, item)
                if key is None or key in seen:
                    raise ValueError("Invalid or duplicate page identity")
                seen.add(key)
        values = [await _call(self.serialize, principal, item) for item in rows]
        return checked_resource(values, total=total, page=page, size=size, url=self.url,
                                serialize=lambda item: item, maximum_size=self.maximum_size)

    async def response(self, principal, **options):
        value = await self.resource(principal, **options)
        raw = await run_in_threadpool(document_bytes, value, maximum=self.maximum_bytes)
        return Response(raw, media_type="application/json", headers=_PRIVATE)

    def endpoint(self, current_user):
        if not callable(current_user):
            raise TypeError("Expected authentication dependency")
        async def endpoint(request: Request, user=Depends(current_user)):
            if user is None:
                raise HTTPException(401, "Authentication required", headers=_PRIVATE)
            try:
                options = self.options(request.query_params)
            except ValueError:
                raise HTTPException(400, "Invalid pagination", headers=_PRIVATE) from None
            try:
                return await self.response(user, **options)
            except PermissionError:
                raise HTTPException(403, "Page denied", headers=_PRIVATE) from None
            except (ValueError, OverflowError, TypeError):
                raise HTTPException(500, "Page unavailable", headers=_PRIVATE) from None
        return endpoint

    def install(self, app, path, current_user):
        if not isinstance(path, str) or not path.startswith("/") or path.startswith("//"):
            raise ValueError("Invalid route")
        endpoint = self.endpoint(current_user)
        app.add_api_route(path, endpoint, methods=["GET"])
        return endpoint
