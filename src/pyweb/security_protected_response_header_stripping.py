from itertools import islice
import re

class ServerHeaderPolicy:
    def __init__(self,app,*,headers=("server","x-powered-by","x-aspnet-version")):
        if isinstance(headers,(str,bytes)):raise ValueError("Invalid header inventory")
        names=tuple(islice(headers,129))
        if len(names)>128 or any(not isinstance(name,str) or not re.fullmatch(r"[!#$%&'*+.^_\x60|~0-9A-Za-z-]{1,256}",name) for name in names):raise ValueError("Invalid header name")
        self.app,self.names=app,{name.lower().encode() for name in names}
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":return await self.app(scope,receive,send)
        async def wrapped(message):
            if message["type"]=="http.response.start":
                message={**message,"headers":[(key,value) for key,value in message.get("headers",[]) if key.lower() not in self.names]}
            await send(message)
        await self.app(scope,receive,wrapped)
