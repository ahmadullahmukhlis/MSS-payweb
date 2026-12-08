from fastapi import Request,HTTPException

def require_media_types(*types):
    allowed=frozenset(t.lower().strip() for t in types)
    if not allowed or any("/" not in t or ";" in t or "*" in t for t in allowed):raise ValueError("Explicit media types required")
    async def dependency(request:Request):
        actual=request.headers.get("content-type","").split(";",1)[0].strip().lower()
        if actual not in allowed:raise HTTPException(415,"Unsupported media type")
        return actual
    return dependency
