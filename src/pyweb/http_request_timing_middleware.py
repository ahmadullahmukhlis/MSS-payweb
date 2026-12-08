import time

class RequestTiming:
    def __init__(self,app,*,observe,clock=time.monotonic):
        if not callable(observe):raise TypeError("Expected observer")
        self.app,self.observe,self.clock=app,observe,clock
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":return await self.app(scope,receive,send)
        start=self.clock()
        status=None
        completed=False
        async def wrapped(message):
            nonlocal status,completed
            await send(message)
            if message["type"]=="http.response.start":status=message["status"]
            if message["type"]=="http.response.body" and not message.get("more_body",False):completed=True
        try:await self.app(scope,receive,wrapped)
        finally:
            route=scope.get("route")
            self.observe({"method":scope.get("method"),"route":getattr(route,"path","unknown"),"status":status,"completed":completed,"elapsed_ms":max(0,self.clock()-start)*1000})
