from fastapi import APIRouter,HTTPException
from starlette.responses import JSONResponse
import json

def catalog_router(catalogs,*,max_bytes=262144):
    if type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid size limit")
    snapshots={}
    for locale,values in catalogs.items():
        if not isinstance(locale,str) or not locale or not isinstance(values,dict):raise ValueError("Invalid catalog")
        if any(not isinstance(k,str) or not isinstance(v,str) for k,v in values.items()):raise ValueError("Flat translation catalog required")
        encoded=json.dumps(values,ensure_ascii=False,allow_nan=False)
        if len(encoded.encode())>max_bytes:raise ValueError("Catalog exceeds limit")
        snapshots[locale]=json.loads(encoded)
    router=APIRouter(prefix="/frontend/locales")
    @router.get("/{locale}")
    def get(locale:str):
        if locale not in snapshots:raise HTTPException(404,"Unknown locale")
        return JSONResponse(snapshots[locale],headers={"Cache-Control":"public, max-age=60","X-Content-Type-Options":"nosniff"})
    return router
