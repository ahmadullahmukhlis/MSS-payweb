class ResponseBytes:
    def __init__(self,app,*,record):
        if not callable(record):raise TypeError("Recorder required")
        self.app,self.record=app,record
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":return await self.app(scope,receive,send)
        total=0
        completed=False
        async def wrapped(message):
            nonlocal total,completed
            await send(message)
            if message["type"]=="http.response.body":
                total+=len(message.get("body",b""))
                completed=not message.get("more_body",False)
        try:await self.app(scope,receive,wrapped)
        finally:
            try:self.record({"route":getattr(scope.get("route"),"path_format","unmatched"),"bytes":total,"completed":completed})
            except Exception:pass
