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

    async def inventory(self):
        result=await self.session.list_tools()
        items=[]
        for tool in result.tools:
            if tool.name in self.allowed:
                items.append(tool.model_dump(mode="json",exclude_none=True))
        if len(json.dumps(items,allow_nan=False).encode())>self.max_bytes:raise ValueError("Inventory too large")
        return items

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
