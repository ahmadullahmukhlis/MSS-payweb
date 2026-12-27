"""Follow opaque API cursor tokens without following server-provided URLs."""
from dataclasses import dataclass
import re

from .http_json_body_strict import decode_strict_json


@dataclass(frozen=True)
class CursorPolicy:
    parameter: str = "cursor"
    items_field: str = "data"
    next_field: str = "next_cursor"
    max_pages: int = 100
    max_items: int = 10000
    max_page_bytes: int = 1048576
    max_total_bytes: int = 16777216
    max_cursor_bytes: int = 2048

    def __post_init__(self):
        for name in (self.parameter, self.items_field, self.next_field):
            if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]{0,63}", name):
                raise ValueError("Invalid cursor field")
        if self.items_field == self.next_field:
            raise ValueError("Response fields must differ")
        for value, maximum in ((self.max_pages, 1000), (self.max_items, 100000),
                               (self.max_page_bytes, 16777216),
                               (self.max_total_bytes, 67108864),
                               (self.max_cursor_bytes, 8192)):
            if type(value) is not int or not 1 <= value <= maximum:
                raise ValueError("Invalid pagination budget")


@dataclass(frozen=True)
class CursorPage:
    items: tuple
    number: int
    next_cursor: str | None = None
    wire_bytes: int = 0


def _cursor(value, policy):
    if value is None:
        return None
    if (not isinstance(value, str) or not value or len(value) > policy.max_cursor_bytes
            or any(ord(c) < 32 or ord(c) == 127 for c in value)):
        raise ValueError("Invalid cursor")
    if len(value.encode("utf-8")) > policy.max_cursor_bytes:
        raise ValueError("Cursor exceeds budget")
    return value


def _query(params, policy):
    if not isinstance(params, (tuple, list)) or len(params) > 100:
        raise ValueError("Expected bounded query pairs")
    from urllib.parse import urlencode
    result = []
    for pair in params:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError("Invalid query pair")
        key, value = pair
        if (not isinstance(key, str) or not key or len(key) > 128
                or key == policy.parameter or not isinstance(value, str)
                or len(value) > 2048):
            raise ValueError("Invalid query parameter")
        if any(ord(c)<32 or ord(c)==127 for c in key+value):raise ValueError('Invalid query controls')
        result.append((key, value))
    if len(urlencode(result))>8192:raise ValueError('Query budget exceeded')
    return tuple(result)


def cursor_pages(service, path, *, params=(), initial_cursor=None, policy=CursorPolicy()):
    from .http_client import _path
    _path(path)
    if not isinstance(policy,CursorPolicy):raise TypeError('Expected CursorPolicy')
    query = _query(params, policy)
    cursor = _cursor(initial_cursor, policy)
    seen = {cursor} if cursor is not None else set()
    count = total = 0
    for number in range(1, policy.max_pages + 1):
        remaining = policy.max_total_bytes - total
        if remaining <= 0:
            raise ValueError("Pagination wire budget exceeded")
        pairs = list(query)
        if cursor is not None:
            pairs.append((policy.parameter, cursor))
        with service.accept_json().stream(
                path, params=pairs, max_bytes=min(remaining, policy.max_page_bytes)
        ) as (response, chunks):
            if response.status_code != 200:
                response.raise_for_status()
                raise ValueError("Expected complete page")
            types = response.headers.get_list("content-type")
            if len(types) != 1 or types[0].split(";", 1)[0].strip().lower() != "application/json":
                raise ValueError("Expected JSON page")
            from .http_response_stream_budget import collect_chunks
            raw = collect_chunks(chunks,max_bytes=min(remaining,policy.max_page_bytes))
            lengths=response.headers.get_list("content-length")
            if len(lengths)>1 or lengths and (not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0])>20 or int(lengths[0])!=len(raw)):
                raise ValueError("Page length mismatch")
        total += len(raw)
        value = decode_strict_json(raw, max_bytes=policy.max_page_bytes)
        if not isinstance(value, dict) or policy.items_field not in value or policy.next_field not in value:
            raise ValueError("Invalid page document")
        items = value[policy.items_field]
        if not isinstance(items, list):
            raise ValueError("Expected item array")
        count += len(items)
        if count > policy.max_items:
            raise ValueError("Pagination item budget exceeded")
        cursor = _cursor(value[policy.next_field], policy)
        if cursor is not None:
            if cursor in seen:
                raise ValueError("Pagination cursor cycle")
            seen.add(cursor)
        yield CursorPage(tuple(items), number,cursor,len(raw))
        if cursor is None:
            return
    raise ValueError("Pagination page budget exceeded")


def cursor_items(service, path, **options):
    for page in cursor_pages(service, path, **options):
        yield from page.items


def cursor_collect(service,path,**options):
    return tuple(cursor_items(service,path,**options))

def cursor_checkpoint(page):
    if not isinstance(page,CursorPage):raise TypeError("Expected CursorPage")
    return {"next_cursor":page.next_cursor,"page":page.number,"wire_bytes":page.wire_bytes}

def cursor_resume(service,path,page,**options):
    if not isinstance(page,CursorPage):raise TypeError("Expected CursorPage")
    if "initial_cursor" in options:raise ValueError("Conflicting cursor")
    if page.next_cursor is not None:
        yield from cursor_pages(service,path,initial_cursor=page.next_cursor,**options)
