import asyncio
import math
from contextvars import ContextVar
from dataclasses import dataclass
from collections.abc import Mapping
from starlette.responses import JSONResponse

@dataclass
class _DeadlineScope:
    end: float
    loop: object
    active: bool = True

class HandlerDeadlineExceeded(TimeoutError):
    pass

_deadline = ContextVar("handler_deadline", default=None)

def validate_timeout(seconds):
    if type(seconds) not in (int, float) or not math.isfinite(seconds) or not 0 < seconds <= 3600:
        raise ValueError("Invalid timeout")
    return float(seconds)

def route_deadlines(routes):
    if not isinstance(routes, Mapping) or len(routes)>1000:
        raise ValueError("Invalid route inventory")
    result = {}
    for key, value in routes.items():
        if (not isinstance(key, tuple) or len(key)!=2
                or key[0] not in ("GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS","TRACE","CONNECT")
                or not isinstance(key[1],str) or not key[1].startswith("/") or key[1].startswith("//")
                or len(key[1])>2048 or any(ord(c)<32 or ord(c)==127 or c in "?#" for c in key[1])):
            raise ValueError("Invalid route")
        result[key] = validate_timeout(value)
    return result

def deadline_for(scope, routes, default):
    return routes.get((scope.get("method"),scope.get("path")), default)

def current_deadline():
    scope=_deadline.get()
    if scope is None:
        return None
    if not scope.active:
        raise RuntimeError("Handler deadline scope expired")
    if scope.loop is not asyncio.get_running_loop():
        raise RuntimeError("Handler deadline scope belongs to another loop")
    return scope.end

def remaining():
    value = current_deadline()
    return None if value is None else max(0., value-asyncio.get_running_loop().time())

def require_time():
    value = remaining()
    if value is not None and value <= 0:
        raise HandlerDeadlineExceeded("Handler deadline exceeded")
    return value

def timeout_response():
    return JSONResponse({"detail":"Handler deadline exceeded"},status_code=504,headers={"Cache-Control":"no-store"})

async def run_with_deadline(awaitable, seconds):
    try:
        delay=validate_timeout(seconds)
        loop=asyncio.get_running_loop()
        parent=current_deadline()
    except BaseException:
        if asyncio.iscoroutine(awaitable):
            awaitable.close()
        raise
    end=loop.time()+delay
    if parent is not None:
        end=min(parent,end)
    if end<=loop.time():
        if asyncio.iscoroutine(awaitable):
            awaitable.close()
        raise HandlerDeadlineExceeded("Handler deadline exceeded")
    scope=_DeadlineScope(end,loop)
    token=_deadline.set(scope)
    timer=asyncio.timeout_at(end)
    try:
        async with timer:
            result=await awaitable
        if timer.expired() or loop.time()>=end:
            raise HandlerDeadlineExceeded("Handler deadline exceeded")
        return result
    except TimeoutError as exc:
        if timer.expired() and not isinstance(exc,HandlerDeadlineExceeded):
            raise HandlerDeadlineExceeded("Handler deadline exceeded") from exc
        raise
    finally:
        scope.active=False
        _deadline.reset(token)

class HandlerDeadline:
    def __init__(self,app,*,default=30,routes=None,ceiling=None):
        if not callable(app):
            raise TypeError("Expected ASGI application")
        self.app=app
        self.default=validate_timeout(default)
        policies=route_deadlines({} if routes is None else routes)
        if ceiling is not None:
            ceiling=validate_timeout(ceiling)
            self.default=min(self.default,ceiling)
            policies={key:min(value,ceiling) for key,value in policies.items()}
        from types import MappingProxyType
        self.routes=MappingProxyType(policies)
    async def __call__(self,scope,receive,send):
        if scope.get("type")!="http": return await self.app(scope,receive,send)
        started=False
        owner=None
        def check():
            if owner is None or not owner.active:
                raise RuntimeError("Handler deadline scope expired")
            if owner.loop is not asyncio.get_running_loop():
                raise RuntimeError("Handler deadline scope belongs to another loop")
            if owner.loop.time()>=owner.end:
                raise HandlerDeadlineExceeded("Handler deadline exceeded")
        async def track(message):
            nonlocal started
            check()
            if message["type"]=="http.response.start": started=True
            await send(message)
            check()
        async def checked_receive():
            check()
            message=await receive()
            check()
            return message
        async def execute():
            nonlocal owner
            owner=_deadline.get()
            await self.app(scope,checked_receive,track)
        try:
            await run_with_deadline(execute(),deadline_for(scope,self.routes,self.default))
        except HandlerDeadlineExceeded:
            if started: raise
            await timeout_response()(scope,receive,send)


def install_handler_deadline(app, **options):
    app.add_middleware(HandlerDeadline,**options)
    return app


def deadline_budget(seconds=None):
    available=require_time()
    if seconds is None:
        if available is None:raise RuntimeError("No active handler deadline")
        return available
    limit=validate_timeout(seconds)
    return limit if available is None else min(limit,available)

async def run_deadline_factory(factory,*,seconds=None):
    if not callable(factory):raise TypeError("Expected awaitable factory")
    budget=deadline_budget(seconds)
    async def invoke():
        import inspect
        result=factory()
        if not inspect.isawaitable(result):raise TypeError("Expected awaitable")
        return await result
    return await run_with_deadline(invoke(),budget)

async def deadline_sleep(seconds):
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or seconds<0 or seconds>3600:raise ValueError("Invalid sleep")
    budget=require_time()
    if budget is not None and seconds>=budget:raise HandlerDeadlineExceeded("Insufficient deadline budget")
    await asyncio.sleep(seconds)
    require_time()

def deadline_report():
    budget=remaining()
    return {"active":budget is not None,"remaining_seconds":budget,"expired":budget is not None and budget<=0}

def deadline_require_budget(seconds):
    limit=validate_timeout(seconds)
    available=require_time()
    if available is not None and available<limit:raise HandlerDeadlineExceeded("Insufficient deadline budget")
    return limit
