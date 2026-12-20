from starlette.responses import PlainTextResponse
from urllib.parse import parse_qsl
from itertools import islice
import re
class RejectMethodOverride:
    def __init__(self,app,*,query=False,extra_headers=()):
        if type(query) is not bool or isinstance(extra_headers,(str,bytes)):raise ValueError("Invalid override policy")
        names=tuple(islice(extra_headers,33))
        if len(names)>32 or any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z0-9-]{1,100}",n) for n in names):raise ValueError("Invalid override header")
        self.app,self.query=app,query
        self.forbidden={b"x-http-method-override",b"x-method-override",b"x-http-method"}|{n.lower().encode() for n in names}
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            blocked=any(key.lower() in self.forbidden for key,value in scope.get("headers",[]))
            if self.query and not blocked:
                raw=scope.get("query_string",b"")
                try:
                    if len(raw)>8192:raise ValueError()
                    blocked=any(k.casefold()=="_method" for k,v in parse_qsl(raw.decode("ascii"),keep_blank_values=True,max_num_fields=256))
                except (ValueError,UnicodeError):blocked=True
            if blocked:return await PlainTextResponse("Method override not supported",status_code=400,headers={"Cache-Control":"no-store"})(scope,receive,send)
        await self.app(scope,receive,send)
