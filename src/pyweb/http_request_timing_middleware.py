import time
from math import isfinite

class RequestTiming:
    def __init__(self,app,*,observe,clock=time.monotonic):
        if not callable(app) or not callable(observe) or not callable(clock):raise TypeError("Expected callable timing configuration")
        self.app,self.observe,self.clock=app,observe,clock
    def _stamp(self):
        try:
            value=self.clock()
            if type(value) in (int,float) and isfinite(value):return value
        except Exception:pass
        return None
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":return await self.app(scope,receive,send)
        start=self._stamp()
        status=None;completed=False
        async def wrapped(message):
            nonlocal status,completed
            await send(message)
            if message["type"]=="http.response.start":status=message["status"]
            if message["type"]=="http.response.body" and not message.get("more_body",False):completed=True
        try:return await self.app(scope,receive,wrapped)
        finally:
            end=self._stamp()
            if start is not None and end is not None:
                try:
                    elapsed=max(0,end-start)*1000
                    if isfinite(elapsed):
                        route=scope.get("route")
                        self.observe({"method":scope.get("method"),"route":getattr(route,"path","unknown"),"status":status,"completed":completed,"elapsed_ms":elapsed})
                except Exception:pass
