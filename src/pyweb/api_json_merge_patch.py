import json
from copy import deepcopy
from .orm_tools import sync_call

def bounded_document(value,maximum=1048576):
    if type(maximum) is not int or not 1<=maximum<=16777216:raise ValueError("Invalid document budget")
    raw=json.dumps(value,allow_nan=False,separators=(",",":")).encode()
    if len(raw)>maximum:raise ValueError("Document exceeds budget")
    return json.loads(raw)

def merge_patch(target,patch,*,maximum=1048576):
    target=bounded_document(target,maximum)
    patch=bounded_document(patch,maximum)
    def apply(current,value,depth):
        if depth>64:raise ValueError("Patch nesting exceeded")
        if not isinstance(value,dict):return deepcopy(value)
        result=dict(current) if isinstance(current,dict) else {}
        for k,v in value.items():
            if v is None:result.pop(k,None)
            else:result[k]=apply(result.get(k),v,depth+1)
        return result
    return bounded_document(apply(target,patch,0),maximum)

def patch_paths(patch):
    result=[]
    def walk(value,path,depth):
        if depth>64 or len(result)>10000:raise ValueError("Patch budget exceeded")
        if isinstance(value,dict) and value:
            for k,v in value.items():
                if not isinstance(k,str):raise ValueError("Invalid key")
                walk(v,(*path,k),depth+1)
        else:result.append(path)
    walk(patch,(),0)
    return tuple(result)

def changed_paths(before,after):
    result=[]
    def walk(a,b,path,depth):
        if depth>64 or len(result)>10000:raise ValueError("Change budget exceeded")
        if isinstance(a,dict) and isinstance(b,dict):
            for key in sorted(a.keys()|b.keys()):
                if key not in a or key not in b:result.append((*path,key))
                else:walk(a[key],b[key],(*path,key),depth+1)
        elif type(a) is not type(b) or a!=b:result.append(path)
    walk(before,after,(),0)
    return tuple(result)

def authorized_merge(target,patch,actor,authorize,*,maximum=1048576):
    if actor is None:raise PermissionError("Patch denied")
    result=merge_patch(target,patch,maximum=maximum)
    paths=set(patch_paths(patch))|set(changed_paths(target,result))
    if any(sync_call(authorize,actor,path) is not True for path in paths):raise PermissionError("Patch denied")
    return result

def merge_patch_media_type(value):
    return isinstance(value,str) and value.split(";",1)[0].strip().lower()=="application/merge-patch+json"

def merge_patch_response(target,patch,*,maximum=1048576):
    from starlette.responses import JSONResponse
    return JSONResponse(merge_patch(target,patch,maximum=maximum),headers={"Cache-Control":"no-store"})

def merge_patch_preview(target,patch,*,maximum=1048576):
    result=merge_patch(target,patch,maximum=maximum)
    return {"paths":changed_paths(target,result),"result":result}

def merge_patch_digest(patch,*,maximum=1048576):
    import hashlib
    value=bounded_document(patch,maximum)
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def merge_patch_dependency(*,maximum=1048576):
    from starlette.requests import Request
    from fastapi import HTTPException
    from .http_request_size_limit import read_checked_body
    from .storage_atomic_json_document import _pairs,_constant,_float
    async def parse(request:Request):
        if not merge_patch_media_type(request.headers.get("content-type")):raise HTTPException(415,"Expected merge patch")
        try:
            raw=await read_checked_body(request.scope,request.receive,max_bytes=maximum)
            if raw is None:raise ValueError("Disconnected")
            return bounded_document(json.loads(raw,object_pairs_hook=_pairs,parse_constant=_constant,parse_float=_float),maximum)
        except OverflowError:raise HTTPException(413,"Patch exceeds budget") from None
        except ValueError:raise HTTPException(400,"Invalid patch") from None
    return parse
