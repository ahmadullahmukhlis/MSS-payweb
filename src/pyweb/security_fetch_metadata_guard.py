from fastapi import Request,HTTPException

def metadata_guard(*,require_header=False,allow_same_site=True,allow_none=True):
    if any(type(v) is not bool for v in (require_header,allow_same_site,allow_none)):raise ValueError("Invalid metadata policy")
    allowed={"same-origin"}
    if allow_same_site:allowed.add("same-site")
    if allow_none:allowed.add("none")
    async def check(request:Request):
        if request.method in ("GET","HEAD","OPTIONS"):return
        sites=request.headers.getlist("sec-fetch-site")
        if not sites and not require_header:return
        if len(sites)!=1 or sites[0] not in allowed:raise HTTPException(403,"Cross-site mutation denied")
    return check

fetch_metadata_guard=metadata_guard()
