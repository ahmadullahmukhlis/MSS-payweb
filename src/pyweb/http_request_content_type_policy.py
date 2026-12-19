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
