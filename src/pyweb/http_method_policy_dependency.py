from fastapi import Request,HTTPException
_METHODS=frozenset({"GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS"})
def require_methods(*methods,head_with_get=False):
    if type(head_with_get) is not bool or not 1<=len(methods)<=64 or any(not isinstance(m,str) or m not in _METHODS for m in methods):raise ValueError("Invalid HTTP methods")
    allowed=set(methods)
    if head_with_get and "GET" in allowed:allowed.add("HEAD")
    header=", ".join(sorted(allowed))
    async def dependency(request:Request):
        if request.method not in allowed:raise HTTPException(405,"Method not allowed",headers={"Allow":header})
        return request.method
    return dependency
