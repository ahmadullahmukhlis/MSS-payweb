"""Session-bound versioned review and atomic flash consumption."""
import hashlib,hmac,json,re
from sqlalchemy import select
from fastapi import APIRouter,HTTPException,Request
from starlette.concurrency import run_in_threadpool
from .fortify import AccountRoute
from .http_json_body_strict import strict_json_object
from .session_flash import FlashEntry
from .session_flash_transactions import ConditionalFlash

class ReviewedFlash(ConditionalFlash):
    def _review(self,session,sid,names):
        keys={name:self._key(sid,name) for name in names}
        rows={row.key:row for row in session.scalars(select(FlashEntry).where(
            FlashEntry.session_id==sid,FlashEntry.key.in_(keys.values())))}
        self._read_budget(row.value for row in rows.values())
        selected=[(name,rows[key]) for name,key in keys.items() if key in rows]
        data={name:self._decode_value(row.value) for name,row in selected}
        # Include absent keys, selection order, session binding and exact
        # stored values; decoded null is distinct from missing.
        snapshot=[sid,[(name,rows[key].value if key in rows else None) for name,key in keys.items()]]
        version=hashlib.sha256(json.dumps(snapshot,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
        return {"data":data,"version":version,"missing":[name for name in names if name not in data]},selected

    def review(self,request,names):
        names=self._selection(names)
        with self.sessions.db.transaction() as session:
            sid=self._session(session,request)
            report,_=self._review(session,sid,names)
            return report

    def consume_reviewed(self,request,names,version,*,confirmed):
        names=self._selection(names)
        if confirmed is not True:raise HTTPException(403,"Confirmation required")
        if not isinstance(version,str) or not re.fullmatch(r"[a-f0-9]{64}",version):raise ValueError("Invalid review version")
        with self.sessions.db.transaction() as session:
            sid=self._session(session,request,write=True)
            report,selected=self._review(session,sid,names)
            if not hmac.compare_digest(report["version"],version):raise HTTPException(409,"Flash state changed")
            for _,row in selected:session.delete(row)
            return {"data":report["data"],"removed":len(selected)}

def reviewed_flash_router(service,*,public_keys):
    if not isinstance(service,ReviewedFlash):raise TypeError("Expected reviewed flash service")
    keys=service._selection(public_keys)
    if any(key in ("__proto__","prototype","constructor") for key in keys):raise ValueError("Unsafe public flash key")
    allowed=frozenset(keys)
    router=APIRouter(prefix="/account/flash",route_class=AccountRoute)
    def selection(data):
        try:names=service._selection(data["names"])
        except (KeyError,ValueError,TypeError):raise HTTPException(422,"Invalid flash selection") from None
        if not set(names)<=allowed:raise HTTPException(403,"Flash selection denied")
        return names
    @router.post("/review")
    async def review(request:Request):
        data=await strict_json_object(request,max_bytes=8192,max_depth=4,max_nodes=100)
        if set(data)!={"names"}:raise HTTPException(422,"Invalid flash selection")
        try:return await run_in_threadpool(service.review,request,selection(data))
        except ValueError:raise HTTPException(422,"Invalid flash snapshot") from None
    @router.post("/consume-reviewed")
    async def consume(request:Request):
        data=await strict_json_object(request,max_bytes=8192,max_depth=4,max_nodes=100)
        if set(data)!={"names","version","confirmed"}:raise HTTPException(422,"Invalid reviewed selection")
        try:return await run_in_threadpool(service.consume_reviewed,request,selection(data),data["version"],confirmed=data["confirmed"])
        except ValueError:raise HTTPException(422,"Invalid reviewed snapshot") from None
    return router
