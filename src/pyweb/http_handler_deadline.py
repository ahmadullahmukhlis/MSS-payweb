import asyncio
import math
from contextvars import ContextVar
from starlette.responses import JSONResponse

_deadline = ContextVar("handler_deadline", default=None)

def validate_timeout(seconds):
    if type(seconds) not in (int, float) or not math.isfinite(seconds) or not 0 < seconds <= 3600:
        raise ValueError("Invalid timeout")
    return float(seconds)

def route_deadlines(routes):
    result = {}
    for key, value in routes.items():
        if not isinstance(key, tuple) or len(key) != 2 or not all(isinstance(x,str) for x in key) or not key[1].startswith("/"):
            raise ValueError("Invalid route")
        result[key] = validate_timeout(value)
    return result

def deadline_for(scope, routes, default):
    return routes.get((scope.get("method"),scope.get("path")), default)

def current_deadline():
    return _deadline.get()

def remaining():
    value = current_deadline()
    return None if value is None else max(0., value-asyncio.get_running_loop().time())

def require_time():
    value = remaining()
    if value is not None and value <= 0:
        raise TimeoutError("Handler deadline exceeded")
    return value

def timeout_response():
    return JSONResponse({"detail":"Handler deadline exceeded"},status_code=504,headers={"Cache-Control":"no-store"})

async def run_with_deadline(awaitable, seconds):
    try:
        delay = validate_timeout(seconds)
    except Exception:
        if asyncio.iscoroutine(awaitable): awaitable.close()
        raise
    loop=asyncio.get_running_loop()
    end=loop.time()+delay
    parent=current_deadline()
    if parent is not None: end=min(parent,end)
    token=_deadline.set(end)
    try:
        async with asyncio.timeout_at(end):
            return await awaitable
    finally:
        _deadline.reset(token)

class HandlerDeadline:
    def __init__(self,app,*,default=30,routes=None):
        self.app=app
        self.default=validate_timeout(default)
        self.routes=route_deadlines(routes or {})
    async def __call__(self,scope,receive,send):
        if scope.get("type")!="http": return await self.app(scope,receive,send)
        started=False
        async def track(message):
            nonlocal started
            if message["type"]=="http.response.start": started=True
            await send(message)
        try:
            await run_with_deadline(self.app(scope,receive,track),deadline_for(scope,self.routes,self.default))
        except TimeoutError:
            if started: raise
            await timeout_response()(scope,receive,send)

def install_handler_deadline(app, **options):
    app.add_middleware(HandlerDeadline,**options)
    return app
