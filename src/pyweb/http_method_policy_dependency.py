from fastapi import Request,HTTPException

def require_methods(*methods):
    allowed=tuple(sorted(set(methods)))
    if not allowed or any(m not in {"GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS"} for m in allowed):raise ValueError("Invalid HTTP methods")
    async def dependency(request:Request):
        if request.method not in allowed:raise HTTPException(405,"Method not allowed",headers={"Allow":", ".join(allowed)})
        return request.method
    return dependency
