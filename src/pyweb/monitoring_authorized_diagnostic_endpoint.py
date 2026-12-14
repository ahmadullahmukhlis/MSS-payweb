from fastapi import APIRouter,Depends,HTTPException,Response
import json
def diagnostics_router(auth,collect,authorize,*,max_bytes=65536):
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576 or not callable(collect) or not callable(authorize):raise ValueError("Invalid diagnostics")
    router=APIRouter(prefix="/operations",include_in_schema=False)
    @router.get("/diagnostics")
    def snapshot(user=Depends(auth.current_user)):
        if authorize(user) is not True:raise HTTPException(403,"Forbidden")
        try:
            raw=json.dumps(collect(),allow_nan=False,separators=(",",":")).encode()
            if len(raw)>max_bytes:raise ValueError("Snapshot too large")
        except Exception:raise HTTPException(503,"Diagnostics unavailable") from None
        return Response(raw,media_type="application/json",headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})
    return router
