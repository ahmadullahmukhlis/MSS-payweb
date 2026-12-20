from starlette.responses import PlainTextResponse
class QueryBudget:
    def __init__(self,app,*,max_bytes=8192,max_fields=100,max_field_bytes=None):
        if type(max_bytes) is not int or not 1<=max_bytes<=1048576 or type(max_fields) is not int or not 1<=max_fields<=10000 or (max_field_bytes is not None and (type(max_field_bytes) is not int or not 1<=max_field_bytes<=max_bytes)):raise ValueError("Invalid query budget")
        self.app,self.max_bytes,self.max_fields,self.max_field_bytes=app,max_bytes,max_fields,max_field_bytes
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            query=scope.get("query_string",b"")
            async def reject(status,message):
                await PlainTextResponse(message,status_code=status,headers={"Cache-Control":"no-store"})(scope,receive,send)
            if len(query)>self.max_bytes:return await reject(414,"Request URI too long")
            if query and query.count(b"&")+1>self.max_fields:return await reject(400,"Too many query fields")
            if self.max_field_bytes is not None and any(len(field)>self.max_field_bytes for field in query.split(b"&")):return await reject(414,"Query field too long")
        await self.app(scope,receive,send)

def validate_query_budget(max_bytes,max_fields,max_key_bytes,max_value_bytes):
    if any(type(v) is not int or v<1 for v in (max_bytes,max_fields,max_key_bytes,max_value_bytes)) or max_bytes>1048576 or max_fields>10000 or max_key_bytes>max_bytes or max_value_bytes>max_bytes:
        raise ValueError("Invalid query limits")
    return max_bytes,max_fields,max_key_bytes,max_value_bytes

def query_metrics(query):
    if not isinstance(query,bytes):raise TypeError("Byte query required")
    return {"bytes":len(query),"fields":query.count(b"&")+1 if query else 0}

def parse_query(query,*,max_bytes=8192,max_fields=100,max_key_bytes=256,max_value_bytes=4096):
    import re
    from urllib.parse import parse_qsl
    validate_query_budget(max_bytes,max_fields,max_key_bytes,max_value_bytes)
    metrics=query_metrics(query)
    if metrics["bytes"]>max_bytes or metrics["fields"]>max_fields:raise ValueError("Query budget exceeded")
    if re.search(rb"%(?![0-9A-Fa-f]{2})",query):raise ValueError("Malformed escape")
    pairs=parse_qsl(query.decode("ascii"),keep_blank_values=True,strict_parsing=True,encoding="utf-8",errors="strict",max_num_fields=max_fields)
    if any(not k or len(k.encode())>max_key_bytes or len(v.encode())>max_value_bytes or any(ord(c)<32 or ord(c)==127 for c in k+v) for k,v in pairs):
        raise ValueError("Invalid query field")
    return tuple(pairs)

def query_counts(pairs):
    from collections import Counter
    return dict(Counter(k for k,v in pairs))

def duplicate_query_keys(pairs):
    return tuple(sorted(k for k,n in query_counts(pairs).items() if n>1))

def require_unique_query(query,**limits):
    pairs=parse_query(query,**limits)
    if duplicate_query_keys(pairs):raise ValueError("Ambiguous query fields")
    return dict(pairs)

def query_status(query,*,unique=False,max_bytes=8192,max_fields=100,max_key_bytes=256,max_value_bytes=4096):
    validate_query_budget(max_bytes,max_fields,max_key_bytes,max_value_bytes)
    if type(unique) is not bool:raise ValueError("Invalid uniqueness policy")
    if query_metrics(query)["bytes"]>max_bytes:return 414
    try:
        fn=require_unique_query if unique else parse_query
        fn(query,max_bytes=max_bytes,max_fields=max_fields,max_key_bytes=max_key_bytes,max_value_bytes=max_value_bytes)
    except ValueError:return 400
    return None

def query_report(query,**options):
    status=query_status(query,**options)
    return {**query_metrics(query),"accepted":status is None,"status":status}

class StrictQueryBudget:
    def __init__(self,app,**options):
        query_status(b"",**options)
        self.app,self.options=app,options
    async def __call__(self,scope,receive,send):
        if scope.get("type")=="http":
            status=query_status(scope.get("query_string",b""),**self.options)
            if status:return await PlainTextResponse("Invalid or oversized query",status_code=status,headers={"Cache-Control":"no-store"})(scope,receive,send)
        return await self.app(scope,receive,send)

def install_query_budget(app,**options):
    query_status(b"",**options)
    app.add_middleware(StrictQueryBudget,**options)
    return app
