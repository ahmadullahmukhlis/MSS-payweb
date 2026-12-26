"""Principal-scoped search and hydration for remote multi-select controls."""
import asyncio
from contextlib import asynccontextmanager
from contextvars import ContextVar
import math
from inspect import isawaitable, iscoroutinefunction
from itertools import islice
import re

from fastapi import Depends, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from starlette.responses import Response

from .storage_atomic_json_document import document_bytes

_PRIVATE = {"Cache-Control": "private, no-store"}
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")


_deadline = ContextVar("remote_select_deadline", default=None)


def _check_deadline():
    end = _deadline.get()
    if end is not None and asyncio.get_running_loop().time() >= end:
        raise TimeoutError("Option operation expired")


@asynccontextmanager
async def _budget(seconds):
    end = asyncio.get_running_loop().time() + seconds
    inherited = _deadline.get()
    if inherited is not None:
        end = min(end, inherited)
    token = _deadline.set(end)
    try:
        timer = asyncio.timeout_at(end)
        async with timer:
            _check_deadline()
            yield
            _check_deadline()
        if timer.expired():
            raise TimeoutError("Option operation expired")
    finally:
        _deadline.reset(token)


async def _call(fn, *args):
    _check_deadline()
    value = await fn(*args) if iscoroutinefunction(fn) else await run_in_threadpool(fn, *args)
    if isawaitable(value):
        value = await value
    _check_deadline()
    return value


def _id(value):
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError("Invalid option ID")
    return value


def _text(value, maximum):
    if (not isinstance(value, str) or len(value) > maximum
            or any(ord(c) < 32 or ord(c) == 127 for c in value)):
        raise ValueError("Invalid option text")
    return value


def _rows(items, maximum):
    iterator = iter(items)
    try:
        return list(islice(iterator, maximum))
    finally:
        close = getattr(iterator, "close", None)
        if callable(close):
            close()

 
async def _bounded_rows(items, maximum):
    _check_deadline()
    if not hasattr(items, "__aiter__"):
        rows = await run_in_threadpool(_rows, items, maximum)
        _check_deadline()
        return rows
    iterator = aiter(items)
    rows = []
    try:
        for _ in range(maximum):
            try:
                _check_deadline()
                rows.append(await anext(iterator))
                _check_deadline()
            except StopAsyncIteration:
                break
    finally:
        close = getattr(iterator, "aclose", None)
        if callable(close):
            await close()
    _check_deadline()
    return rows


class RemoteSelect:
    """Application callbacks must filter rows by principal and implement stable ordering.

    IDs are strings. Hydration silently omits unavailable IDs, avoiding an
    existence oracle for records outside the caller's scope.
    """

    def __init__(self, search, hydrate, project, authorize, *, maximum=50,
                 max_selected=100, maximum_bytes=262144, timeout=15):
        if not all(callable(fn) for fn in (search, hydrate, project, authorize)):
            raise TypeError("Expected option callbacks")
        for value, cap in ((maximum, 200), (max_selected, 200), (maximum_bytes, 1048576)):
            if type(value) is not int or not 1 <= value <= cap:
                raise ValueError("Invalid option budget")
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 0 < timeout <= 120:
            raise ValueError("Invalid option timeout")
        self.timeout = timeout
        self.search = search
        self.hydrate = hydrate
        self.project = project
        self.authorize = authorize
        self.maximum = maximum
        self.max_selected = max_selected
        self.maximum_bytes = maximum_bytes

    async def _allow(self, principal):
        if principal is None or await _call(self.authorize, principal) is not True:
            raise PermissionError("Option access denied")

    async def _project(self, principal, rows):
        result = {}
        for row in rows:
            item = await _call(self.project, principal, row)
            if not isinstance(item, dict) or not {"id", "label"} <= item.keys() or item.keys() - {"id", "label", "disabled"}:
                raise ValueError("Invalid option projection")
            key = _id(item["id"])
            label = _text(item["label"], 256)
            disabled = item.get("disabled", False)
            if not label.strip() or type(disabled) is not bool or key in result:
                raise ValueError("Invalid or duplicate option")
            result[key] = {"id": key, "label": label, "disabled": disabled}
        return result

    async def search_options(self, principal, *, query="", offset=0, limit=None):
        async with _budget(self.timeout):
            return await self._search_options(principal, query=query, offset=offset, limit=limit)

    async def _search_options(self, principal, *, query="", offset=0, limit=None):
        await self._allow(principal)
        query = _text(query, 128).strip()
        limit = self.maximum if limit is None else limit
        if (type(offset) is not int or not 0 <= offset <= 100000
                or type(limit) is not int or not 1 <= limit <= self.maximum):
            raise ValueError("Invalid option pagination")
        values = await _call(self.search, principal, query, offset, limit + 1)
        rows = await _bounded_rows(values, limit + 2)
        if len(rows) > limit + 1:
            raise ValueError("Search exceeded callback limit")
        projected = await self._project(principal, rows)
        has_more = len(rows) > limit
        return {"items": list(projected.values())[:limit],
                "next_offset": offset + limit if has_more and offset + limit <= 100000 else None}

    async def selected_options(self, principal, ids):
        async with _budget(self.timeout):
            return await self._selected_options(principal, ids)

    async def _selected_options(self, principal, ids):
        await self._allow(principal)
        if not isinstance(ids, (list, tuple)) or len(ids) > self.max_selected:
            raise ValueError("Invalid selected options")
        ids = tuple(_id(value) for value in ids)
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate selected ID")
        if not ids:
            return {"items": []}
        values = await _call(self.hydrate, principal, ids)
        rows = await _bounded_rows(values, len(ids) + 1)
        if len(rows) > len(ids):
            raise ValueError("Hydration exceeded callback limit")
        projected = await self._project(principal, rows)
        if not projected.keys() <= set(ids):
            raise ValueError("Unexpected hydrated option")
        return {"items": [projected[key] for key in ids if key in projected]}

    def _response(self, value):
        return Response(document_bytes(value, maximum=self.maximum_bytes),
                        media_type="application/json", headers=_PRIVATE)

    def install(self, app, path, current_user):
        if (not isinstance(path, str) or not re.fullmatch(r"/[A-Za-z0-9_/-]+", path)
                or path.endswith("/") or "//" in path or not callable(current_user)):
            raise ValueError("Invalid option route")

        async def search_endpoint(request: Request, user=Depends(current_user)):
            if user is None:
                raise HTTPException(401, "Authentication required", headers=_PRIVATE)
            params = request.query_params
            try:
                if set(params) - {"q", "offset", "limit"} or any(len(params.getlist(k)) > 1 for k in params):
                    raise ValueError("Unknown or duplicate parameter")
                query = _text(params.get("q", ""), 128)
                raw_offset, raw_limit = params.get("offset", "0"), params.get("limit", str(self.maximum))
                if not all(re.fullmatch(r"[0-9]{1,6}", raw) for raw in (raw_offset, raw_limit)):
                    raise ValueError("Invalid option pagination")
                offset, limit = int(raw_offset), int(raw_limit)
                if not 0 <= offset <= 100000 or not 1 <= limit <= self.maximum:
                    raise ValueError("Invalid option pagination")
            except ValueError:
                raise HTTPException(400, "Invalid option query", headers=_PRIVATE) from None
            try:
                return self._response(await self.search_options(user, query=query, offset=offset, limit=limit))
            except PermissionError:
                raise HTTPException(403, "Option access denied", headers=_PRIVATE) from None
            except TimeoutError:
                raise HTTPException(503, "Options unavailable", headers=_PRIVATE) from None
            except (ValueError, TypeError):
                raise HTTPException(500, "Options unavailable", headers=_PRIVATE) from None

        async def selected_endpoint(request: Request, user=Depends(current_user)):
            if user is None:
                raise HTTPException(401, "Authentication required", headers=_PRIVATE)
            params = request.query_params
            try:
                ids = params.getlist("id")
                if set(params) - {"id"} or len(ids) > self.max_selected:
                    raise ValueError("Invalid selected options")
                ids = tuple(_id(value) for value in ids)
                if len(set(ids)) != len(ids):
                    raise ValueError("Duplicate selected ID")
            except ValueError:
                raise HTTPException(400, "Invalid selected options", headers=_PRIVATE) from None
            try:
                return self._response(await self.selected_options(user, ids))
            except PermissionError:
                raise HTTPException(403, "Option access denied", headers=_PRIVATE) from None
            except TimeoutError:
                raise HTTPException(503, "Options unavailable", headers=_PRIVATE) from None
            except (ValueError, TypeError):
                raise HTTPException(500, "Options unavailable", headers=_PRIVATE) from None

        app.add_api_route(path, search_endpoint, methods=["GET"])
        app.add_api_route(path + "/selected", selected_endpoint, methods=["GET"])
        return search_endpoint, selected_endpoint

    async def validate_selection(self, principal, ids, *, minimum=0, maximum=None,
                                 allow_disabled=False):
        """Revalidate IDs at submission time; never trust the browser inventory."""
        maximum = self.max_selected if maximum is None else maximum
        if (type(minimum) is not int or type(maximum) is not int
                or not 0 <= minimum <= maximum <= self.max_selected
                or type(allow_disabled) is not bool):
            raise ValueError("Invalid selection policy")
        if not isinstance(ids, (list, tuple)) or not minimum <= len(ids) <= maximum:
            raise ValueError("Invalid selection cardinality")
        selected = tuple(_id(value) for value in ids)
        result = await self.selected_options(principal, selected)
        options = result["items"]
        if len(options) != len(selected) or any(
                row["disabled"] and not allow_disabled for row in options):
            raise ValueError("Invalid or unavailable selection")
        return selected

    async def selection_changes(self, principal, previous, current, **policy):
        """Return an ordered change set. Previous IDs need not remain available."""
        if not isinstance(previous, (list, tuple)) or len(previous) > self.max_selected:
            raise ValueError("Invalid previous selection")
        before = tuple(_id(value) for value in previous)
        if len(set(before)) != len(before):
            raise ValueError("Duplicate previous ID")
        after = await self.validate_selection(principal, current, **policy)
        a, b = set(before), set(after)
        return {"added": tuple(value for value in after if value not in a),
                "removed": tuple(value for value in before if value not in b),
                "retained": tuple(value for value in after if value in a),
                "selected": after}

    async def validate_selection_field(self, principal, payload, field, **policy):
        """Return a copy with the field validated and normalized to a list."""
        if not isinstance(payload, dict) or not isinstance(field, str) or field not in payload:
            raise ValueError("Missing selection field")
        selected = await self.validate_selection(principal, payload[field], **policy)
        return {**payload, field: list(selected)}

    def selection_dependency(self, current_user, *, field="ids", minimum=0, maximum=None,
                             allow_disabled=False, max_bytes=16384):
        """Authenticated strict JSON input for selection-dependent endpoints."""
        from .http_json_body_strict import strict_json_fields, validate_json_limit
        if not callable(current_user) or not isinstance(field, str) or not re.fullmatch(
                r"[A-Za-z_][A-Za-z0-9_]{0,63}", field):
            raise ValueError("Invalid selection dependency")
        validate_json_limit(max_bytes)
        maximum = self.max_selected if maximum is None else maximum
        if (type(minimum) is not int or type(maximum) is not int
                or not 0 <= minimum <= maximum <= self.max_selected
                or type(allow_disabled) is not bool):
            raise ValueError("Invalid selection policy")
        async def resolve(request: Request, user=Depends(current_user)):
            if user is None:
                raise HTTPException(401, "Authentication required", headers=_PRIVATE)
            try:
                async with _budget(self.timeout):
                    await self._allow(user)
                    payload = await strict_json_fields(request, required=(field,), allowed=(field,),
                                                       max_bytes=max_bytes)
                    _check_deadline()
                    return await self.validate_selection(user, payload[field], minimum=minimum,
                                                         maximum=maximum, allow_disabled=allow_disabled)
            except PermissionError:
                raise HTTPException(403, "Option access denied", headers=_PRIVATE) from None
            except TimeoutError:
                raise HTTPException(503, "Options unavailable", headers=_PRIVATE) from None
            except (ValueError, TypeError):
                raise HTTPException(422, "Invalid or unavailable selection", headers=_PRIVATE) from None
        return resolve
