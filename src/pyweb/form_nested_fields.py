"""Explicitly declared nested HTML form fields; no implicit object construction."""
import asyncio
import re
from types import MappingProxyType
from urllib.parse import urlencode

from fastapi import Depends, HTTPException, Request
from starlette.concurrency import run_in_threadpool

from .form_urlencoded import FormData
from .form_typed_fields import form_schema, form_typed_result
from .http_request_content_type_policy import content_type_from_request
from .http_request_size_limit import read_checked_body
from .orm_tools import sync_call

_SEGMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_-]{0,31}")
_RESERVED = {"__proto__", "constructor", "prototype"}
_PRIVATE = {"Cache-Control": "private, no-store"}


class NestedForm:
    """A dotted schema path maps to bracket notation in submitted HTML.

    Repeated leaves require a trailing [] in the browser field name.
    Indexed arrays of objects and undeclared nesting are deliberately unsupported.
    """
    def __init__(self, fields):
        checked = form_schema(fields)
        paths = {}
        wire = {}
        for name, spec in checked.items():
            parts = tuple(name.split("."))
            if len(parts) > 8 or any(not _SEGMENT.fullmatch(p) or p in _RESERVED for p in parts):
                raise ValueError("Invalid nested form path")
            paths[name] = parts
            key = parts[0] + "".join("[" + p + "]" for p in parts[1:])
            if spec.multiple:
                key += "[]"
            if key in wire:
                raise ValueError("Duplicate form wire name")
            wire[key] = name
        ordered = sorted(paths.values())
        if any(len(a) < len(b) and b[:len(a)] == a for a,b in zip(ordered,ordered[1:])):
            raise ValueError("Conflicting nested form paths")
        self.fields = checked
        self.paths = MappingProxyType(paths)
        self.wire_names = MappingProxyType(wire)

    def decode(self, form):
        if not isinstance(form, FormData):
            raise TypeError("Expected FormData")
        pairs = []
        for name, value in form.pairs():
            if name not in self.wire_names:
                raise ValueError("Unexpected nested form field")
            pairs.append((self.wire_names[name], value))
        flat = FormData(urlencode(pairs).encode("ascii"), max_bytes=1048576, max_fields=1000)
        values = form_typed_result(flat, self.fields)
        result = {}
        for name, value in values.items():
            parts = self.paths[name]
            parent = result
            for segment in parts[:-1]:
                parent = parent.setdefault(segment, {})
            parent[parts[-1]] = value
        return result

    def dependency(self, current_user, authorize, *, max_bytes=65536, max_fields=100,
                   max_messages=1000, seconds=10):
        if not callable(current_user) or not callable(authorize):
            raise TypeError("Authentication and authorization required")
        if (type(max_bytes) is not int or not 1 <= max_bytes <= 1048576
                or type(max_fields) is not int or not 1 <= max_fields <= 1000
                or type(max_messages) is not int or not 1 <= max_messages <= 100000
                or type(seconds) not in (int,float) or not 0 < seconds <= 120):
            raise ValueError("Invalid form budget")

        async def resolve(request: Request, user=Depends(current_user)):
            if user is None or await run_in_threadpool(sync_call, authorize, user, request) is not True:
                raise HTTPException(403, "Forbidden", headers=_PRIVATE)
            try:
                media, params = content_type_from_request(request)
            except HTTPException:
                raise HTTPException(415, "Unsupported form media", headers=_PRIVATE) from None
            encodings = request.headers.getlist("content-encoding")
            if (media != "application/x-www-form-urlencoded"
                    or set(params) - {"charset"} or params.get("charset","utf-8").lower() != "utf-8"
                    or encodings not in ([],["identity"])):
                raise HTTPException(415, "Unsupported form media", headers=_PRIVATE)
            try:
                async with asyncio.timeout(seconds):
                    raw = await read_checked_body(request.scope, request.receive,
                                                  max_bytes=max_bytes, max_messages=max_messages)
                if raw is None:
                    raise ValueError("Disconnected")
                form = FormData(raw, max_bytes=max_bytes, max_fields=max_fields)
            except TimeoutError:
                raise HTTPException(408, "Form intake timed out", headers=_PRIVATE) from None
            except OverflowError:
                raise HTTPException(413, "Form too large", headers=_PRIVATE) from None
            except (ValueError, UnicodeError):
                raise HTTPException(400, "Invalid form", headers=_PRIVATE) from None
            try:
                return await run_in_threadpool(self.decode, form)
            except (ValueError, OverflowError):
                raise HTTPException(422, "Form validation failed", headers=_PRIVATE) from None
        return resolve
