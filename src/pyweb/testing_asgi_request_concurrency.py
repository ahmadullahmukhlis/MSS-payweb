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

def validate_concurrency(limit):
    if type(limit) is not int or not 1<=limit<=32:raise ValueError("Invalid concurrency")
    return limit

def validate_path(path):
    if not isinstance(path,str) or not 1<=len(path)<=4096 or not path.startswith("/") or path.startswith("//") or "\\" in path or "#" in path or any(ord(c)<32 or ord(c)==127 for c in path):raise ValueError("Invalid local path")
    return path

def prepare_requests(requests):
    from itertools import islice
    rows=tuple(islice(requests,129))
    if not rows or len(rows)>128:raise ValueError("Invalid request batch")
    result=[]
    for method,path in rows:
        if method not in ("GET","HEAD","OPTIONS","POST","PUT","PATCH","DELETE"):raise ValueError("Invalid method")
        result.append((method,validate_path(path)))
    return tuple(result)

async def execute_scenarios(app,requests,*,limit=8):
    limit=validate_concurrency(limit);rows=prepare_requests(requests);semaphore=asyncio.Semaphore(limit)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://test",follow_redirects=False) as client:
        async def run(method,path):
            async with semaphore:return await client.request(method,path)
        async with asyncio.TaskGroup() as group:
            tasks=[group.create_task(run(method,path)) for method,path in rows]
        return tuple(t.result() for t in tasks)

def status_counts(responses):
    from collections import Counter
    return dict(Counter(r.status_code for r in responses))

def require_statuses(responses,expected):
    actual=tuple(r.status_code for r in responses)
    if actual!=tuple(expected):raise AssertionError(f"Expected {tuple(expected)}, received {actual}")
    return actual

def response_jsons(responses):
    return tuple(r.json() for r in responses)

def require_header(responses,name,value):
    if any(r.headers.get(name)!=value for r in responses):raise AssertionError("Response header mismatch")
    return True

async def request_report(app,requests,*,limit=8):
    rows=await execute_scenarios(app,requests,limit=limit)
    return {"count":len(rows),"statuses":status_counts(rows),"errors":sum(r.status_code>=500 for r in rows)}

async def assert_concurrent_success(app,requests,*,limit=8):
    rows=await execute_scenarios(app,requests,limit=limit)
    if any(not r.is_success for r in rows):raise AssertionError("Concurrent request failed")
    return rows

def validate_paths(paths):
    from itertools import islice
    if isinstance(paths,(str,bytes)):raise ValueError("Expected paths")
    paths=tuple(islice(paths,129))
    if not 1<=len(paths)<=128:raise ValueError("Invalid paths")
    for path in paths:validate_path(path)
    return paths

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


def scenario_document(row):
    if not isinstance(row,dict) or not {'method','path'}<=row.keys() or not row.keys()<={'method','path','json','headers','expected'}:raise ValueError('Invalid scenario')
    method,path=prepare_requests([(row['method'],row['path'])])[0];result={'method':method,'path':path}
    if 'json' in row:
        import json
        raw=json.dumps(row['json'],allow_nan=False).encode()
        if len(raw)>1048576:raise ValueError('Payload too large')
        result['json']=json.loads(raw)
    if 'headers' in row:
        headers=row['headers']
        if not isinstance(headers,dict) or len(headers)>32 or any(not isinstance(k,str) or not isinstance(v,str) or len(k)+len(v)>8192 or any(ord(c)<32 or ord(c)>126 for c in k+v) for k,v in headers.items()):raise ValueError('Invalid headers')
        result['headers']=dict(headers)
    if 'expected' in row:
        if type(row['expected']) is not int or not 100<=row['expected']<=599:raise ValueError('Invalid expected status')
        result['expected']=row['expected']
    return result


def scenario_inventory(rows):
    rows=tuple(islice(rows,129))
    if not 1<=len(rows)<=128:raise ValueError('Invalid scenario inventory')
    return tuple(scenario_document(v) for v in rows)


def scenario_expected(rows):
    return tuple(v.get('expected') for v in scenario_inventory(rows))


def scenario_assert(responses,rows):
    expected=scenario_expected(rows);responses=tuple(responses)
    if len(responses)!=len(expected) or any(v is not None and r.status_code!=v for r,v in zip(responses,expected)):raise AssertionError('Scenario status mismatch')
    return responses


async def execute_payload_scenarios(app,rows,*,limit=8,timeout=30):
    rows=scenario_inventory(rows);validate_concurrency(limit)
    if type(timeout) not in (int,float) or not isfinite(timeout) or not 0<timeout<=300:raise ValueError('Invalid timeout')
    semaphore=asyncio.Semaphore(limit)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test',follow_redirects=False) as client:
        async def run(row):
            async with semaphore:return await client.request(row['method'],row['path'],**{k:row[k] for k in ('json','headers') if k in row})
        async with asyncio.timeout(timeout):
            async with asyncio.TaskGroup() as group:tasks=[group.create_task(run(v)) for v in rows]
        return tuple(t.result() for t in tasks)


async def execute_payload_checked(app,rows,**options):
    rows=scenario_inventory(rows)
    return scenario_assert(await execute_payload_scenarios(app,rows,**options),rows)


async def execute_payload_waves(app,waves,**options):
    if not isinstance(waves,(tuple,list)) or not 1<=len(waves)<=16:raise ValueError('Invalid waves')
    rows=tuple(scenario_inventory(v) for v in waves)
    return tuple([await execute_payload_checked(app,v,**options) for v in rows])


def scenario_assert_json(responses,expected):
    rows=tuple(responses)
    if tuple(v.json() for v in rows)!=tuple(expected):raise AssertionError('Scenario JSON mismatch')
    return rows


async def execute_payload_report(app,rows,**options):
    import time
    start=time.monotonic();responses=await execute_payload_checked(app,rows,**options)
    return {**response_report(responses),'seconds':time.monotonic()-start}


def scenario_assert_distinct_header(responses,name):
    values=tuple(r.headers.get(name) for r in responses)
    if None in values or len(set(values))!=len(values):raise AssertionError('Header missing or duplicated')
    return values
