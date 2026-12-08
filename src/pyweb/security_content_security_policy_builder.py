import re
class ContentSecurityPolicy:
    def __init__(self,app,*,directives,report_only=False):
        self.app=app
        parts=[]
        for name,values in directives.items():
            if not re.fullmatch("[a-z][a-z0-9-]*",name):raise ValueError("Invalid directive")
            if isinstance(values,str):raise TypeError("Expected source list")
            values=tuple(values)
            if any(not isinstance(v,str) or not v or any(c.isspace() or c in ";," or ord(c)<33 or ord(c)>126 for c in v) for v in values):raise ValueError("Invalid source")
            parts.append(" ".join((name,*values)))
        if not parts:raise ValueError("Policy required")
        self.value="; ".join(parts).encode("ascii")
        self.header=b"content-security-policy-report-only" if report_only else b"content-security-policy"
    async def __call__(self,scope,receive,send):
        async def wrapped(message):
            if message["type"]=="http.response.start":
                headers=list(message.get("headers",[]))
                headers.append((self.header,self.value))
                message={**message,"headers":headers}
            await send(message)
        await self.app(scope,receive,wrapped if scope["type"]=="http" else send)
