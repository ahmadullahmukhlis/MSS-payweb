from starlette.responses import JSONResponse

class RequestSizeLimit:
    def __init__(self,app,*,max_bytes=1048576,max_chunks=4096):
        if not callable(app) or type(max_bytes) is not int or not 1<=max_bytes<=67108864 or type(max_chunks) is not int or not 1<=max_chunks<=65536:
            raise ValueError("Invalid request size policy")
        self.app,self.max_bytes,self.max_chunks=app,max_bytes,max_chunks
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":
            return await self.app(scope,receive,send)
        async def reject(status,detail):
            await JSONResponse({"detail":detail},status_code=status)(scope,receive,send)
        lengths=[v for k,v in scope.get("headers",[]) if k.lower()==b"content-length"]
        if len(lengths)>1 or (lengths and (not lengths[0].isdigit() or len(lengths[0])>20)):
            return await reject(400,"Invalid Content-Length")
        declared=int(lengths[0]) if lengths else None
        if declared is not None and declared>self.max_bytes:
            return await reject(413,"Request body too large")
        parts=[];total=count=0
        while True:
            message=await receive()
            if message["type"]=="http.disconnect":return
            if message["type"]!="http.request":return await reject(400,"Invalid request event")
            body=message.get("body",b"")
            if not isinstance(body,bytes):return await reject(400,"Invalid request body")
            count+=1;total+=len(body)
            if total>self.max_bytes or count>self.max_chunks:return await reject(413,"Request body too large")
            parts.append(body)
            if not message.get("more_body",False):break
        if declared is not None and total!=declared:return await reject(400,"Content-Length mismatch")
        consumed=False
        async def replay():
            nonlocal consumed
            if not consumed:
                consumed=True
                return {"type":"http.request","body":b"".join(parts),"more_body":False}
            return await receive()
        await self.app(scope,replay,send)

def validate_body_budget(max_bytes):
    if type(max_bytes) is not int or not 1<=max_bytes<=67108864:raise ValueError("Invalid request size")
    return max_bytes

def content_length(headers):
    from itertools import islice
    rows = tuple(islice(headers, 1025))
    if len(rows) > 1024:
        raise ValueError("Request header count exceeded")
    values = []
    transfer = []
    size = 0
    for row in rows:
        if not isinstance(row, (tuple, list)) or len(row) != 2:
            raise ValueError("Invalid request header pair")
        name, value = row
        if not isinstance(name, bytes) or not isinstance(value, bytes):
            raise ValueError("Invalid request headers")
        size += len(name) + len(value)
        if size > 65536:
            raise ValueError("Request header budget exceeded")
        if name.lower() == b"content-length":
            values.append(value)
        elif name.lower() == b"transfer-encoding":
            transfer.append(value)
    if values and transfer:
        raise ValueError("Conflicting request framing")
    if not values:
        return None
    if len(values) != 1 or not 1 <= len(values[0]) <= 20 or not values[0].isdigit():
        raise ValueError("Invalid Content-Length")
    return int(values[0])

def declared_body_fits(headers,max_bytes):
    limit=validate_body_budget(max_bytes);length=content_length(headers)
    return length is None or length<=limit

def remaining_body_bytes(consumed,max_bytes):
    if type(consumed) is not int or consumed<0:raise ValueError("Invalid consumed bytes")
    return max(0,validate_body_budget(max_bytes)-consumed)

def body_budget_report(body,max_bytes):
    if not isinstance(body,bytes):raise TypeError("Expected bytes")
    limit=validate_body_budget(max_bytes)
    return {"bytes":len(body),"remaining":remaining_body_bytes(len(body),limit),"fits":len(body)<=limit}

async def collect_body(receive,*,max_bytes,max_messages=10000):
    validate_body_budget(max_bytes)
    if type(max_messages) is not int or not 1<=max_messages<=100000:raise ValueError("Invalid message budget")
    body=bytearray()
    for _ in range(max_messages):
        message=await receive()
        if not isinstance(message, dict):raise ValueError("Invalid ASGI message")
        if message.get("type")=="http.disconnect":return None
        if message.get("type")!="http.request":raise ValueError("Unexpected ASGI message")
        if type(message.get("more_body",False)) is not bool:raise ValueError("Invalid body continuation")
        chunk=message.get("body",b"")
        if not isinstance(chunk,bytes):raise ValueError("Invalid request body")
        if len(body)+len(chunk)>max_bytes:raise OverflowError("Request body too large")
        body.extend(chunk)
        if not message.get("more_body",False):return bytes(body)
    raise OverflowError("Request message budget exceeded")

def replay_body(body,receive):
    if not isinstance(body,bytes):raise TypeError("Expected bytes")
    consumed=False
    async def replay():
        nonlocal consumed
        if not consumed:
            consumed=True
            return {"type":"http.request","body":body,"more_body":False}
        return await receive()
    return replay

def require_body_length(body,headers):
    length=content_length(headers)
    if length is not None and length!=len(body):raise ValueError("Content-Length mismatch")
    return body

async def read_checked_body(scope,receive,*,max_bytes,max_messages=10000):
    headers=scope.get("headers",[])
    validate_body_budget(max_bytes)
    validate_message_budget(max_messages)
    declared=content_length(headers)
    if declared is not None and declared>max_bytes:raise OverflowError("Request body too large")
    body=await collect_body(receive,max_bytes=max_bytes,max_messages=max_messages)
    if body is not None and declared is not None and len(body)!=declared:
        raise ValueError("Content-Length mismatch")
    return body

class StrictRequestSizeLimit(RequestSizeLimit):
    def __init__(self,app,*,max_bytes=1048576,max_messages=10000):
        super().__init__(app,max_bytes=max_bytes)
        if type(max_messages) is not int or not 1<=max_messages<=100000:raise ValueError("Invalid message budget")
        self.max_messages=max_messages
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":return await self.app(scope,receive,send)
        try:body=await read_checked_body(scope,receive,max_bytes=self.max_bytes,max_messages=self.max_messages)
        except OverflowError:
            return await JSONResponse({"detail":"Request body too large"},status_code=413,headers={"Cache-Control":"no-store"})(scope,receive,send)
        except ValueError:
            return await JSONResponse({"detail":"Invalid request body"},status_code=400,headers={"Cache-Control":"no-store"})(scope,receive,send)
        if body is not None:return await self.app(scope,replay_body(body,receive),send)

def validate_message_budget(value):
    if type(value) is not int or not 1<=value<=100000:raise ValueError("Invalid message budget")
    return value


def request_body_policy(max_bytes,max_messages=10000):
    return {"max_bytes":validate_body_budget(max_bytes),"max_messages":validate_message_budget(max_messages)}


def request_policy_table(routes):
    if not isinstance(routes,dict) or len(routes)>1000:raise ValueError("Invalid route inventory")
    result={}
    for key,policy in routes.items():
        if not isinstance(key,tuple) or len(key)!=2 or key[0] not in ("GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS") or not isinstance(key[1],str) or not key[1].startswith("/"):
            raise ValueError("Invalid route key")
        if not isinstance(policy,dict) or set(policy)!={"max_bytes","max_messages"}:raise ValueError("Invalid route policy")
        result[key]=request_body_policy(**policy)
    return result


def request_policy_resolve(routes,method,path,*,default):
    default=request_body_policy(**default)
    return request_policy_table(routes).get((method,path),default)


def request_scope_policy(scope,routes,*,default):
    if scope.get("type")!="http":raise ValueError("Expected HTTP scope")
    return request_policy_resolve(routes,scope.get("method"),scope.get("path"),default=default)


def request_policy_report(scope,routes,*,default):
    policy=request_scope_policy(scope,routes,default=default)
    length=content_length(scope.get("headers",()))
    return {**policy,"declared_bytes":length,"fits":length is None or length<=policy["max_bytes"]}


def request_policy_restrict(policy,ceiling):
    left=request_body_policy(**policy);right=request_body_policy(**ceiling)
    return {key:min(left[key],right[key]) for key in left}


def request_policy_overrides(routes,*,ceiling):
    return {key:request_policy_restrict(policy,ceiling) for key,policy in request_policy_table(routes).items()}


def request_policy_middleware(app,routes,*,default,ceiling=None):
    if not callable(app):raise TypeError("Expected application")
    default=request_body_policy(**default)
    table=request_policy_table(routes)
    if ceiling is not None:
        default=request_policy_restrict(default,ceiling);table=request_policy_overrides(table,ceiling=ceiling)
    async def middleware(scope,receive,send):
        if scope.get("type")!="http":return await app(scope,receive,send)
        policy=table.get((scope.get("method"),scope.get("path")),default)
        return await StrictRequestSizeLimit(app,**policy)(scope,receive,send)
    return middleware


def request_policy_install(app,routes,*,default,ceiling=None):
    table=request_policy_table(routes);default=request_body_policy(**default)
    if ceiling is not None:
        default=request_policy_restrict(default,ceiling);table=request_policy_overrides(table,ceiling=ceiling)
    app.add_middleware(request_policy_middleware,routes=table,default=default)
    return table
