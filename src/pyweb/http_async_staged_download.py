"""Disk-staged verified asynchronous downloads with bounded memory."""
import asyncio
import hashlib
import hmac
from contextlib import asynccontextmanager
from inspect import isawaitable,iscoroutinefunction
from tempfile import TemporaryFile
from starlette.concurrency import run_in_threadpool
from .http_download_to_disk import download_limits,download_expected,download_request,download_response_metadata
from .http_request_size_limit import validate_intake_timeout

@asynccontextmanager
async def staged_download(client,policy,url,*,expected,maximum=10485760,chunk_size=65536,headers=None,timeout=60,directory=None):
    """Yield a private verified file only after a complete successful transfer.

    The application owns the staging directory and must budget concurrent
    downloads separately. The file is valid only inside this context.
    """
    maximum,chunk_size=download_limits(maximum,chunk_size)
    expected=download_expected(expected)
    url,headers=download_request(policy,url,headers)
    timeout=validate_intake_timeout(timeout)
    count=0;digest=hashlib.sha256()
    with TemporaryFile(mode="w+b",dir=directory) as stage:
        async with asyncio.timeout(timeout):
            async with client.stream("GET",url,headers=headers,follow_redirects=False) as response:
                metadata=download_response_metadata(response,maximum)
                async for chunk in response.aiter_bytes(chunk_size=chunk_size):
                    count+=len(chunk)
                    if count>maximum:raise ValueError("Download exceeds budget")
                    digest.update(chunk)
                    written=await run_in_threadpool(stage.write,chunk)
                    if written!=len(chunk):raise IOError("Incomplete staging write")
                if metadata["declared"] is not None and count!=metadata["declared"]:
                    raise ValueError("Download length mismatch")
                if not hmac.compare_digest(digest.hexdigest(),expected):
                    raise ValueError("Download digest mismatch")
            await run_in_threadpool(stage.seek,0)
        yield stage,{"bytes":count,"sha256":expected}

async def staged_download_report(client,policy,url,**options):
    async with staged_download(client,policy,url,**options) as (_,report):
        return report

async def publish_staged_download(client,policy,url,disk,name,*,overwrite=False,maximum=10485760,chunk_size=65536,**options):
    if type(overwrite) is not bool or not callable(getattr(disk,"put_stream",None)):
        raise ValueError("Expected streaming disk and explicit overwrite policy")
    async with staged_download(client,policy,url,maximum=maximum,chunk_size=chunk_size,**options) as (stage,report):
        def chunks():
            yield from iter(lambda:stage.read(chunk_size),b"")
        # The synchronous storage adapter must consume the iterator before return.
        await run_in_threadpool(disk.put_stream,name,chunks(),max_bytes=report["bytes"],overwrite=overwrite)
        return report

async def publish_authorized_staged_download(client,policy,url,disk,name,*,actor,authorize,**options):
    if actor is None or not callable(authorize):raise PermissionError("Download denied")
    result=await authorize(actor,url,name) if iscoroutinefunction(authorize) else await run_in_threadpool(authorize,actor,url,name)
    if isawaitable(result):result=await result
    if result is not True:raise PermissionError("Download denied")
    return await publish_staged_download(client,policy,url,disk,name,**options)
