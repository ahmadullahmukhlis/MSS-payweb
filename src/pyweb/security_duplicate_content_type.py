from starlette.responses import PlainTextResponse
class UniqueContentType:
    def __init__(self,app,*,max_bytes=4096):
        if type(max_bytes) is not int or not 1<=max_bytes<=65536:raise ValueError("Invalid Content-Type budget")
        self.app,self.max_bytes=app,max_bytes
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            values=[v for k,v in scope.get("headers",[]) if k.lower()==b"content-type"]
            if len(values)>1 or any(not v.strip() or len(v)>self.max_bytes or any(c<32 and c!=9 or c==127 for c in v) for v in values):
                return await PlainTextResponse("Invalid Content-Type",status_code=400,headers={"Cache-Control":"no-store"})(scope,receive,send)
        await self.app(scope,receive,send)

def content_type_values(headers):
    return tuple(v for k,v in headers if k.lower()==b"content-type")

def parse_media_type(value):
    import re
    token=rb"[!#$%&'*+.^_`|~0-9A-Za-z-]+"
    if not isinstance(value,bytes) or not 1<=len(value)<=4096 or any(c<32 or c>126 for c in value):
        raise ValueError("Invalid Content-Type")
    parts=value.split(b";")
    media=parts[0].strip().lower()
    if not re.fullmatch(token+rb"/"+token,media):raise ValueError("Invalid media type")
    params={}
    for part in parts[1:]:
        name,sep,val=part.strip().partition(b"=");name=name.strip().lower();val=val.strip()
        if not sep or not re.fullmatch(token,name) or name in params:raise ValueError("Invalid media parameter")
        if len(val)>=2 and val[:1]==val[-1:]==b'"':val=val[1:-1]
        if not re.fullmatch(token,val):raise ValueError("Unsupported media parameter")
        params[name.decode()]=val.decode()
    return {"media":media.decode(),"parameters":params}

def unique_media_type(headers):
    values=content_type_values(headers)
    if not values:return None
    if len(values)!=1:raise ValueError("Ambiguous Content-Type")
    return parse_media_type(values[0])

def validate_allowed(allowed):
    if not isinstance(allowed,(list,tuple)) or not 1<=len(allowed)<=32:raise ValueError("Invalid media allowlist")
    rows=[]
    for value in allowed:
        if not isinstance(value,str) or "*" in value:raise ValueError("Explicit media type required")
        row=parse_media_type(value.encode("ascii"))
        if row["parameters"]:raise ValueError("Expected media type only")
        rows.append(row["media"])
    return tuple(dict.fromkeys(rows))

def media_status(headers,allowed,*,required=True):
    allowed=validate_allowed(allowed)
    if type(required) is not bool:raise ValueError("Invalid requirement")
    try:row=unique_media_type(headers)
    except ValueError:return 400
    if row is None:return 415 if required else None
    if row["media"] not in allowed:return 415
    return None

def json_media_status(headers):
    status=media_status(headers,["application/json"])
    if status:return status
    charset=unique_media_type(headers)["parameters"].get("charset","utf-8")
    return None if charset.lower()=="utf-8" else 415

def media_rejection(status):
    if status not in (400,415):raise ValueError("Invalid status")
    return PlainTextResponse("Invalid or unsupported Content-Type",status_code=status,headers={"Cache-Control":"no-store"})

class StrictContentType:
    def __init__(self,app,*,allowed,methods=("POST","PUT","PATCH"),required=True):
        self.app=app;self.allowed=validate_allowed(allowed)
        if not isinstance(methods,(list,tuple)) or not methods or any(m not in ("POST","PUT","PATCH","DELETE") for m in methods) or type(required) is not bool:raise ValueError("Invalid method policy")
        self.methods=tuple(methods);self.required=required
    async def __call__(self,scope,receive,send):
        if scope.get("type")=="http" and scope.get("method") in self.methods:
            status=media_status(scope.get("headers",[]),self.allowed,required=self.required)
            if status:return await media_rejection(status)(scope,receive,send)
        return await self.app(scope,receive,send)

def media_dependency(allowed,*,required=True):
    from fastapi import HTTPException
    allowed=validate_allowed(allowed)
    if type(required) is not bool:raise ValueError("Invalid requirement")
    async def check(request:MediaRequest):
        status=media_status(request.scope.get("headers",[]),allowed,required=required)
        if status:raise HTTPException(status,"Invalid or unsupported Content-Type",headers={"Cache-Control":"no-store"})
    return check
from starlette.requests import Request as MediaRequest

def media_report(headers,allowed,*,required=True):
    status=media_status(headers,allowed,required=required)
    return {"accepted":status is None,"status":status,"present":bool(content_type_values(headers))}
