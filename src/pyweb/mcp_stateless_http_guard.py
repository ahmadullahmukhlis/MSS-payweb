"""Opt-in protection for a trusted, stateless MCP HTTP application.

Mount only a stateless MCP application with independently authorized tool
handlers. This guard is not an OAuth authorization server, session manager,
TLS terminator or complete MCP authorization specification implementation.
Behind a reverse proxy, configure trusted ASGI scheme handling; this code
does not trust forwarding headers directly.
"""
from itertools import islice
from urllib.parse import urlsplit
from starlette.responses import Response
from starlette.concurrency import run_in_threadpool
from .http_trusted_host_guard import normalize_hostname,host_authority_header,host_effective_port
from .http_bearer_token_parser import bearer_from_scope,bearer_challenge_headers
from .http_request_size_limit import StrictRequestSizeLimit,content_length
from .orm_tools import sync_call


def _origin(value):
    if (not isinstance(value,str) or not value.isascii() or len(value)>300
            or any(ord(c)<=32 or ord(c)==127 for c in value)):
        raise ValueError("Invalid origin")
    url=urlsplit(value)
    if (url.scheme!="https" or not url.hostname or url.username is not None
            or url.password is not None or url.path or url.query or url.fragment):
        raise ValueError("Expected HTTPS origin")
    host=normalize_hostname(url.hostname)
    port=443 if url.port is None else url.port
    if not 1<=port<=65535:raise ValueError("Invalid origin port")
    canonical="https://"+host+(":"+str(port) if port!=443 else "")
    if value!=canonical:raise ValueError("Expected canonical origin")
    return canonical


class StatelessMCPGuard:
    """Reject unauthorized traffic before reading a request body."""
    def __init__(self,app,*,origin,resolve,authorize,allowed_origins=(),
                 max_bytes=262144,max_messages=4096,timeout=15):
        if not callable(app) or not callable(resolve) or not callable(authorize):
            raise TypeError("Explicit app, token resolver and policy required")
        self.origin=_origin(origin)
        parsed=urlsplit(self.origin)
        self.authority=(parsed.hostname,parsed.port or 443)
        if isinstance(allowed_origins,(str,bytes)):raise ValueError("Expected origin inventory")
        rows=tuple(islice(allowed_origins,33))
        if len(rows)>32:raise ValueError("Origin inventory limit exceeded")
        self.origins=frozenset(_origin(v) for v in rows)
        self.app=app
        self.resolve,self.authorize=resolve,authorize
        self.bounded=StrictRequestSizeLimit(app,max_bytes=max_bytes,max_messages=max_messages,timeout=timeout)

    async def __call__(self,scope,receive,send):
        if scope["type"]=="lifespan":
            return await self.app(scope,receive,send)
        if scope["type"]=="websocket":
            return await send({"type":"websocket.close","code":1008})
        if scope["type"]!="http":raise ValueError("Unsupported scope")
        private={"Cache-Control":"no-store"}
        async def deny(status,headers=None):
            await Response(status_code=status,headers=headers or private)(scope,receive,send)
        if scope.get("scheme")!="https":return await deny(403)
        method=scope.get("method")
        if method not in ("GET","POST","DELETE"):
            return await deny(405,{**private,"Allow":"GET, POST, DELETE"})
        try:
            headers=tuple(islice(scope.get("headers",()),1001))
            if len(headers)>1000:raise ValueError("Header budget exceeded")
            content_length(headers)
            host,port=host_authority_header(headers)
            if (host,host_effective_port(port,"https"))!=self.authority:
                return await deny(403)
            origins=[v.decode("ascii") for k,v in headers if k.lower()==b"origin"]
            if len(origins)>1 or origins and _origin(origins[0]) not in self.origins:
                return await deny(403)
            if any(k.lower()==b"mcp-session-id" for k,v in headers):
                return await deny(400)
        except (ValueError,UnicodeError):
            return await deny(400)
        try:token=bearer_from_scope({**scope,"headers":headers})
        except ValueError:token=None
        if token is None:return await deny(401,bearer_challenge_headers("mcp"))
        principal=await run_in_threadpool(sync_call,self.resolve,token)
        if principal is None:return await deny(401,bearer_challenge_headers("mcp"))
        if await run_in_threadpool(sync_call,self.authorize,principal,method) is not True:
            return await deny(403)
        # The original authorization header is removed after verification.
        # Tool handlers can consume this trusted request-local state.
        state=dict(scope.get("state",{}))
        state["mcp_principal"]=principal
        child={**scope,"state":state,"headers":[(k,v) for k,v in headers if k.lower()!=b"authorization"]}
        async def private_send(message):
            if message["type"]=="http.response.start":
                rows=message.get("headers",[])
                rows=[(k,v) for k,v in rows if k.lower() not in (b"cache-control",b"mcp-session-id")]
                message={**message,"headers":[*rows,(b"cache-control",b"no-store")]}
            await send(message)
        await self.bounded(child,receive,private_send)
