"""Bounded async downloads from application-approved HTTPS origins."""
import hashlib
import hmac
from contextlib import asynccontextmanager
from inspect import isawaitable, iscoroutinefunction

from starlette.concurrency import run_in_threadpool

from .http_download_to_disk import (
    download_expected, download_limits, download_request, download_response_metadata,
)

# In-memory staging makes verification precede any storage side effects.
MAX_STAGING_BYTES = 64 * 1024 * 1024


def staging_limits(maximum, chunk_size=65536):
    maximum, chunk_size = download_limits(maximum, chunk_size)
    if maximum > MAX_STAGING_BYTES:
        raise ValueError("Async staging exceeds memory budget")
    return maximum, chunk_size


@asynccontextmanager
async def open_async_download(client, policy, url, *, maximum=10485760, headers=None):
    staging_limits(maximum)
    url, headers = download_request(policy, url, headers)
    async with client.stream("GET", url, headers=headers, follow_redirects=False) as response:
        download_response_metadata(response, maximum)
        yield response


async def read_verified_download(response, *, expected, maximum=10485760, chunk_size=65536):
    maximum, chunk_size = staging_limits(maximum, chunk_size)
    expected = download_expected(expected)
    metadata = download_response_metadata(response, maximum)
    result = bytearray()
    digest = hashlib.sha256()
    async for chunk in response.aiter_bytes(chunk_size=chunk_size):
        if len(result) + len(chunk) > maximum:
            raise ValueError("Download exceeds budget")
        digest.update(chunk)
        result.extend(chunk)
    if metadata["declared"] is not None and len(result) != metadata["declared"]:
        raise ValueError("Download length mismatch")
    if not hmac.compare_digest(digest.hexdigest(), expected):
        raise ValueError("Download digest mismatch")
    return bytes(result)


async def async_download_verified(client, policy, url, *, expected, maximum=10485760,
                                  chunk_size=65536, headers=None):
    staging_limits(maximum, chunk_size)
    expected = download_expected(expected)
    async with open_async_download(client, policy, url, maximum=maximum, headers=headers) as response:
        return await read_verified_download(response, expected=expected, maximum=maximum,
                                            chunk_size=chunk_size)


async def async_download_report(client, policy, url, **options):
    data = await async_download_verified(client, policy, url, **options)
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


async def async_download_to_disk(client, policy, url, disk, name, *, overwrite=False,
                                 maximum=10485760, **options):
    if type(overwrite) is not bool:
        raise ValueError("Invalid overwrite policy")
    if not callable(getattr(disk, "put_stream", None)):
        raise TypeError("Storage disk required")
    data = await async_download_verified(client, policy, url, maximum=maximum, **options)
    return await run_in_threadpool(disk.put_stream, name, (data,),
                                   max_bytes=maximum, overwrite=overwrite)


async def async_download_authorized(client, policy, url, disk, name, *, actor, authorize, **options):
    if actor is None or not callable(authorize):
        raise PermissionError("Download denied")
    if iscoroutinefunction(authorize):
        decision = await authorize(actor, url, name)
    else:
        decision = await run_in_threadpool(authorize, actor, url, name)
        if isawaitable(decision):
            decision = await decision
    if decision is not True:
        raise PermissionError("Download denied")
    return await async_download_to_disk(client, policy, url, disk, name, **options)
