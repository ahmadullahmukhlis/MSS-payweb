"""Bounded gzip request decoding with explicit admission failures."""
import asyncio
from gzip import BadGzipFile, GzipFile
from io import BytesIO
import zlib
from starlette.responses import JSONResponse
from .http_request_size_limit import (
    read_checked_body, replay_body, validate_intake_timeout, validate_message_budget,
)
from .security_request_content_encoding_policy import unique_encoding


class GzipBudgetExceeded(ValueError, OverflowError):
    """Decoded or encoded body exceeds the configured byte budget."""


def decode_limits(encoded, decoded):
    if any(type(v) is not int or not 1 <= v <= 16777216 for v in (encoded, decoded)):
        raise ValueError("Invalid decoding limits")
    return encoded, decoded


def normalize_methods(methods):
    from itertools import islice
    if isinstance(methods, (str, bytes)):
        raise ValueError("Invalid methods")
    rows = tuple(islice(methods, 5))
    if not rows or len(rows) > 4 or any(v not in ("POST", "PUT", "PATCH", "DELETE") for v in rows):
        raise ValueError("Invalid methods")
    return frozenset(rows)


def encoding_for(scope):
    return unique_encoding(scope.get("headers", []))


def eligible(scope, methods):
    return scope.get("type") == "http" and scope.get("method") in methods


def rewrite_scope(scope, length):
    if type(length) is not int or length < 0:
        raise ValueError("Invalid length")
    removed = (b"content-encoding", b"content-length", b"transfer-encoding")
    headers = [(k, v) for k, v in scope.get("headers", []) if k.lower() not in removed]
    return {**scope, "headers": [*headers, (b"content-length", str(length).encode())]}


def decode_gzip_body(raw, encoded, decoded):
    decode_limits(encoded, decoded)
    if not isinstance(raw, bytes) or not raw.startswith(b"\x1f\x8b"):
        raise ValueError("Invalid gzip body")
    if len(raw) > encoded:
        raise GzipBudgetExceeded("Encoded body exceeds budget")
    try:
        with GzipFile(fileobj=BytesIO(raw)) as stream:
            result = stream.read(decoded + 1)
    except (BadGzipFile, EOFError, zlib.error) as exc:
        raise ValueError("Invalid gzip body") from exc
    if len(result) > decoded:
        raise GzipBudgetExceeded("Decoded body exceeds budget")
    return result


async def read_gzip(scope, receive, encoded, decoded, *, max_messages=10000):
    raw = await read_checked_body(scope, receive, max_bytes=encoded, max_messages=max_messages)
    return None if raw is None else decode_gzip_body(raw, encoded, decoded)


def rejection(status):
    if status not in (400, 408, 413, 415):
        raise ValueError("Invalid status")
    return JSONResponse({"detail": "Invalid or unsupported encoded body"}, status_code=status,
                        headers={"Cache-Control": "no-store", "Accept-Encoding": "gzip, identity"})


class GzipRequestMiddleware:
    def __init__(self, app, *, max_encoded=1048576, max_decoded=4194304,
                 methods=("POST", "PUT", "PATCH"), max_messages=10000, timeout=30):
        self.app = app
        self.encoded, self.decoded = decode_limits(max_encoded, max_decoded)
        self.methods = normalize_methods(methods)
        self.max_messages = validate_message_budget(max_messages)
        self.timeout = validate_intake_timeout(timeout)

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            return await self.app(scope, receive, send)
        try:
            encoding = encoding_for(scope)
        except ValueError:
            return await rejection(400)(scope, receive, send)
        if encoding in (None, "identity"):
            return await self.app(scope, receive, send)
        if encoding != "gzip" or not eligible(scope, self.methods):
            return await rejection(415)(scope, receive, send)
        timer = asyncio.timeout(self.timeout)
        try:
            async with timer:
                raw = await read_gzip(scope, receive, self.encoded, self.decoded,
                                      max_messages=self.max_messages)
            if timer.expired():
                raise TimeoutError("Request body intake timed out")
        except TimeoutError:
            if not timer.expired():
                raise
            return await rejection(408)(scope, receive, send)
        except OverflowError:
            return await rejection(413)(scope, receive, send)
        except ValueError:
            return await rejection(400)(scope, receive, send)
        if raw is not None:
            return await self.app(rewrite_scope(scope, len(raw)), replay_body(raw, receive), send)


def install_gzip_requests(app, **options):
    app.add_middleware(GzipRequestMiddleware, **options)
    return app
