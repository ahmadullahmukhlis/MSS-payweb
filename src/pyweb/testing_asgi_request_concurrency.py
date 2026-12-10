import asyncio
import httpx
async def concurrent_requests(app,paths,*,limit=8):
    if type(limit) is not int or not 1<=limit<=32:raise ValueError("Invalid concurrency")
    paths=tuple(paths)
    if not paths or len(paths)>128 or any(not isinstance(p,str) or not p.startswith("/") or p.startswith("//") for p in paths):raise ValueError("Invalid paths")
    semaphore=asyncio.Semaphore(limit)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://test") as client:
        async def run(path):
            async with semaphore:return await client.get(path)
        return await asyncio.gather(*(run(path) for path in paths))
