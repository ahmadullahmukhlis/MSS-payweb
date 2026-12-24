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


def query_key_policy(allowed,*,required=(),repeatable=()):
    if any(not isinstance(v,(tuple,list,set,frozenset)) or len(v)>1000 or any(not isinstance(k,str) or not k for k in v) for v in (allowed,required,repeatable)):raise ValueError('Invalid query schema')
    a,b,c=map(frozenset,(allowed,required,repeatable))
    if not b|c<=a:raise ValueError('Unknown schema field')
    return a,b,c


def query_schema_parse(query,allowed,*,required=(),repeatable=(),**limits):
    a,b,c=query_key_policy(allowed,required=required,repeatable=repeatable);pairs=parse_query(query,**limits);counts=query_counts(pairs)
    if not counts.keys()<=a or not b<=counts.keys() or any(n>1 and k not in c for k,n in counts.items()):raise ValueError('Query schema mismatch')
    return pairs


def query_schema_values(query,allowed,*,required=(),repeatable=(),**limits):
    pairs=query_schema_parse(query,allowed,required=required,repeatable=repeatable,**limits);result={}
    for k,v in pairs:
        if k in repeatable:result.setdefault(k,[]).append(v)
        else:result[k]=v
    return result


def query_schema_status(query,allowed,**options):
    if len(query)>options.get('max_bytes',8192):return 414
    try:query_schema_parse(query,allowed,**options)
    except (ValueError,UnicodeError):return 400
    return None


def query_schema_report(query,allowed,**options):
    status=query_schema_status(query,allowed,**options)
    return {**query_metrics(query),'status':status,'accepted':status is None}


def _schema_config(allowed,options):
    options=dict(options)
    a,b,c=query_key_policy(allowed,required=options.pop("required",()),repeatable=options.pop("repeatable",()))
    defaults={"max_bytes":8192,"max_fields":100,"max_key_bytes":256,"max_value_bytes":4096}
    if not options.keys()<=defaults.keys():raise ValueError("Unknown query limit")
    limits={**defaults,**options}
    validate_query_budget(**limits)
    return a,b,c,limits


def query_schema_dependency(allowed,**options):
    from fastapi import Request,HTTPException
    a,b,c,limits=_schema_config(allowed,options)
    async def check(request:Request):
        raw=request.scope.get("query_string",b"")
        if len(raw)>limits["max_bytes"]:
            raise HTTPException(414,"Invalid query",headers={"Cache-Control":"no-store"})
        try:return query_schema_values(raw,a,required=b,repeatable=c,**limits)
        except ValueError:raise HTTPException(400,"Invalid query",headers={"Cache-Control":"no-store"}) from None
    return check


def query_schema_middleware(app,allowed,**options):
    a,b,c,limits=_schema_config(allowed,options)
    async def wrapped(scope,receive,send):
        if scope.get("type")=="http":
            status=query_schema_status(scope.get("query_string",b""),a,required=b,repeatable=c,**limits)
            if status:return await PlainTextResponse("Invalid query",status_code=status,headers={"Cache-Control":"no-store"})(scope,receive,send)
        return await app(scope,receive,send)
    return wrapped


def query_schema_transform(query,allowed,transforms,**options):
    from .orm_tools import sync_call
    values=query_schema_values(query,allowed,**options)
    if not isinstance(transforms,dict) or not transforms.keys()<=set(allowed) or any(not callable(v) for v in transforms.values()):raise ValueError('Invalid transforms')
    return {k:sync_call(transforms[k],v) if k in transforms else v for k,v in values.items()}


def query_schema_restrict(allowed,requested,*,required=()):
    a,b,_=query_key_policy(allowed,required=required)
    if not isinstance(requested,(list,tuple)) or not b<=set(requested)<=a:raise ValueError('Invalid restriction')
    return tuple(dict.fromkeys(requested))


def query_schema_factory(allowed,**options):
    a,b,c,limits=_schema_config(allowed,options)
    return lambda query:query_schema_values(query,a,required=b,repeatable=c,**limits)
