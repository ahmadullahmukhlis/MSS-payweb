from contextlib import asynccontextmanager
from collections.abc import Mapping
from fastapi import FastAPI

@asynccontextmanager
async def test_lifespan(app,*,expected_state=None):
    if not isinstance(app,FastAPI):raise TypeError("FastAPI application required")
    if expected_state is not None and (not isinstance(expected_state,Mapping) or len(expected_state)>100 or any(not isinstance(k,str) for k in expected_state)):raise ValueError("Invalid expected state")
    expected=None if expected_state is None else dict(expected_state)
    async with app.router.lifespan_context(app) as state:
        if expected is not None:
            if not isinstance(state,Mapping) or any(k not in state or state[k]!=v for k,v in expected.items()):raise AssertionError("Unexpected lifespan state")
        yield state
test_lifespan.__test__=False

def state_mapping(state):
    if state is None:return {}
    if not isinstance(state,dict):raise TypeError("Expected lifespan state mapping")
    return dict(state)

def require_state_keys(state,keys):
    state=state_mapping(state)
    if not set(keys)<=state.keys():raise AssertionError("Missing lifespan state")
    return state

def assert_state_values(state,expected):
    state=require_state_keys(state,expected)
    if any(state[k]!=v for k,v in expected.items()):raise AssertionError("Lifespan state mismatch")
    return state

async def capture_state(app):
    async with test_lifespan(app) as state:return state_mapping(state)

async def run_in_lifespan(app,callback,*,keys=()):
    import inspect
    if not callable(callback):raise TypeError("Callback required")
    async with test_lifespan(app) as state:
        result=callback(require_state_keys(state,keys))
        return await result if inspect.isawaitable(result) else result

async def lifespan_scenarios(app_factory,callbacks):
    if not callable(app_factory) or not isinstance(callbacks,(list,tuple)) or not 1<=len(callbacks)<=32 or any(not callable(c) for c in callbacks):raise ValueError("Invalid scenarios")
    return tuple([await run_in_lifespan(app_factory(),c) for c in callbacks])

async def assert_startup_state(app,expected):
    return assert_state_values(await capture_state(app),expected)

@asynccontextmanager
async def lifespan_client(app):
    import httpx
    async with test_lifespan(app) as state:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://test") as client:
            yield client,state_mapping(state)

async def request_in_lifespan(app,path):
    if not isinstance(path,str) or not path.startswith("/") or path.startswith("//") or "\\" in path:raise ValueError("Invalid local path")
    async with lifespan_client(app) as (client,state):return await client.get(path)

async def lifespan_report(app):
    import time
    start=time.monotonic()
    async with test_lifespan(app) as state:
        keys=tuple(sorted(state_mapping(state)));entered=time.monotonic()
    return {"keys":keys,"startup_seconds":entered-start,"total_seconds":time.monotonic()-start}

def validate_application(app):
    if not isinstance(app,FastAPI):raise TypeError("FastAPI application required")
    return app

def validate_cycles(cycles):
    if type(cycles) is not int or not 1<=cycles<=100:raise ValueError("Invalid cycle count")
    return cycles

def lifespan_state(state):
    from collections.abc import Mapping
    if state is None:return {}
    if not isinstance(state,Mapping):raise TypeError("Expected lifespan mapping")
    return dict(state)


async def capture_lifespan(app,*,keys=()):
    async with test_lifespan(validate_application(app)) as state:
        return require_state_keys(state,keys)


async def repeat_lifespan(app,*,cycles=2,keys=()):
    validate_cycles(cycles)
    return tuple([await capture_lifespan(app,keys=keys) for _ in range(cycles)])

async def lifespan_http(app,callback):
    import httpx
    if not callable(callback):raise TypeError("Callback required")
    async with test_lifespan(validate_application(app)):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://test") as client:
            return await callback(client)

async def assert_cleanup_on_error(app,callback,cleanup,*,error_type=RuntimeError):
    if not callable(callback) or not callable(cleanup) or not isinstance(error_type,type) or not issubclass(error_type,Exception):raise ValueError("Invalid checks")
    try:await run_in_lifespan(app,callback)
    except error_type:pass
    else:raise AssertionError("Expected failure")
    if cleanup() is not True:raise AssertionError("Cleanup check failed")
    return True

async def lifespan_cycle_report(app,*,cycles=2,keys=()):
    rows=await repeat_lifespan(app,cycles=cycles,keys=keys)
    return {"cycles":len(rows),"state_keys":tuple(tuple(sorted(r)) for r in rows)}


def lifespan_state_app(app,state):
    validate_application(app);values=lifespan_state(state)
    async def wrapped(scope,receive,send):
        if scope['type'] in ('http','websocket'):scope={**scope,'state':{**values,**scope.get('state',{})}}
        await app(scope,receive,send)
    return wrapped


def lifespan_state_subset(state,keys):
    rows=lifespan_state(state)
    if not isinstance(keys,(list,tuple)) or len(keys)>100 or not set(keys)<=rows.keys():raise ValueError('Invalid state selection')
    return {k:rows[k] for k in keys}


def lifespan_state_changes(before,after):
    a,b=map(lifespan_state,(before,after))
    return {'added':tuple(k for k in b if k not in a),'removed':tuple(k for k in a if k not in b),'changed':tuple(k for k in a if k in b and a[k]!=b[k])}


def lifespan_state_require_absent(state,keys):
    rows=lifespan_state(state)
    if not isinstance(keys,(list,tuple)) or set(keys)&rows.keys():raise AssertionError('Unexpected state key')
    return rows


def lifespan_state_client(app,*,expected_state=None):
    import httpx
    @asynccontextmanager
    async def scope():
        async with test_lifespan(app,expected_state=expected_state) as state:
            values=lifespan_state(state)
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=lifespan_state_app(app,values)),base_url='http://test') as client:yield client,values
    return scope()


async def lifespan_state_request(app,path,*,expected_state=None):
    if not isinstance(path,str) or not path.startswith('/') or path.startswith('//') or '\\' in path or '#' in path:raise ValueError('Invalid path')
    async with lifespan_state_client(app,expected_state=expected_state) as (client,state):return await client.get(path)


async def lifespan_state_callback(app,callback,*,expected_state=None):
    import inspect
    if not callable(callback):raise TypeError('Expected callback')
    async with lifespan_state_client(app,expected_state=expected_state) as (client,state):
        result=callback(client,state)
        return await result if inspect.isawaitable(result) else result


async def lifespan_state_assert_response(app,path,expected,*,expected_state=None):
    response=await lifespan_state_request(app,path,expected_state=expected_state)
    if response.status_code!=200 or response.json()!=expected:raise AssertionError('Unexpected lifespan response')
    return response


async def lifespan_state_cycle_requests(app,path,*,cycles=2):
    validate_cycles(cycles)
    return tuple([await lifespan_state_request(app,path) for _ in range(cycles)])


async def lifespan_state_isolation(app,path,*,cycles=2):
    rows=await lifespan_state_cycle_requests(app,path,cycles=cycles)
    if any(v.status_code!=200 for v in rows):raise AssertionError('Cycle request failed')
    return tuple(v.json() for v in rows)

def lifespan_validate_local_path(path):
    if not isinstance(path,str) or not path.startswith('/') or path.startswith('//') or '\\' in path or '#' in path or any(ord(c)<32 or ord(c)==127 for c in path): raise ValueError('Invalid path')
    return path

def lifespan_validate_paths(paths):
    if not isinstance(paths,(tuple,list)) or not 1<=len(paths)<=100: raise ValueError('Invalid paths')
    return tuple(map(lifespan_validate_local_path,paths))

async def lifespan_request_batch(app,paths,*,expected_state=None):
    paths=lifespan_validate_paths(paths)
    async with lifespan_state_client(app,expected_state=expected_state) as (client,state):
        return tuple([await client.get(path) for path in paths])

async def lifespan_json_batch(app,paths,*,expected_state=None,status=200):
    if type(status) is not int or not 100<=status<=599: raise ValueError('Invalid status')
    rows=await lifespan_request_batch(app,paths,expected_state=expected_state)
    if any(r.status_code!=status for r in rows): raise AssertionError('Unexpected response status')
    return tuple(r.json() for r in rows)

async def lifespan_assert_request_isolation(app,path,expected,*,requests=2):
    if type(requests) is not int or not 2<=requests<=100: raise ValueError('Invalid request count')
    rows=await lifespan_json_batch(app,[path]*requests)
    if any(row!=expected for row in rows): raise AssertionError('Request state leaked')
    return True

async def lifespan_status_batch(app,paths,*,expected_state=None):
    return tuple(r.status_code for r in await lifespan_request_batch(app,paths,expected_state=expected_state))

async def lifespan_require_statuses(app,paths,expected):
    paths=lifespan_validate_paths(paths)
    if not isinstance(expected,(tuple,list)) or len(paths)!=len(expected) or any(type(v) is not int or not 100<=v<=599 for v in expected): raise ValueError('Invalid statuses')
    actual=await lifespan_status_batch(app,paths)
    if actual!=tuple(expected): raise AssertionError('Unexpected statuses')
    return actual

def lifespan_state_key_inventory(state):
    rows=lifespan_state(state)
    if len(rows)>100 or any(not isinstance(k,str) for k in rows): raise ValueError('Invalid state keys')
    return tuple(sorted(rows))

def lifespan_require_exact_keys(state,keys):
    if not isinstance(keys,(list,tuple)) or len(keys)>100 or any(not isinstance(k,str) for k in keys): raise ValueError('Invalid keys')
    actual=lifespan_state_key_inventory(state)
    if set(actual)!=set(keys): raise AssertionError('Unexpected lifespan keys')
    return actual

async def lifespan_request_report(app,paths,*,expected_state=None):
    paths=lifespan_validate_paths(paths);responses=await lifespan_request_batch(app,paths,expected_state=expected_state)
    return tuple({'path':p,'status':r.status_code,'bytes':len(r.content)} for p,r in zip(paths,responses,strict=True))
