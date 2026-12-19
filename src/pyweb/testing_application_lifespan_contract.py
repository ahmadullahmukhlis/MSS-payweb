from contextlib import asynccontextmanager
from fastapi import FastAPI
@asynccontextmanager
async def test_lifespan(app):
    if not isinstance(app,FastAPI):raise TypeError("FastAPI application required")
    async with app.router.lifespan_context(app) as state:
        yield state
test_lifespan.__test__=False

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

def require_state_keys(state,keys):
    if not isinstance(keys,(tuple,list)) or len(keys)>100 or any(not isinstance(k,str) or not k for k in keys):raise ValueError("Invalid state keys")
    state=lifespan_state(state)
    if any(k not in state for k in keys):raise AssertionError("Missing lifespan state key")
    return state

async def capture_lifespan(app,*,keys=()):
    async with test_lifespan(validate_application(app)) as state:
        return require_state_keys(state,keys)

async def run_in_lifespan(app,callback,*,keys=()):
    if not callable(callback):raise TypeError("Callback required")
    async with test_lifespan(validate_application(app)) as state:
        return await callback(require_state_keys(state,keys))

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

async def lifespan_report(app,*,cycles=2,keys=()):
    rows=await repeat_lifespan(app,cycles=cycles,keys=keys)
    return {"cycles":len(rows),"state_keys":tuple(tuple(sorted(r)) for r in rows)}
