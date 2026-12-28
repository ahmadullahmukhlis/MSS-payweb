from fastapi import Request,HTTPException
from starlette.responses import Response
from starlette.concurrency import run_in_threadpool
from inspect import isawaitable,iscoroutinefunction
from datetime import timezone
from email.utils import parsedate_to_datetime,format_datetime

async def _load_metadata(callback,request):
    if iscoroutinefunction(callback):return await callback(request)
    result=await run_in_threadpool(callback,request)
    return await result if isawaitable(result) else result

def _date(value):
    if not isinstance(value,str) or not 1<=len(value)<=128 or any(ord(c)<32 or ord(c)>126 for c in value):return None
    try:
        parsed=parsedate_to_datetime(value)
        if parsed.tzinfo is None:return None
        return parsed.astimezone(timezone.utc).replace(microsecond=0)
    except (ValueError,TypeError,OverflowError):return None

def _metadata_error():
    return HTTPException(500,"Representation metadata unavailable",headers={"Cache-Control":"no-store"})

def register_head(router,path,metadata,*,name,dependencies=None):
    if not callable(metadata):raise TypeError("Metadata callback required")
    async def endpoint(request:Request):
        result=await _load_metadata(metadata,request)
        try:return head_response(result)
        except (ValueError,TypeError):raise _metadata_error() from None
    router.add_api_route(path,endpoint,methods=["HEAD"],name=name,dependencies=dependencies or [])
    return router

def head_media_type(value):
    import re
    if not isinstance(value,str) or len(value)>128 or not re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+",value): raise ValueError("Invalid media type")
    return value

def head_metadata(metadata):
    import re
    if not isinstance(metadata,dict) or not metadata.keys()<={"size","media_type","etag","last_modified","cache_control"} or type(metadata.get("size")) is not int or not 0<=metadata["size"]<=2**63-1: raise ValueError("Invalid metadata")
    result={"size":metadata["size"],"media_type":head_media_type(metadata.get("media_type","application/octet-stream"))}
    for key in ("etag","last_modified","cache_control"):
        if key in metadata:
            v=metadata[key]
            if not isinstance(v,str) or not 1<=len(v)<=1024 or any(ord(c)<32 or ord(c)>126 for c in v): raise ValueError("Invalid header")
            result[key]=v
    if "etag" in result and not re.fullmatch(r'(?:W/)?"[!#-~]*"',result["etag"]):raise ValueError("Invalid ETag")
    if "last_modified" in result:
        parsed=_date(result["last_modified"])
        if parsed is None:raise ValueError("Invalid Last-Modified")
        result["last_modified"]=format_datetime(parsed,usegmt=True)
    return result

def head_headers(metadata):
    row=head_metadata(metadata);headers={"Content-Length":str(row["size"]),"Content-Type":row["media_type"]}
    for key,header in (("etag","ETag"),("last_modified","Last-Modified"),("cache_control","Cache-Control")):
        if key in row: headers[header]=row[key]
    return headers

def head_response(metadata):
    return Response(status_code=200,headers=head_headers(metadata))

def head_etag_match(metadata,condition):
    tag=head_metadata(metadata).get("etag")
    if condition is None: return False
    if not isinstance(condition,str) or len(condition)>4096: raise ValueError("Invalid ETag condition")
    if condition.strip()=="*": return True
    import re
    # Delimiters inside quoted opaque tags are part of the tag.
    pattern=r'(?:W/)?"[!#-~]*"'
    matches=re.findall(pattern,condition)
    if not matches or not re.fullmatch(r"\s*"+pattern+r"(?:\s*,\s*"+pattern+r")*\s*",condition): raise ValueError("Invalid ETag condition")
    return tag is not None and any(v.removeprefix("W/")==tag.removeprefix("W/") for v in matches)

def head_conditional_response(metadata,if_none_match=None,*,if_modified_since=None):
    row=head_metadata(metadata)
    headers=head_headers(row)
    if if_none_match is not None:
        unchanged=head_etag_match(row,if_none_match)
    else:
        since=_date(if_modified_since)
        modified=_date(row.get("last_modified"))
        unchanged=since is not None and modified is not None and modified<=since
    if unchanged:
        headers.pop("Content-Length")
        return Response(status_code=304,headers=headers)
    return Response(status_code=200,headers=headers)

def head_file_metadata(path,*,media_type='application/octet-stream'):
    from pathlib import Path
    from email.utils import formatdate
    p=Path(path)
    if not p.is_file(): raise FileNotFoundError(p)
    st=p.stat()
    return head_metadata({"size":st.st_size,"media_type":media_type,"last_modified":formatdate(st.st_mtime,usegmt=True),"etag":f'W/"{st.st_size:x}-{st.st_mtime_ns:x}"'})

def head_bytes_metadata(data,*,media_type='application/octet-stream'):
    import hashlib
    if not isinstance(data,bytes): raise TypeError("Expected bytes")
    return head_metadata({"size":len(data),"media_type":media_type,"etag":'"'+hashlib.sha256(data).hexdigest()+'"'})

def register_conditional_head(router,path,metadata,*,name,dependencies=None):
    if not callable(metadata):raise TypeError("Expected metadata callback")
    async def endpoint(request:Request):
        row=await _load_metadata(metadata,request)
        try:row=head_metadata(row)
        except (ValueError,TypeError):raise _metadata_error() from None
        conditions=request.headers.getlist("if-none-match")
        try:return head_conditional_response(row,",".join(conditions) if conditions else None,if_modified_since=request.headers.get("if-modified-since"))
        except ValueError:raise HTTPException(400,"Invalid conditional request",headers={"Cache-Control":"no-store"}) from None
    router.add_api_route(path,endpoint,methods=["HEAD"],name=name,dependencies=dependencies or [])
    return router

def head_not_found_response():
    return Response(status_code=404,headers={"Cache-Control":"no-store"})
