from time import monotonic
class ResponseMetrics:
    def __init__(self,app,*,record,clock=monotonic):
        if not callable(record):raise TypeError("Recorder required")
        self.app,self.record,self.clock=app,record,clock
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
            try:self.record({"route":getattr(route,"path_format","unmatched"),"method":scope.get("method"),"status":status,"completed":completed,"seconds":max(0,self.clock()-start)})
            except Exception:pass
