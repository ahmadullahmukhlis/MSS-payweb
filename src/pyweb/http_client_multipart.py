"""Bounded multipart/form-data requests for ServiceHttp."""
from dataclasses import dataclass, field
from itertools import islice
import re
import secrets

_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.\[\]-]{0,127}")
_FILE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
_MEDIA = re.compile(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+")


@dataclass(frozen=True)
class FormField:
    name: str
    value: str = field(repr=False)


@dataclass(frozen=True)
class FileField:
    name: str
    filename: str
    content: bytes = field(repr=False)
    media_type: str = "application/octet-stream"


@dataclass(frozen=True)
class MultipartBody:
    content_type: str
    content: bytes = field(repr=False)


def _part(part, max_file_bytes, max_field_bytes):
    if not isinstance(part, (FormField, FileField)):
        raise TypeError("Expected a multipart field")
    if not isinstance(part.name, str) or not _NAME.fullmatch(part.name):
        raise ValueError("Invalid multipart field name")
    disposition = f'Content-Disposition: form-data; name="{part.name}"'
    if isinstance(part, FormField):
        if not isinstance(part.value, str):
            raise TypeError("Expected text field")
        if len(part.value) > max_field_bytes:
            raise ValueError("Field budget exceeded")
        payload = part.value.encode("utf-8")
        if len(payload) > max_field_bytes:
            raise ValueError("Field budget exceeded")
        header = disposition + "\r\nContent-Type: text/plain; charset=utf-8"
    else:
        if (not isinstance(part.filename, str) or not _FILE.fullmatch(part.filename)
                or ".." in part.filename or part.filename.endswith(".")):
            raise ValueError("Invalid attachment filename")
        if (not isinstance(part.media_type, str) or len(part.media_type) > 127
                or not _MEDIA.fullmatch(part.media_type)):
            raise ValueError("Invalid attachment media type")
        if not isinstance(part.content, bytes):
            raise TypeError("Expected attachment bytes")
        payload = part.content
        if len(payload) > max_file_bytes:
            raise ValueError("File budget exceeded")
        header = disposition + f'; filename="{part.filename}"\r\nContent-Type: {part.media_type}'
    return header.encode("ascii") + b"\r\n\r\n", payload


def encode_multipart(parts, *, max_parts=32, max_bytes=8*1024*1024,
                     max_file_bytes=4*1024*1024, max_field_bytes=65536):
    """Encode ordered parts, including repeated names, within the full wire budget."""
    if type(max_parts) is not int or not 1 <= max_parts <= 256:
        raise ValueError("Invalid part budget")
    for limit in (max_bytes, max_file_bytes, max_field_bytes):
        if type(limit) is not int or not 1 <= limit <= 64*1024*1024:
            raise ValueError("Invalid byte budget")
    rows = []
    size = 0
    # Boundary length is fixed; count the exact delimiters before allocation.
    boundary_length = 48
    for part in islice(parts, max_parts + 1):
        if len(rows) == max_parts:
            raise ValueError("Part budget exceeded")
        header, payload = _part(part, max_file_bytes, max_field_bytes)
        size += boundary_length + 6 + len(header) + len(payload)
        if size + boundary_length + 6 > max_bytes:
            raise ValueError("Multipart wire budget exceeded")
        rows.append((header, payload))
    if not rows:
        raise ValueError("Expected at least one multipart part")
    for _ in range(8):
        boundary = secrets.token_hex(24).encode("ascii")
        if all(boundary not in payload and boundary not in header for header, payload in rows):
            break
    else:
        raise RuntimeError("Could not generate multipart boundary")
    chunks = []
    for header, payload in rows:
        chunks.extend((b"--" + boundary + b"\r\n", header, payload, b"\r\n"))
    chunks.append(b"--" + boundary + b"--\r\n")
    return MultipartBody("multipart/form-data; boundary=" + boundary.decode("ascii"),
                         b"".join(chunks))


def send_multipart(service, method, path, parts, *, params=None, **limits):
    """Send a bounded, non-retried upload through the trusted service client."""
    if method not in ("POST", "PUT", "PATCH"):
        raise ValueError("Unsupported multipart method")
    body = encode_multipart(parts, **limits)
    # Reject ambiguous framing, including defaults on the injected HTTPX client.
    if any(name in service.client.headers for name in ("transfer-encoding", "content-encoding")):
        raise ValueError("Incompatible client framing header")
    variant = service.without_headers("Content-Type", "Content-Length", "Transfer-Encoding",
                                      "Content-Encoding", "Content-Digest")
    variant = variant.with_headers({"Content-Type": body.content_type,
                                    "Content-Length": str(len(body.content))})
    return variant.request(method, path, params=params, content=body.content)
