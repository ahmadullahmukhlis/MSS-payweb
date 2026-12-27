"""Explicit conditional polling for one trusted ServiceHttp instance."""
from dataclasses import dataclass, field
import math
import re
import time

from .http_client import _path
from .http_conditional import weak_match
from .http_response_stream_budget import collect_chunks

_TAG = re.compile(r'(?:W/)?"[!#-~]*"')


def _tag(value):
    if not isinstance(value, str) or len(value) > 512 or not _TAG.fullmatch(value):
        raise ValueError("Invalid response ETag")
    return value


@dataclass(frozen=True)
class PollSnapshot:
    etag: str
    body: bytes = field(repr=False)


class ConditionalPoller:
    """One instance per resource and authentication context; not thread-safe."""

    def __init__(self, service, path, *, max_bytes=1048576, params=()):
        _path(path)
        if type(max_bytes) is not int or not 1 <= max_bytes <= 16777216:
            raise ValueError("Invalid polling byte budget")
        if not isinstance(params, (tuple, list)) or len(params) > 100:
            raise ValueError("Expected query pairs")
        from urllib.parse import urlencode
        checked = []
        for pair in params:
            if (not isinstance(pair, (tuple, list)) or len(pair) != 2
                    or any(not isinstance(v, str) or len(v) > 2048 for v in pair)):
                raise ValueError("Invalid query pair")
            if not pair[0] or any(ord(c)<32 or ord(c)==127 for v in pair for c in v):raise ValueError('Invalid query pair')
            checked.append(tuple(pair))
        if len(urlencode(checked))>8192:raise ValueError('Query budget exceeded')
        self._service = service
        self._path = path
        self._params = tuple(checked)
        self._max_bytes = max_bytes
        self._snapshot = None

    @property
    def snapshot(self):
        return self._snapshot

    def reset(self):
        self._snapshot = None

    def poll(self):
        prior = self._snapshot
        client = self._service.without_conditionals().without_retry()
        if prior is not None:
            client = client.if_none_match(prior.etag)
        with client.stream(self._path, params=self._params,
                           max_bytes=self._max_bytes) as (response, chunks):
            tags = response.headers.get_list("etag")
            if len(tags) > 1:
                raise ValueError("Ambiguous response ETag")
            if response.status_code == 304:
                if prior is None:
                    raise ValueError("Unexpected not-modified response")
                if tags and not weak_match(_tag(tags[0]), prior.etag):
                    raise ValueError("Not-modified ETag mismatch")
                if collect_chunks(chunks,max_bytes=self._max_bytes):raise ValueError('Not-modified response contains body')
                return False, prior
            if response.status_code != 200:
                response.raise_for_status()
                raise ValueError("Expected complete polling response")
            if len(tags) != 1:
                raise ValueError("Expected response ETag")
            tag = _tag(tags[0])
            body = collect_chunks(chunks, max_bytes=self._max_bytes)
            validate_poll_length(response.headers.get_list("content-length"),len(body))
            if prior is not None and tag==prior.etag and not tag.startswith("W/") and body!=prior.body:
                raise ValueError("Strong ETag reused for different content")
            changed = prior is None or tag != prior.etag or body != prior.body
            current = PollSnapshot(tag, body)
        self._snapshot = current
        return changed, current

    def changes(self, *, attempts=10, interval=1, sleep=time.sleep):
        if (type(attempts) is not int or not 1 <= attempts <= 1000
                or type(interval) not in (int, float) or not math.isfinite(interval)
                or not 0 <= interval <= 3600 or not callable(sleep)):
            raise ValueError("Invalid polling schedule")
        for index in range(attempts):
            if index:
                from .orm_tools import sync_call
                sync_call(sleep,interval)
            changed, current = self.poll()
            if changed:
                yield current

    def restore(self,snapshot):
        if not isinstance(snapshot,PollSnapshot) or not isinstance(snapshot.body,bytes) or len(snapshot.body)>self._max_bytes:raise ValueError("Invalid snapshot")
        self._snapshot=PollSnapshot(_tag(snapshot.etag),snapshot.body)
        return self._snapshot

    def has_snapshot(self):
        return self._snapshot is not None

    def snapshot_digest(self):
        import hashlib
        return None if self._snapshot is None else hashlib.sha256(self._snapshot.body).hexdigest()

    def snapshot_json(self):
        from .http_json_body_strict import decode_strict_json
        if self._snapshot is None:raise LookupError("No snapshot")
        return decode_strict_json(self._snapshot.body,max_bytes=self._max_bytes)

    def poll_until_change(self,**options):
        return next(self.changes(**options),None)


def validate_poll_length(values,actual):
    if type(actual) is not int or actual<0:raise ValueError("Invalid size")
    if len(values)>1:raise ValueError("Ambiguous Content-Length")
    if values:
        value=values[0]
        if not isinstance(value,str) or not 1<=len(value)<=20 or not value.isascii() or not value.isdigit() or int(value)!=actual:
            raise ValueError("Response length mismatch")
    return actual
