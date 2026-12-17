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

def validate_paths(paths):
    from itertools import islice
    if isinstance(paths,str):raise ValueError("Expected paths")
    paths=tuple(islice(paths,129))
    if not 1<=len(paths)<=128 or any(not isinstance(p,str) or not p.startswith("/") or p.startswith("//") or "\\" in p for p in paths):raise ValueError("Invalid paths")
    return paths

def validate_concurrency(limit):
    if type(limit) is not int or not 1<=limit<=32:raise ValueError("Invalid concurrency")
    return limit

def status_counts(responses):
    from collections import Counter
    return dict(Counter(r.status_code for r in responses))

def assert_statuses(responses,expected):
    actual=tuple(r.status_code for r in responses)
    if actual!=tuple(expected):raise AssertionError("Response status sequence differs")
    return actual

def assert_success(responses):
    responses=tuple(responses)
    if any(not r.is_success for r in responses):raise AssertionError("Unsuccessful response")
    return responses

def response_report(responses):
    responses=tuple(responses)
    return {"count":len(responses),"statuses":status_counts(responses),"body_bytes":sum(len(r.content) for r in responses)}

async def run_checked(app,paths,*,limit=8):
    return await concurrent_requests(app,validate_paths(paths),limit=validate_concurrency(limit))

async def run_repeated(app,path,*,count=8,limit=8):
    if type(count) is not int or not 1<=count<=128:raise ValueError("Invalid count")
    return await run_checked(app,[path]*count,limit=limit)

async def run_waves(app,waves,*,limit=8):
    if not isinstance(waves,(list,tuple)) or not 1<=len(waves)<=16:raise ValueError("Invalid waves")
    waves=tuple(validate_paths(w) for w in waves)
    return tuple([await run_checked(app,w,limit=limit) for w in waves])

async def run_report(app,paths,*,limit=8):
    import time
    start=time.monotonic();rows=await run_checked(app,paths,limit=limit)
    return {**response_report(rows),"seconds":time.monotonic()-start}
