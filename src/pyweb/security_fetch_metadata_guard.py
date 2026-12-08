from fastapi import Request,HTTPException

async def fetch_metadata_guard(request:Request):
    if request.method in ("GET","HEAD","OPTIONS"):return
    sites=request.headers.getlist("sec-fetch-site")
    if not sites:return
    if len(sites)!=1 or sites[0] not in ("same-origin","same-site","none"):
        raise HTTPException(403,"Cross-site mutation denied")
