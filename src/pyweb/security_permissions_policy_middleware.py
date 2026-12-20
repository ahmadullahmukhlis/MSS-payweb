import re
from itertools import islice
def _features(values):
    if isinstance(values,(str,bytes)):raise ValueError("Expected feature collection")
    raw=tuple(islice(values,129))
    if len(raw)>128 or any(not isinstance(n,str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}",n) for n in raw):raise ValueError("Invalid feature names")
    return set(raw)
class PermissionsPolicy:
    def __init__(self,app,*,disabled,self_only=()):
        disabled,self_only=_features(disabled),_features(self_only)
        if not disabled and not self_only or disabled&self_only:raise ValueError("Conflicting feature policies")
        self.app=app
        self.value=", ".join(n+("=()" if n in disabled else "=(self)") for n in sorted(disabled|self_only)).encode("ascii")
    async def __call__(self,scope,receive,send):
        async def wrapped(message):
            if message["type"]=="http.response.start":
                headers=[(k,v) for k,v in message.get("headers",[]) if k.lower()!=b"permissions-policy"]
                message={**message,"headers":headers+[(b"permissions-policy",self.value)]}
            await send(message)
        await self.app(scope,receive,wrapped if scope["type"]=="http" else send)
