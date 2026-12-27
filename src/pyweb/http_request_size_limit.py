from starlette.responses import JSONResponse

class RequestSizeLimit:
    def __init__(self,app,*,max_bytes=1048576,max_chunks=4096,timeout=30):
        if not callable(app) or type(max_chunks) is not int or not 1<=max_chunks<=65536:
            raise ValueError("Invalid request size policy")
        self.app,self.max_bytes,self.max_chunks=app,validate_body_budget(max_bytes),max_chunks
        self.timeout=validate_intake_timeout(timeout)

    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":
            return await self.app(scope,receive,send)
        await admit_body(self.app,scope,receive,send,max_bytes=self.max_bytes,
                         max_messages=self.max_chunks,timeout=self.timeout)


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

async def collect_body(receive,*,max_bytes,max_messages=10000,expected_length=None):
    validate_body_budget(max_bytes)
    if type(max_messages) is not int or not 1<=max_messages<=100000:raise ValueError("Invalid message budget")
    if expected_length is not None and (type(expected_length) is not int or not 0<=expected_length<=max_bytes):raise ValueError("Invalid expected length")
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
        if expected_length is not None and len(body)+len(chunk)>expected_length:raise ValueError("Content-Length mismatch")
        body.extend(chunk)
        if not message.get("more_body",False):
            if expected_length is not None and len(body)!=expected_length:
                raise ValueError("Content-Length mismatch")
            return bytes(body)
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
    body=await collect_body(receive,max_bytes=max_bytes,max_messages=max_messages,expected_length=declared)
    if body is not None and declared is not None and len(body)!=declared:
        raise ValueError("Content-Length mismatch")
    return body

def validate_intake_timeout(timeout):
    import math
    if type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=300:
        raise ValueError("Invalid request intake timeout")
    return timeout


async def admit_body(app,scope,receive,send,*,max_bytes,max_messages,timeout):
    import asyncio
    private={"Cache-Control":"no-store"}
    timer=asyncio.timeout(validate_intake_timeout(timeout))
    try:
        async with timer:
            body=await read_checked_body(scope,receive,max_bytes=max_bytes,max_messages=max_messages)
        if timer.expired():
            raise TimeoutError("Request body intake timed out")
    except TimeoutError:
        if not timer.expired():
            raise
        return await JSONResponse({"detail":"Request body intake timed out"},status_code=408,headers=private)(scope,receive,send)
    except OverflowError:
        return await JSONResponse({"detail":"Request body too large"},status_code=413,headers=private)(scope,receive,send)
    except ValueError:
        return await JSONResponse({"detail":"Invalid request body"},status_code=400,headers=private)(scope,receive,send)
    if body is not None:
        return await app(scope,replay_body(body,receive),send)


class StrictRequestSizeLimit(RequestSizeLimit):
    def __init__(self,app,*,max_bytes=1048576,max_messages=10000,timeout=30):
        super().__init__(app,max_bytes=max_bytes,timeout=timeout)
        self.max_messages=validate_message_budget(max_messages)

    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":return await self.app(scope,receive,send)
        return await admit_body(self.app,scope,receive,send,max_bytes=self.max_bytes,
                                max_messages=self.max_messages,timeout=self.timeout)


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


def request_policy_middleware(app,routes,*,default,ceiling=None,timeout=30):
    if not callable(app):raise TypeError("Expected application")
    timeout=validate_intake_timeout(timeout)
    default=request_body_policy(**default)
    table=request_policy_table(routes)
    if ceiling is not None:
        default=request_policy_restrict(default,ceiling);table=request_policy_overrides(table,ceiling=ceiling)
    async def middleware(scope,receive,send):
        if scope.get("type")!="http":return await app(scope,receive,send)
        policy=table.get((scope.get("method"),scope.get("path")),default)
        return await StrictRequestSizeLimit(app,timeout=timeout,**policy)(scope,receive,send)
    return middleware


def request_policy_install(app,routes,*,default,ceiling=None,timeout=30):
    table=request_policy_table(routes);default=request_body_policy(**default)
    if ceiling is not None:
        default=request_policy_restrict(default,ceiling);table=request_policy_overrides(table,ceiling=ceiling)
    app.add_middleware(request_policy_middleware,routes=table,default=default,timeout=validate_intake_timeout(timeout))
    return table
