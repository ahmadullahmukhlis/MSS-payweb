class WebSocketOriginGuard:
    def __init__(self,app,*,origins):
        self.app=app
        self.origins=frozenset(origins)
        if not self.origins or any(not isinstance(v,str) or not v.startswith("https://") or "*" in v for v in self.origins):raise ValueError("Explicit HTTPS origins required")
    async def __call__(self,scope,receive,send):
        if scope["type"]=="websocket":
            origins=[v.decode("latin1") for k,v in scope.get("headers",[]) if k.lower()==b"origin"]
            if len(origins)!=1 or origins[0] not in self.origins:
                await send({"type":"websocket.close","code":1008})
                return
        await self.app(scope,receive,send)
