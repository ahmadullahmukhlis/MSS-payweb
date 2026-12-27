"""Opt-in SDK v1 local MCP client; executable configuration must be trusted."""
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path
import asyncio,json,math,re
from itertools import islice
from .cache_json_codec import canonical_cache_bytes

class Tools:
    def __init__(self,session,allowed,*,max_bytes=262144,max_arguments=65536,
                 call_timeout=20,concurrency=4,max_pending=32):
        self.session=session
        from collections.abc import Mapping
        if isinstance(allowed,(str,bytes,Mapping)):
            raise ValueError("Expected tool inventory")
        try:
            names=tuple(islice(iter(allowed),101))
        except TypeError:
            raise ValueError("Expected tool inventory") from None
        if (not 1<=len(names)<=100 or any(not isinstance(n,str) for n in names)
                or len(set(names))!=len(names)):
            raise ValueError("Invalid tool inventory")
        self.allowed=frozenset(names)
        if (type(max_arguments) is not int or not 1<=max_arguments<=1048576
                or type(call_timeout) not in (int,float) or not math.isfinite(call_timeout)
                or not 0<call_timeout<=120 or type(concurrency) is not int
                or type(max_pending) is not int or not 1<=concurrency<=max_pending<=1000):
            raise ValueError("Invalid tool execution limits")
        self.max_arguments,self.call_timeout=max_arguments,call_timeout
        self._permits=asyncio.Semaphore(concurrency)
        self._max_pending,self._pending=max_pending,0
        self._loop=None
        if not 1<=len(self.allowed)<=100 or any(not isinstance(name,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]{0,63}",name) for name in self.allowed):
            raise ValueError("Explicit tool allowlist required")
        if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid result budget")
        self.max_bytes=max_bytes

    async def inventory(self,*,max_pages=20,max_tools=1000,timeout=None):
        """Read paginated tool definitions, publishing nothing until validated."""
        import asyncio
        timeout=self.call_timeout if timeout is None else timeout
        if (type(max_pages) is not int or not 1<=max_pages<=100
                or type(max_tools) is not int or not 1<=max_tools<=10000
                or type(timeout) not in (int,float) or not math.isfinite(timeout)
                or not 0<timeout<=self.call_timeout):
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

    async def verified_inventory(self,*,required=None,max_pages=20,max_tools=1000,timeout=None):
        """Require selected advertised tools before enabling a workflow."""
        from collections.abc import Mapping
        if required is None:
            names=self.allowed
        else:
            if isinstance(required,(str,bytes,Mapping)):
                raise ValueError("Invalid required inventory")
            try:
                rows=tuple(islice(iter(required),101))
            except TypeError:
                raise ValueError("Invalid required inventory") from None
            if not 1<=len(rows)<=100 or any(not isinstance(n,str) for n in rows) or len(set(rows))!=len(rows):
                raise ValueError("Invalid required inventory")
            names=frozenset(rows)
        if not names<=self.allowed:
            raise PermissionError("Required tool not allowed")
        items=await self.inventory(max_pages=max_pages,max_tools=max_tools,timeout=timeout)
        found={item["name"]:item for item in items}
        if not names<=found.keys():
            raise LookupError("Required MCP tool unavailable")
        selected=[found[n] for n in sorted(names)]
        for item in selected:
            schema=item.get("inputSchema")
            if not isinstance(schema,dict) or schema.get("type")!="object":
                raise ValueError("Invalid MCP input schema")
        return selected

    async def inventory_fingerprint(self,*,required=None):
        import hashlib
        items=await self.verified_inventory(required=required)
        encoded=canonical_cache_bytes(items,maximum=self.max_bytes)
        return hashlib.sha256(encoded).hexdigest()

    async def require_inventory_fingerprint(self,expected,*,required=None):
        import hmac
        if not isinstance(expected,str) or not re.fullmatch(r"[a-f0-9]{64}",expected):
            raise ValueError("Invalid inventory fingerprint")
        actual=await self.inventory_fingerprint(required=required)
        if not hmac.compare_digest(actual,expected):
            raise PermissionError("MCP inventory changed")
        return actual

    async def call_checked(self,name,arguments,*,timeout=None,require_structured=False):
        """Reject reported tool errors and optionally require structured output."""
        if type(require_structured) is not bool:
            raise ValueError("Invalid structured result policy")
        result=await self.call(name,arguments,timeout=timeout)
        error=result.get("isError",False)
        if type(error) is not bool:
            raise ValueError("Invalid MCP error flag")
        if error:
            raise RuntimeError("MCP tool reported failure")
        if require_structured and not isinstance(result.get("structuredContent"),dict):
            raise ValueError("Structured MCP result required")
        return result

    async def call_projected(self,name,arguments,fields,*,timeout=None):
        if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=100 or any(not isinstance(f,str) or not f or len(f)>128 for f in fields) or len(set(fields))!=len(fields):
            raise ValueError("Invalid result projection")
        result=await self.call_checked(name,arguments,timeout=timeout,require_structured=True)
        data=result["structuredContent"]
        if any(f not in data for f in fields):raise ValueError("Missing structured result field")
        projected={f:data[f] for f in fields}
        return json.loads(canonical_cache_bytes(projected,maximum=self.max_bytes))

    async def require_input_fields(self,name,fields):
        if not isinstance(name,str) or name not in self.allowed:raise PermissionError("Tool not allowed")
        if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=100 or any(not isinstance(f,str) or not f or len(f)>128 for f in fields) or len(set(fields))!=len(fields):
            raise ValueError("Invalid input field selection")
        rows=await self.verified_inventory(required=[name])
        schema=rows[0]["inputSchema"]
        properties=schema.get("properties")
        if not isinstance(properties,dict) or not set(fields)<=properties.keys():
            raise ValueError("MCP input contract mismatch")
        return {f:properties[f] for f in fields}

    def capacity_report(self):
        return {"pending":self._pending,"max_pending":self._max_pending,
                "available_admissions":max(0,self._max_pending-self._pending),
                "max_argument_bytes":self.max_arguments,"max_result_bytes":self.max_bytes,
                "call_timeout":self.call_timeout,"allowed_tools":tuple(sorted(self.allowed))}

    def require_admission_capacity(self,count=1):
        if type(count) is not int or not 1<=count<=self._max_pending:
            raise ValueError("Invalid admission count")
        if count>self._max_pending-self._pending:
            raise OverflowError("Tool admission capacity unavailable")
        return self.capacity_report()

    async def call_authorized(self,name,arguments,*,authorize,context=None,timeout=None):
        from inspect import isawaitable
        if not callable(authorize):raise TypeError("Expected authorization policy")
        if not isinstance(name,str) or name not in self.allowed:raise PermissionError("Tool not allowed")
        if type(arguments) is not dict:raise ValueError("Invalid arguments")
        raw=canonical_cache_bytes(arguments,maximum=self.max_arguments)
        decision=authorize(context,name,json.loads(raw))
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Tool execution denied")
        return await self.call_checked(name,json.loads(raw),timeout=timeout)

    async def call_pinned(self,name,arguments,*,fingerprint,timeout=None,require_structured=False):
        """Check the selected tool contract before invoking it; no atomic remote guarantee."""
        if not isinstance(name,str) or name not in self.allowed:
            raise PermissionError("Tool not allowed")
        if type(arguments) is not dict or type(require_structured) is not bool:
            raise ValueError("Invalid invocation policy")
        seconds=self.call_timeout if timeout is None else timeout
        if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=self.call_timeout:
            raise ValueError("Invalid deadline")
        snapshot=canonical_cache_bytes(arguments,maximum=self.max_arguments)
        async with asyncio.timeout(seconds):
            await self.require_inventory_fingerprint(fingerprint,required=[name])
            return await self.call_checked(name,json.loads(snapshot),timeout=seconds,require_structured=require_structured)

    @property
    def pending(self):
        return self._pending

    async def call(self,name,arguments,*,timeout=None):
        """Admit a bounded tool call; a timeout does not prove nonexecution."""
        if not isinstance(name,str) or name not in self.allowed:
            raise PermissionError("Tool not allowed")
        seconds=self.call_timeout if timeout is None else timeout
        if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=self.call_timeout:
            raise ValueError("Invalid tool deadline")
        if type(arguments) is not dict:
            raise ValueError("Invalid tool arguments")
        # Copy before yielding, and reject lossy JSON values.
        try:
            raw=canonical_cache_bytes(arguments,maximum=self.max_arguments)
        except (TypeError,RecursionError,UnicodeError) as exc:
            raise ValueError("Invalid tool arguments") from None
        snapshot=json.loads(raw)
        loop=asyncio.get_running_loop()
        if self._loop is None:self._loop=loop
        if self._loop is not loop:raise RuntimeError("Tool client belongs to another event loop")
        if self._pending>=self._max_pending:raise OverflowError("Tool call admission limit exceeded")
        self._pending+=1
        try:
            async with asyncio.timeout(seconds):
                async with self._permits:
                    result=await self.session.call_tool(name,arguments=snapshot)
                    output=result.model_dump(mode="json",exclude_none=True)
                    if type(output) is not dict:raise ValueError("Invalid tool result")
                    try:
                        return json.loads(canonical_cache_bytes(output,maximum=self.max_bytes))
                    except (TypeError,RecursionError,UnicodeError):
                        raise ValueError("Invalid tool result") from None
        finally:
            self._pending-=1

@asynccontextmanager
async def local_client(executable,args,*,allowed,timeout=20,env=None):
    if not isinstance(executable,(str,Path)):
        raise ValueError("Trusted absolute executable required")
    path=Path(executable)
    if not path.is_absolute() or not path.is_file():raise ValueError("Trusted absolute executable required")
    if not isinstance(args,(list,tuple)) or len(args)>32 or any(not isinstance(arg,str) or len(arg)>4096 or "\x00" in arg for arg in args):
        raise ValueError("Invalid executable arguments")
    if type(timeout) not in (float,int) or not math.isfinite(timeout) or not 1<=timeout<=120:raise ValueError("Invalid timeout")
    if env is not None and (not isinstance(env,dict) or len(env)>32 or any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",k) or not isinstance(v,str) or "\x00" in v for k,v in env.items())):raise ValueError("Invalid child environment")
    # Check policy before launching any child process.
    allowed=tuple(Tools(None,allowed).allowed)
    from mcp import ClientSession,StdioServerParameters
    from mcp.client.stdio import stdio_client
    parameters=StdioServerParameters(command=str(path),args=list(args),env=env or {})
    async with stdio_client(parameters) as (read,write):
        async with ClientSession(read,write,read_timeout_seconds=timedelta(seconds=timeout)) as session:
            await session.initialize()
            yield Tools(session,allowed,call_timeout=timeout)
