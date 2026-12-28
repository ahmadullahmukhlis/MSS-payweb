import json
from copy import deepcopy
from .orm_tools import sync_call

def bounded_document(value,maximum=1048576):
    from .http_json_body_strict import validate_json_limit,validate_decoded_json
    validate_json_limit(maximum)
    validate_decoded_json(value,max_depth=64,max_nodes=100000)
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

def _append_path(result,path):
    if len(result)>=10000:raise ValueError("Path budget exceeded")
    result.append(path)

def patch_paths(patch):
    from .http_json_body_strict import validate_decoded_json
    validate_decoded_json(patch)
    result=[]
    def walk(value,path,depth):
        if depth>64 or len(result)>10000:raise ValueError("Patch budget exceeded")
        if isinstance(value,dict) and value:
            for k,v in value.items():
                if not isinstance(k,str):raise ValueError("Invalid key")
                walk(v,(*path,k),depth+1)
        else:_append_path(result,path)
    walk(patch,(),0)
    return tuple(result)

def _same_value(a,b):
    if type(a) is not type(b):return False
    if isinstance(a,list):return len(a)==len(b) and all(_same_value(x,y) for x,y in zip(a,b))
    if isinstance(a,dict):return a.keys()==b.keys() and all(_same_value(a[k],b[k]) for k in a)
    return a==b

def changed_paths(before,after):
    from .http_json_body_strict import validate_decoded_json
    validate_decoded_json(before);validate_decoded_json(after)
    result=[]
    def walk(a,b,path,depth):
        if depth>64 or len(result)>10000:raise ValueError("Change budget exceeded")
        if isinstance(a,dict) and isinstance(b,dict):
            for key in sorted(a.keys()|b.keys()):
                if key not in a or key not in b:_append_path(result,(*path,key))
                else:walk(a[key],b[key],(*path,key),depth+1)
        elif not _same_value(a,b):_append_path(result,path)
    walk(before,after,(),0)
    return tuple(result)

def authorized_merge(target,patch,actor,authorize,*,maximum=1048576):
    if actor is None or not callable(authorize):raise PermissionError("Patch denied")
    result=merge_patch(target,patch,maximum=maximum)
    paths=set(patch_paths(patch))|set(changed_paths(target,result))
    if any(sync_call(authorize,actor,path) is not True for path in sorted(paths)):raise PermissionError("Patch denied")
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

def merge_patch_dependency(*,maximum=1048576,max_messages=10000,timeout=10,max_depth=64,max_nodes=100000):
    from starlette.requests import Request
    from fastapi import HTTPException
    from .http_json_body_strict import validate_json_limit,validate_json_complexity,strict_json_value
    from .http_request_size_limit import validate_message_budget
    import math
    validate_json_limit(maximum);validate_json_complexity(max_depth,max_nodes)
    validate_message_budget(max_messages)
    if type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=120:
        raise ValueError("Invalid patch intake timeout")
    async def parse(request:Request):
        values=request.headers.getlist("content-type")
        if len(values)!=1 or not merge_patch_media_type(values[0]):
            raise HTTPException(415,"Expected merge patch",headers={"Cache-Control":"no-store"})
        return await strict_json_value(request,max_bytes=maximum,allow_suffix=True,
                                       max_messages=max_messages,timeout=timeout,
                                       max_depth=max_depth,max_nodes=max_nodes)
    return parse
