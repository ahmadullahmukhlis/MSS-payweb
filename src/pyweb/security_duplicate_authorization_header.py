from starlette.responses import PlainTextResponse
class UniqueAuthorization:
    def __init__(self,app,*,max_bytes=8192):
        if type(max_bytes) is not int or not 1<=max_bytes<=65536:raise ValueError("Invalid authorization budget")
        self.app,self.max_bytes=app,max_bytes
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            values=[v for k,v in scope.get("headers",[]) if k.lower()==b"authorization"]
            if len(values)>1 or any(not v.strip() or b"," in v or len(v)>self.max_bytes or any(c<32 or c==127 for c in v) for v in values):
                return await PlainTextResponse("Invalid authorization header",status_code=400,headers={"Cache-Control":"no-store"})(scope,receive,send)
        await self.app(scope,receive,send)

def authorization_values(headers):
    return tuple(v for k,v in headers if k.lower()==b"authorization")

def unique_authorization(headers,*,max_bytes=8192):
    if type(max_bytes) is not int or not 1<=max_bytes<=65536:raise ValueError("Invalid header budget")
    values=authorization_values(headers)
    if not values:return None
    if len(values)!=1 or not 1<=len(values[0])<=max_bytes or any(c<32 or c>126 for c in values[0]) or b"," in values[0]:
        raise ValueError("Invalid authorization header")
    return values[0]

def parse_bearer(value):
    import re
    if not isinstance(value,bytes) or not re.fullmatch(rb"[Bb][Ee][Aa][Rr][Ee][Rr] +[A-Za-z0-9._~+/-]+=*",value):
        raise ValueError("Invalid bearer credential")
    return value.split()[-1].decode("ascii")

def bearer_token(headers,**limits):
    value=unique_authorization(headers,**limits)
    return None if value is None else parse_bearer(value)

def require_bearer(headers,**limits):
    token=bearer_token(headers,**limits)
    if token is None:raise ValueError("Bearer credential required")
    return token

def bearer_report(headers,**limits):
    values=authorization_values(headers)
    try:token=bearer_token(headers,**limits)
    except ValueError:return {"present":bool(values),"valid":False}
    return {"present":token is not None,"valid":token is not None}

def bearer_status(headers,*,required=False,**limits):
    if type(required) is not bool:raise ValueError("Invalid requirement")
    try:token=bearer_token(headers,**limits)
    except ValueError:return 400
    return 401 if required and token is None else None

def bearer_rejection(status):
    if status not in (400,401):raise ValueError("Invalid status")
    headers={"Cache-Control":"no-store"}
    if status==401:headers["WWW-Authenticate"]="Bearer"
    return PlainTextResponse("Invalid or missing authorization",status_code=status,headers=headers)

class StrictBearerHeader:
    def __init__(self,app,*,required=False,max_bytes=8192):
        unique_authorization([],max_bytes=max_bytes)
        if type(required) is not bool:raise ValueError("Invalid requirement")
        self.app,self.required,self.max_bytes=app,required,max_bytes
    async def __call__(self,scope,receive,send):
        if scope.get("type")=="http":
            status=bearer_status(scope.get("headers",[]),required=self.required,max_bytes=self.max_bytes)
            if status:return await bearer_rejection(status)(scope,receive,send)
        return await self.app(scope,receive,send)

def install_bearer_header(app,*,required=False,max_bytes=8192):
    unique_authorization([],max_bytes=max_bytes)
    if type(required) is not bool:raise ValueError("Invalid requirement")
    app.add_middleware(StrictBearerHeader,required=required,max_bytes=max_bytes)
    return app
