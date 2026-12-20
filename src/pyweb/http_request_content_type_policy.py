from fastapi import Request,HTTPException
import re
_TOKEN=r"[!#$%&'+.^_`|~0-9A-Za-z-]+"
_MEDIA=re.compile(_TOKEN+"/"+_TOKEN)
def require_media_types(*types):
    if not 1<=len(types)<=64 or any(not isinstance(t,str) or len(t)>256 or not _MEDIA.fullmatch(t.strip()) for t in types): raise ValueError("Explicit media types required")
    allowed=frozenset(t.lower().strip() for t in types)
    async def dependency(request:Request):
        values=request.headers.getlist("content-type")
        if len(values)!=1 or len(values[0])>4096 or any(ord(c)<32 and c!="\t" or ord(c)==127 for c in values[0]):
            raise HTTPException(415,"Unsupported media type")
        actual=values[0].split(";",1)[0].strip().lower()
        if actual not in allowed or not _MEDIA.fullmatch(actual): raise HTTPException(415,"Unsupported media type")
        return actual
    return dependency

def normalize_media_type(value):
    import re
    if not isinstance(value,str) or not re.fullmatch(r"[!#$%&'+.^_`|~0-9A-Za-z-]+/[!#$%&'+.^_`|~0-9A-Za-z-]+",value):raise ValueError("Invalid explicit media type")
    return value.lower()

def parse_content_type(value):
    import re
    if not isinstance(value,str) or not 1<=len(value)<=4096 or any(ord(c)<32 and c!="\t" or ord(c)==127 for c in value):raise ValueError("Invalid content type")
    media,sep,remaining=value.partition(";")
    media=normalize_media_type(media.strip())
    params={}
    while sep:
        match=re.fullmatch(r'\s*([!#$%&\x27*+.^_`|~0-9A-Za-z-]+)\s*=\s*("(?:[^"\\\r\n]|\\[ -~])*"|[!#$%&\x27*+.^_`|~0-9A-Za-z-]+)\s*(;?)(.*)',remaining,flags=re.DOTALL)
        if not match:raise ValueError("Invalid media parameter")
        name,raw,sep,remaining=match.groups();name=name.lower()
        if name in params or (not sep and remaining):raise ValueError("Duplicate or malformed media parameter")
        params[name]=re.sub(r"\\(.)",r"\1",raw[1:-1]) if raw.startswith('"') else raw
    return media,params

def content_type_from_request(request):
    values=request.headers.getlist("content-type")
    if len(values)!=1:raise HTTPException(415,"Exactly one Content-Type required")
    try:return parse_content_type(values[0])
    except ValueError:raise HTTPException(415,"Invalid Content-Type") from None

def is_json_media_type(media):
    media=normalize_media_type(media)
    return media=="application/json" or (media.startswith("application/") and media.endswith("+json"))

def require_strict_media_types(*types):
    allowed=frozenset(normalize_media_type(t) for t in types)
    if not allowed:raise ValueError("Expected media types")
    async def dependency(request:Request):
        media,params=content_type_from_request(request)
        if media not in allowed:raise HTTPException(415,"Unsupported media type")
        return media
    return dependency

def require_json_media(*,allow_suffix=False):
    if type(allow_suffix) is not bool:raise ValueError("Invalid JSON policy")
    async def dependency(request:Request):
        media,params=content_type_from_request(request)
        if media!="application/json" and not (allow_suffix and is_json_media_type(media)):raise HTTPException(415,"JSON required")
        if params.get("charset","utf-8").lower()!="utf-8":raise HTTPException(415,"UTF-8 required")
        return media
    return dependency

def require_charset(*charsets):
    allowed=frozenset(c.lower() for c in charsets)
    if not allowed:raise ValueError("Expected character sets")
    async def dependency(request:Request):
        _,params=content_type_from_request(request)
        charset=params.get("charset","").lower()
        if charset not in allowed:raise HTTPException(415,"Unsupported charset")
        return charset
    return dependency

def require_form_media():
    return require_strict_media_types("application/x-www-form-urlencoded")

def require_multipart_boundary():
    import re
    async def dependency(request:Request):
        media,params=content_type_from_request(request)
        boundary=params.get("boundary","")
        if media!="multipart/form-data" or not re.fullmatch(r"[0-9A-Za-z'()+_,./:=? -]{1,70}",boundary) or boundary.endswith(" "):raise HTTPException(415,"Invalid multipart boundary")
        return boundary
    return dependency

def require_parameter_policy(*,required=(),allowed=()):
    required=frozenset(n.lower() for n in required);allowed=frozenset(n.lower() for n in allowed)
    if not required<=allowed:raise ValueError("Required parameters must be allowed")
    async def dependency(request:Request):
        media,params=content_type_from_request(request)
        if not required<=params.keys() or not params.keys()<=allowed:raise HTTPException(415,"Unsupported media parameters")
        return params
    return dependency
