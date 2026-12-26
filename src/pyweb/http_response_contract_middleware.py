"""Opt-in ASGI response framing enforcement for streaming and buffered responses."""
from itertools import islice
import re

from .http_response_body_policy import allows_response_body

_TOKEN = re.compile(rb"[!#$%&'*+.^_`|~0-9A-Za-z-]+")


class ResponseContractError(RuntimeError):
    """The application emitted an invalid HTTP response."""


class ResponseContractMiddleware:
    """Validate HTTP response messages without buffering or rewriting payloads.

    Install outside response transformations, but inside the ASGI server.
    Once a response has started, a violation aborts the stream rather than
    attempting to send a second response. Non-HTTP scopes pass through.
    """

    def __init__(self, app, *, max_headers=128, max_header_bytes=65536,
                 max_body_bytes=None, max_body_messages=100000):
        if not callable(app):
            raise TypeError("Expected ASGI application")
        for value in (max_headers, max_header_bytes, max_body_messages):
            if type(value) is not int or value < 1:
                raise ValueError("Response limits must be positive integers")
        if max_body_bytes is not None and (
            type(max_body_bytes) is not int or max_body_bytes < 0
        ):
            raise ValueError("Invalid response byte budget")
        self.app = app
        self.max_headers = max_headers
        self.max_header_bytes = max_header_bytes
        self.max_body_bytes = max_body_bytes
        self.max_body_messages = max_body_messages

    def _start(self, message, method):
        status = message.get("status")
        if type(status) is not int or not 200 <= status <= 599:
            raise ResponseContractError("Invalid final response status")
        if message.get("trailers", False):
            raise ResponseContractError("Response trailers are unsupported")
        try:
            allowed = allows_response_body(method, status)
        except ValueError as exc:
            raise ResponseContractError("Invalid HTTP response metadata") from exc
        rows = list(islice(message.get("headers", ()), self.max_headers + 1))
        if len(rows) > self.max_headers:
            raise ResponseContractError("Response header count exceeded")
        total = 0
        lengths = []
        for row in rows:
            if not isinstance(row, (tuple, list)) or len(row) != 2:
                raise ResponseContractError("Invalid response header pair")
            name, value = row
            if (not isinstance(name, bytes) or not isinstance(value, bytes)
                    or not _TOKEN.fullmatch(name)
                    or any(c < 32 and c != 9 or c == 127 for c in value)):
                raise ResponseContractError("Invalid response header")
            total += len(name) + len(value)
            if total > self.max_header_bytes:
                raise ResponseContractError("Response header budget exceeded")
            lower = name.lower()
            if lower == b"transfer-encoding":
                raise ResponseContractError("ASGI server owns transfer encoding")
            if lower == b"content-length":
                lengths.append(value)
        if len(lengths) > 1:
            raise ResponseContractError("Duplicate Content-Length")
        length = None
        if lengths:
            raw = lengths[0]
            if not 1 <= len(raw) <= 20 or not raw.isdigit():
                raise ResponseContractError("Invalid Content-Length")
            length = int(raw)
            if status == 204 or method == "CONNECT" and 200 <= status < 300:
                raise ResponseContractError("Content-Length forbidden")
            if status == 205 and length != 0:
                raise ResponseContractError("Reset response must be empty")
            if allowed and self.max_body_bytes is not None and length > self.max_body_bytes:
                raise ResponseContractError("Declared response byte budget exceeded")
        return allowed, length, rows

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        started = completed = False
        allowed = False
        length = None
        sent = count = 0

        async def checked(message):
            nonlocal started, completed, allowed, length, sent, count
            kind = message.get("type")
            if kind == "http.response.start":
                if started:
                    raise ResponseContractError("Duplicate response start")
                allowed, length, rows = self._start(message, scope["method"])
                started = True
                await send({**message, "headers": rows})
            elif kind == "http.response.body":
                if not started or completed:
                    raise ResponseContractError("Unexpected response body")
                body = message.get("body", b"")
                more = message.get("more_body", False)
                if not isinstance(body, bytes) or type(more) is not bool:
                    raise ResponseContractError("Invalid response body message")
                count += 1
                if count > self.max_body_messages:
                    raise ResponseContractError("Response message budget exceeded")
                if body and not allowed:
                    raise ResponseContractError("Response forbids a body")
                sent += len(body)
                if self.max_body_bytes is not None and sent > self.max_body_bytes:
                    raise ResponseContractError("Response byte budget exceeded")
                if allowed and length is not None:
                    if sent > length or not more and sent != length:
                        raise ResponseContractError("Content-Length mismatch")
                completed = not more
                await send(message)
            else:
                raise ResponseContractError("Unsupported HTTP response message")

        await self.app(scope, receive, checked)
        if not completed:
            raise ResponseContractError("Incomplete HTTP response")


def install_response_contract(app, **limits):
    """Install the strict response contract on a FastAPI/Starlette app."""
    app.add_middleware(ResponseContractMiddleware, **limits)
    return app
