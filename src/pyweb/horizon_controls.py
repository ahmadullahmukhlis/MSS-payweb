"""Atomic selected-worker desired-state updates."""
import re,time
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import select,update
from .queue_supervision import Worker
class Selection(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    workers:list[str]=Field(min_length=1,max_length=100)
    paused:bool
def set_paused(db,actor,identities,paused,authorize):
    if type(paused) is not bool or not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100 or any(not isinstance(i,str) or not re.fullmatch(r"[a-f0-9]{32}",i) for i in identities) or len(set(identities))!=len(identities):raise ValueError("Invalid worker selection")
    with db.transaction() as s:
        now=int(time.time())
        rows=list(s.scalars(select(Worker).where(Worker.id.in_(identities),Worker.state!="stopped",Worker.expires>now).order_by(Worker.id).with_for_update()))
        if len(rows)!=len(identities) or any(authorize(actor,r.id,"pause" if paused else "resume") is not True for r in rows):raise PermissionError("Worker selection unavailable")
        changed=s.execute(update(Worker).where(Worker.id.in_(identities),Worker.state!="stopped",Worker.expires>now).values(paused=paused)).rowcount
        if changed!=len(identities):raise RuntimeError("Worker fleet changed")
    return {"workers":sorted(identities),"pause_requested":paused}
def controls_router(db,current_user,authorize):
    if not callable(authorize):raise TypeError("Policy required")
    router=APIRouter(prefix="/horizon")
    @router.post("/workers/desired-state")
    def change(data:Selection,response:Response,user=Depends(current_user)):
        response.headers["Cache-Control"]="no-store"
        try:return set_paused(db,user,data.workers,data.paused,authorize)
        except ValueError:raise HTTPException(422,"Invalid worker selection") from None
        except PermissionError:raise HTTPException(403,"Worker selection unavailable") from None
        except RuntimeError:raise HTTPException(409,"Worker fleet changed") from None
    return router
