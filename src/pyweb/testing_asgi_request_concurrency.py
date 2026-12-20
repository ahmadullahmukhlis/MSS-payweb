import asyncio
import httpx
from itertools import islice
from math import isfinite

async def concurrent_requests(app,paths,*,limit=8,timeout=None,raise_app_exceptions=True):
    if type(limit) is not int or not 1<=limit<=32 or type(raise_app_exceptions) is not bool or (timeout is not None and (type(timeout) not in (int,float) or not 0<timeout<=300 or not isfinite(timeout))):raise ValueError("Invalid concurrency")
    if isinstance(paths,(str,bytes)):raise ValueError("Expected path collection")
    paths=tuple(islice(paths,129))
    if not paths or len(paths)>128 or any(not isinstance(p,str) or not 1<=len(p)<=8192 or not p.startswith("/") or p.startswith("//") or "\\" in p or any(ord(c)<32 or ord(c)==127 for c in p) for p in paths):raise ValueError("Invalid paths")
    semaphore=asyncio.Semaphore(limit)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app,raise_app_exceptions=raise_app_exceptions),base_url="http://test") as client:
        async def run(path):
            async with semaphore:return await client.get(path)
        async with asyncio.timeout(timeout):
            tasks=[asyncio.create_task(run(path)) for path in paths]
            try:return await asyncio.gather(*tasks)
            finally:
                for task in tasks:
                    if not task.done():task.cancel()
                await asyncio.gather(*tasks,return_exceptions=True)
