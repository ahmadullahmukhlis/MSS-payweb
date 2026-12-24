"""Opt-in SDK v1 local MCP client; executable configuration must be trusted."""
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path
import json,math,re

class Tools:
    def __init__(self,session,allowed,*,max_bytes=262144):
        self.session=session
        self.allowed=frozenset(allowed)
        if not 1<=len(self.allowed)<=100 or any(not isinstance(name,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]{0,63}",name) for name in self.allowed):
            raise ValueError("Explicit tool allowlist required")
        if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid result budget")
        self.max_bytes=max_bytes

    async def inventory(self,*,max_pages=20,max_tools=1000,timeout=20):
        """Read paginated tool definitions, publishing nothing until validated."""
        import asyncio
        if (type(max_pages) is not int or not 1<=max_pages<=100
                or type(max_tools) is not int or not 1<=max_tools<=10000
                or type(timeout) not in (int,float) or not math.isfinite(timeout)
                or not 0<timeout<=120):
            raise ValueError("Invalid inventory limits")
        items=[]
        seen_names=set()
        seen_cursors=set()
        cursor=None
        total=0
        used=2
        async with asyncio.timeout(timeout):
            for _ in range(max_pages):
                result=await (self.session.list_tools() if cursor is None else
                              self.session.list_tools(cursor=cursor))
                for tool in result.tools:
                    total+=1
                    if total>max_tools:
                        raise ValueError("Tool inventory exceeds count budget")
                    if not isinstance(tool.name,str) or len(tool.name)>256 or tool.name in seen_names:
                        raise ValueError("Invalid or duplicate tool name")
                    seen_names.add(tool.name)
                    if tool.name not in self.allowed:
                        continue
                    value=tool.model_dump(mode="json",exclude_none=True)
                    if not isinstance(value,dict) or value.get("name")!=tool.name:
                        raise ValueError("Invalid tool definition")
                    encoded=json.dumps(value,allow_nan=False,ensure_ascii=True,separators=(",",":")).encode()
                    used+=len(encoded)+(1 if items else 0)
                    if used>self.max_bytes:
                        raise ValueError("Inventory too large")
                    items.append(value)
                cursor=getattr(result,"nextCursor",None)
                if cursor is None:
                    return items
                if (not isinstance(cursor,str) or not 1<=len(cursor)<=4096
                        or cursor in seen_cursors):
                    raise ValueError("Invalid or repeated inventory cursor")
                seen_cursors.add(cursor)
        raise ValueError("Inventory page budget exceeded")

    async def call(self,name,arguments):
        if name not in self.allowed:raise PermissionError("Tool not allowed")
        if not isinstance(arguments,dict) or len(json.dumps(arguments,allow_nan=False).encode())>65536:
            raise ValueError("Invalid tool arguments")
        result=await self.session.call_tool(name,arguments=arguments)
        output=result.model_dump(mode="json",exclude_none=True)
        if len(json.dumps(output,allow_nan=False).encode())>self.max_bytes:raise ValueError("Tool result too large")
        return output

@asynccontextmanager
async def local_client(executable,args,*,allowed,timeout=20,env=None):
    path=Path(executable)
    if not path.is_absolute() or not path.is_file():raise ValueError("Trusted absolute executable required")
    if not isinstance(args,(list,tuple)) or len(args)>32 or any(not isinstance(arg,str) or len(arg)>4096 or "\x00" in arg for arg in args):
        raise ValueError("Invalid executable arguments")
    if type(timeout) not in (float,int) or not math.isfinite(timeout) or not 1<=timeout<=120:raise ValueError("Invalid timeout")
    if env is not None and (not isinstance(env,dict) or len(env)>32 or any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",k) or not isinstance(v,str) or "\x00" in v for k,v in env.items())):raise ValueError("Invalid child environment")
    allowed=tuple(allowed)
    # Check policy before launching any child process.
    Tools(None,allowed)
    from mcp import ClientSession,StdioServerParameters
    from mcp.client.stdio import stdio_client
    parameters=StdioServerParameters(command=str(path),args=list(args),env=env or {})
    async with stdio_client(parameters) as (read,write):
        async with ClientSession(read,write,read_timeout_seconds=timedelta(seconds=timeout)) as session:
            await session.initialize()
            yield Tools(session,allowed)
