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
