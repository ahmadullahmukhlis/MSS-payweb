import re
class PermissionsPolicy:
    def __init__(self,app,*,disabled):
        names=tuple(sorted(set(disabled)))
        if not names or any(not re.fullmatch(r"[a-z][a-z0-9-]*",n) for n in names):raise ValueError("Invalid feature names")
        self.app=app
        self.value=", ".join(n+"=()" for n in names).encode("ascii")
    async def __call__(self,scope,receive,send):
        async def wrapped(message):
            if message["type"]=="http.response.start":
                headers=[(k,v) for k,v in message.get("headers",[]) if k.lower()!=b"permissions-policy"]
                message={**message,"headers":headers+[(b"permissions-policy",self.value)]}
            await send(message)
        await self.app(scope,receive,wrapped if scope["type"]=="http" else send)
