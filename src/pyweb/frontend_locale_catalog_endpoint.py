from fastapi import APIRouter,HTTPException
from starlette.responses import JSONResponse
import json,re

def catalog_router(catalogs,*,max_bytes=262144,max_total_bytes=16777216,maximum=1000,cache_seconds=60):
    if any(type(v) is not int or v<1 for v in (max_bytes,max_total_bytes,maximum)) or maximum>10000 or type(cache_seconds) is not int or not 0<=cache_seconds<=86400:
        raise ValueError("Invalid catalog policy")
    if not isinstance(catalogs,dict) or len(catalogs)>maximum:raise ValueError("Invalid locale inventory")
    snapshots={};total=0
    for locale,values in catalogs.items():
        if not isinstance(locale,str) or not re.fullmatch(r"[A-Za-z0-9]{1,8}(?:[-_][A-Za-z0-9]{1,8}){0,7}",locale) or not isinstance(values,dict):raise ValueError("Invalid catalog")
        if any(not isinstance(k,str) or not isinstance(v,str) for k,v in values.items()):raise ValueError("Flat translation catalog required")
        encoded=json.dumps(values,ensure_ascii=False,allow_nan=False)
        size=len(encoded.encode())
        if size>max_bytes:raise ValueError("Catalog exceeds limit")
        total+=size
        if total>max_total_bytes:raise ValueError("Aggregate catalog budget exceeded")
        snapshots[locale]=json.loads(encoded)
    router=APIRouter(prefix="/frontend/locales")
    @router.get("/{locale}")
    def get(locale:str):
        if locale not in snapshots:raise HTTPException(404,"Unknown locale")
        return JSONResponse(snapshots[locale],headers={"Cache-Control":f"public, max-age={cache_seconds}","X-Content-Type-Options":"nosniff"})
    return router
