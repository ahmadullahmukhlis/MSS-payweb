"""Replay-safe adapter between AsyncServiceHttp and RetryPolicy."""
import re
import httpx
from .http_retry_policy import RetryPolicy
from .storage_atomic_json_document import document_bytes
from .http_client import _path

_SAFE = {"GET", "HEAD", "OPTIONS"}
_METHODS = _SAFE | {"POST", "PUT", "PATCH", "DELETE"}


async def retry_request(service, method, path, *, policy=None, params=None,
                        json=None, content=None, idempotency_key=None,
                        max_body=1048576, max_wait=30, deadline_seconds=60,
                        transport_errors=False, jitter=None):
    """Return the final response, retrying only an explicitly replayable request.

    For mutations, callers must configure the retry method and supply an
    idempotency key supported by the upstream service. The key alone does
    not guarantee that an upstream implements idempotency.
    """
    if not isinstance(method, str) or method.upper() not in _METHODS:
        raise ValueError("Invalid retry method")
    method = method.upper()
    _path(path)
    policy = RetryPolicy() if policy is None else policy
    if not isinstance(policy, RetryPolicy):
        raise TypeError("Expected RetryPolicy")
    if type(max_body) is not int or not 1 <= max_body <= 16777216:
        raise ValueError("Invalid replay body budget")
    if json is not None and content is not None:
        raise ValueError("Select one body")
    if method in _SAFE and (json is not None or content is not None):
        raise ValueError("Safe replay methods must not have a body")
    if content is not None and not isinstance(content, bytes):
        raise TypeError("Expected immutable bytes for replay")
    if content is not None and len(content) > max_body:
        raise ValueError("Replay body exceeds budget")
    if params is not None:
        if not isinstance(params, (dict, list, tuple, httpx.QueryParams)) or len(params) > 100:
            raise ValueError("Invalid replay query parameters")
        params = httpx.QueryParams(params)
        if len(params.multi_items()) > 100 or len(str(params)) > 8192:
            raise ValueError("Replay query exceeds budget")
    headers = httpx.Headers(service.headers)
    if method not in _SAFE and method in policy.methods and idempotency_key is None:
        raise ValueError("Mutation retry requires an explicit idempotency key")
    if idempotency_key is not None:
        if not isinstance(idempotency_key, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", idempotency_key):
            raise ValueError("Invalid idempotency key")
        if "Idempotency-Key" in headers and headers.get_list("Idempotency-Key") != [idempotency_key]:
            raise ValueError("Conflicting idempotency key")
        headers["Idempotency-Key"] = idempotency_key
    if json is not None:
        content = document_bytes(json, maximum=max_body)
        if "Content-Type" in headers and headers.get_list("Content-Type") != ["application/json"]:
            raise ValueError("Conflicting replay content type")
        headers["Content-Type"] = "application/json"
    # Reuse the underlying transport but never acquire or close its ownership.
    from .http_client_async import AsyncServiceHttp
    scoped = AsyncServiceHttp(service.base, client=service.client, headers=headers,
                              timeout=service.timeout_seconds)
    async def send():
        return await scoped.request(method, path, params=params, content=content)
    return await policy.execute_async(method, send, max_wait=max_wait,
                                      deadline_seconds=deadline_seconds, transport_errors=transport_errors,
                                      jitter=jitter)
