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

async def run_in_lifespan(app,callback):
    import inspect
    if not callable(callback):raise TypeError("Callback required")
    async with test_lifespan(app) as state:
        result=callback(state_mapping(state))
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
