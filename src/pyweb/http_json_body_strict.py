import json
from fastapi import Request,HTTPException

async def strict_json(request:Request,*,max_bytes=65536):
    if type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid limit")
    if request.headers.get("content-type","").split(";")[0].strip().lower()!="application/json":raise HTTPException(415)
    body=bytearray()
    async for chunk in request.stream():
        if len(body)+len(chunk)>max_bytes:raise HTTPException(413)
        body.extend(chunk)
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:raise ValueError("Duplicate key")
            result[key]=value
        return result
    def invalid(value):raise ValueError("Invalid number")
    try:return json.loads(body.decode("utf-8"),object_pairs_hook=pairs,parse_constant=invalid)
    except (ValueError,UnicodeError,RecursionError):raise HTTPException(400,"Invalid JSON") from None
