class SecurityHeaders:
    def __init__(self,app,*,hsts=False,csp=None):
        if csp is not None and (not isinstance(csp,str) or not csp or any(ord(c)<32 or ord(c)>126 for c in csp)):raise ValueError("Invalid CSP")
        self.app=app
        self.headers={b"x-content-type-options":b"nosniff",b"referrer-policy":b"strict-origin-when-cross-origin",b"x-frame-options":b"DENY"}
        if hsts:self.headers[b"strict-transport-security"]=b"max-age=31536000"
        if csp:self.headers[b"content-security-policy"]=csp.encode("ascii")
    async def __call__(self,scope,receive,send):
        async def wrapped(message):
            if message["type"]=="http.response.start":
                headers=[(k,v) for k,v in message.get("headers",[]) if k.lower() not in self.headers]
                message={**message,"headers":headers+list(self.headers.items())}
            await send(message)
        await self.app(scope,receive,wrapped if scope["type"]=="http" else send)
