from starlette.responses import PlainTextResponse
class HeaderBudget:
    def __init__(self,app,*,max_count=100,max_bytes=32768,max_field_bytes=None):
        if type(max_count) is not int or not 1<=max_count<=10000 or type(max_bytes) is not int or not 1<=max_bytes<=16777216 or (max_field_bytes is not None and (type(max_field_bytes) is not int or not 1<=max_field_bytes<=max_bytes)):raise ValueError("Invalid header budget")
        self.app,self.max_count,self.max_bytes,self.max_field_bytes=app,max_count,max_bytes,max_field_bytes
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            headers=scope.get("headers",[])
            if len(headers)>self.max_count or sum(len(k)+len(v)+4 for k,v in headers)>self.max_bytes or (self.max_field_bytes is not None and any(len(k)+len(v)+4>self.max_field_bytes for k,v in headers)):
                return await PlainTextResponse("Request headers too large",status_code=431,headers={"Cache-Control":"no-store"})(scope,receive,send)
        await self.app(scope,receive,send)

def validate_budget(max_count,max_bytes,max_field_bytes):
    if type(max_count) is not int or not 1<=max_count<=1000 or type(max_bytes) is not int or not 1<=max_bytes<=1048576 or type(max_field_bytes) is not int or not 1<=max_field_bytes<=max_bytes:
        raise ValueError("Invalid header limits")
    return max_count,max_bytes,max_field_bytes

def header_size(name,value):
    if not isinstance(name,bytes) or not isinstance(value,bytes):raise TypeError("Byte headers required")
    return len(name)+len(value)+4

def header_metrics(headers):
    sizes=[header_size(k,v) for k,v in headers]
    return {"count":len(sizes),"bytes":sum(sizes),"largest":max(sizes,default=0)}

def budget_report(headers,*,max_count=100,max_bytes=32768,max_field_bytes=8192):
    validate_budget(max_count,max_bytes,max_field_bytes)
    metrics=header_metrics(headers)
    limits={"count":max_count,"bytes":max_bytes,"largest":max_field_bytes}
    exceeded=tuple(k for k,v in metrics.items() if v>limits[k])
    return {**metrics,"exceeded":exceeded,"accepted":not exceeded}

def header_names(headers):
    return tuple(sorted({k.lower() for k,v in headers}))

def header_counts(headers):
    from collections import Counter
    return dict(Counter(k.lower() for k,v in headers))

def require_header_budget(headers,**limits):
    from fastapi import HTTPException
    report=budget_report(headers,**limits)
    if not report["accepted"]:raise HTTPException(431,"Request headers too large",headers={"Cache-Control":"no-store"})
    return report

def header_budget_dependency(**limits):
    budget_report([],**limits)
    async def check(request:BudgetRequest):
        require_header_budget(request.scope.get("headers",[]),**limits)
    return check
from starlette.requests import Request as BudgetRequest

class StrictHeaderBudget:
    def __init__(self,app,*,max_count=100,max_bytes=32768,max_field_bytes=8192):
        validate_budget(max_count,max_bytes,max_field_bytes)
        self.app=app;self.limits=dict(max_count=max_count,max_bytes=max_bytes,max_field_bytes=max_field_bytes)
    async def __call__(self,scope,receive,send):
        if scope.get("type")=="http" and not budget_report(scope.get("headers",[]),**self.limits)["accepted"]:
            return await PlainTextResponse("Request headers too large",status_code=431,headers={"Cache-Control":"no-store"})(scope,receive,send)
        return await self.app(scope,receive,send)

def install_header_budget(app,**limits):
    budget_report([],**limits)
    app.add_middleware(StrictHeaderBudget,**limits)
    return app


def header_syntax(name,value):
    import re
    if not isinstance(name,bytes) or not isinstance(value,bytes) or not re.fullmatch(rb"[!#$%&'*+.^_`|~0-9A-Za-z-]+",name) or any(c<32 and c!=9 or c==127 for c in value):raise ValueError('Invalid header syntax')
    return name.lower(),value


def header_schema_names(names):
    if not isinstance(names,(list,tuple,set,frozenset)) or len(names)>1000:raise ValueError('Invalid header names')
    return frozenset(header_syntax(v,b'')[0] for v in names)


def header_schema_parse(headers,*,required=(),singleton=(),**limits):
    from itertools import islice
    rows=tuple(islice(headers,1001))
    if len(rows)>1000 or not budget_report(rows,**limits)['accepted']:raise ValueError('Header budget exceeded')
    rows=tuple(header_syntax(k,v) for k,v in rows);counts=header_counts(rows)
    if not header_schema_names(required)<=counts.keys() or any(counts.get(k,0)>1 for k in header_schema_names(singleton)):raise ValueError('Header schema mismatch')
    return rows


def header_schema_values(headers,**options):
    result={}
    for k,v in header_schema_parse(headers,**options):result.setdefault(k,[]).append(v)
    return {k:tuple(v) for k,v in result.items()}


def header_schema_status(headers,**options):
    from itertools import islice
    rows=tuple(islice(headers,1001));limits={k:v for k,v in options.items() if k not in ('required','singleton')}
    if len(rows)>1000:return 431
    try:
        if not budget_report(rows,**limits)['accepted']:return 431
        header_schema_parse(rows,**options)
    except (ValueError,TypeError):return 400
    return None


def header_schema_dependency(**options):
    from fastapi import HTTPException
    async def check(request:BudgetRequest):
        rows=request.scope.get('headers',[]);status=header_schema_status(rows,**options)
        if status:raise HTTPException(status,'Invalid headers',headers={'Cache-Control':'no-store'})
        return header_schema_values(rows,**options)
    return check


def header_schema_middleware(app,**options):
    async def wrapped(scope,receive,send):
        if scope.get('type')=='http':
            status=header_schema_status(scope.get('headers',[]),**options)
            if status:return await PlainTextResponse('Invalid headers',status_code=status,headers={'Cache-Control':'no-store'})(scope,receive,send)
        return await app(scope,receive,send)
    return wrapped


def header_schema_public_report(headers,**options):
    from itertools import islice
    rows=tuple(islice(headers,1001));status=header_schema_status(rows,**options)
    return {'status':status,'accepted':status is None,'count':len(rows)}


def header_schema_project(headers,names,**options):
    values=header_schema_values(headers,**options);allowed=header_schema_names(names)
    return {k:v for k,v in values.items() if k in allowed}


def header_schema_factory(**options):
    header_schema_names(options.get('required',()));header_schema_names(options.get('singleton',()))
    return lambda headers:header_schema_values(headers,**options)
