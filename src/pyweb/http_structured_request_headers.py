from fastapi import Request,HTTPException

def required_header(name,*,max_length=256,validate=None):
    if not isinstance(name,str) or not name.isascii() or not name or any(not(c.isalnum() or c=="-") for c in name):raise ValueError("Invalid header name")
    if type(max_length) is not int or not 1<=max_length<=8192:raise ValueError("Invalid limit")
    async def dependency(request:Request):
        values=request.headers.getlist(name)
        if len(values)!=1:raise HTTPException(400,"Missing or duplicate required header")
        value=values[0]
        if not value or len(value)>max_length or any(ord(c)<32 for c in value):raise HTTPException(400,"Invalid header")
        if validate is not None and validate(value) is not True:raise HTTPException(400,"Invalid header")
        return value
    return dependency
