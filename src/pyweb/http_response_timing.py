from time import perf_counter
class ResponseTimingMiddleware:
    def __init__(self, app):
        self.app=app
    async def __call__(self, scope, receive, send):
        if scope["type"]!="http":
            return await self.app(scope,receive,send)
        start=perf_counter()
        async def wrapped(message):
            if message["type"]=="http.response.start":
                elapsed=max(0,(perf_counter()-start)*1000)
                headers=list(message.get("headers",[]))
                headers.append((b"server-timing",f"app;dur={elapsed:.3f}".encode("ascii")))
                message={**message,"headers":headers}
            await send(message)
        await self.app(scope,receive,wrapped)
