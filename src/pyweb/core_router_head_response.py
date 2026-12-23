from fastapi import Request
from starlette.responses import Response

def register_head(router,path,metadata,*,name,dependencies=None):
    if not callable(metadata):raise TypeError("Metadata callback required")
    async def endpoint(request:Request):
        result=metadata(request)
        from inspect import isawaitable
        if isawaitable(result):result=await result
        size=result["size"]
        if type(size) is not int or size<0:raise ValueError("Invalid representation size")
        return Response(status_code=200,headers={"Content-Length":str(size)},media_type=result.get("media_type","application/octet-stream"))
    router.add_api_route(path,endpoint,methods=["HEAD"],name=name,dependencies=dependencies or [])
    return router

def head_media_type(value):
    import re
    if not isinstance(value,str) or len(value)>128 or not re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+",value): raise ValueError("Invalid media type")
    return value

def head_metadata(metadata):
    import re
    if not isinstance(metadata,dict) or not metadata.keys()<={"size","media_type","etag","last_modified","cache_control"} or type(metadata.get("size")) is not int or metadata["size"]<0: raise ValueError("Invalid metadata")
    result={"size":metadata["size"],"media_type":head_media_type(metadata.get("media_type","application/octet-stream"))}
    for key in ("etag","last_modified","cache_control"):
        if key in metadata:
            v=metadata[key]
            if not isinstance(v,str) or not 1<=len(v)<=1024 or any(ord(c)<32 or ord(c)>126 for c in v): raise ValueError("Invalid header")
            result[key]=v
    if "etag" in result and not re.fullmatch(r'(?:W/)?"[!#-~]*"',result["etag"]): raise ValueError("Invalid ETag")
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
    if tag is None: return False
    import re
    # Delimiters inside quoted opaque tags are part of the tag.
    pattern=r'(?:W/)?"[!#-~]*"'
    matches=re.findall(pattern,condition)
    if not matches or not re.fullmatch(r"\s*"+pattern+r"(?:\s*,\s*"+pattern+r")*\s*",condition): raise ValueError("Invalid ETag condition")
    return any(v.removeprefix("W/")==tag.removeprefix("W/") for v in matches)

def head_conditional_response(metadata,if_none_match=None):
    headers=head_headers(metadata)
    if head_etag_match(metadata,if_none_match):
        headers.pop("Content-Length");return Response(status_code=304,headers=headers)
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
    from inspect import isawaitable
    if not callable(metadata): raise TypeError("Expected metadata callback")
    async def endpoint(request:Request):
        row=metadata(request)
        if isawaitable(row): row=await row
        return head_conditional_response(row,request.headers.get("if-none-match"))
    router.add_api_route(path,endpoint,methods=["HEAD"],name=name,dependencies=dependencies or [])
    return router

def head_not_found_response():
    return Response(status_code=404,headers={"Cache-Control":"no-store"})
