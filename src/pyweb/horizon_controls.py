"""Atomic selected-worker desired-state updates."""
import re,time
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import select,update,case,and_,or_
from .queue_supervision import Worker
from .orm_tools import sync_call
from fastapi import Query
class Selection(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    workers:list[str]=Field(min_length=1,max_length=100)
    paused:bool
def set_paused(db,actor,identities,paused,authorize):
    if type(paused) is not bool or not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100 or any(not isinstance(i,str) or not re.fullmatch(r"[a-f0-9]{32}",i) for i in identities) or len(set(identities))!=len(identities):raise ValueError("Invalid worker selection")
    identities=worker_selection(identities)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,i,"pause" if paused else "resume") is not True for i in identities):
        raise PermissionError("Worker selection unavailable")
    with db.transaction() as s:
        now=int(time.time())
        rows=list(s.scalars(select(Worker).where(Worker.id.in_(identities),Worker.state!="stopped",Worker.expires>now).order_by(Worker.id).with_for_update()))
        if len(rows)!=len(identities):raise PermissionError("Worker selection unavailable")
        changed=s.execute(update(Worker).where(Worker.id.in_(identities),Worker.state!="stopped",Worker.expires>now).values(paused=paused)).rowcount
        if changed!=len(identities):raise RuntimeError("Worker fleet changed")
    return {"workers":sorted(identities),"pause_requested":paused}
def controls_router(db,current_user,authorize):
    if not callable(authorize) or not callable(current_user):raise TypeError("Authentication and policy required")
    router=APIRouter(prefix="/horizon")
    @router.post("/workers/desired-state")
    def change(data:Selection,response:Response,user=Depends(current_user)):
        if user is None:raise HTTPException(401,'Authentication required',headers={'Cache-Control':'no-store'})
        response.headers["Cache-Control"]="no-store"
        try:return set_paused(db,user,data.workers,data.paused,authorize)
        except ValueError:raise HTTPException(422,"Invalid worker selection",headers={"Cache-Control":"no-store"}) from None
        except PermissionError:raise HTTPException(403,"Worker selection unavailable",headers={"Cache-Control":"no-store"}) from None
        except RuntimeError:raise HTTPException(409,"Worker fleet changed",headers={"Cache-Control":"no-store"}) from None
    return router

class WorkerStateConflict(RuntimeError):
    """A worker's desired state or liveness changed."""

def worker_selection(identities):
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100 or any(not isinstance(i,str) or not re.fullmatch(r"[a-f0-9]{32}",i) for i in identities) or len(set(identities))!=len(identities):
        raise ValueError("Invalid worker selection")
    return tuple(sorted(identities))

def worker_transition_plan(changes):
    if not isinstance(changes,dict) or not 1<=len(changes)<=100:
        raise ValueError("Expected worker changes")
    ids=worker_selection(tuple(changes))
    result=[]
    for identity in ids:
        values=changes[identity]
        if not isinstance(values,(list,tuple)) or len(values)!=2 or any(type(v) is not bool for v in values):
            raise ValueError("Invalid worker transition")
        result.append((identity,*values))
    return tuple(result)

def worker_authorized_plan(actor,changes,authorize):
    from .orm_tools import sync_call
    rows=worker_transition_plan(changes)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,i,"pause" if target else "resume") is not True for i,expected,target in rows):
        raise PermissionError("Worker selection unavailable")
    return rows

def compare_worker_states(db,actor,changes,authorize,*,now=None):
    rows=worker_authorized_plan(actor,changes,authorize)
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:
        raise ValueError("Invalid time")
    try:
        with db.transaction() as s:
            groups={}
            targets={}
            for identity,expected,target in rows:
                groups.setdefault(expected,[]).append(identity)
                targets[identity]=target
            match=or_(*(and_(Worker.id.in_(ids),Worker.paused.is_(expected))
                         for expected,ids in groups.items()))
            stmt=update(Worker).where(Worker.state!="stopped",Worker.expires>stamp,match).values(
                paused=case(targets,value=Worker.id,else_=Worker.paused))
            if s.execute(stmt.execution_options(synchronize_session=False)).rowcount!=len(rows):
                raise WorkerStateConflict("Worker state changed")
        return True
    except WorkerStateConflict:
        return False

def require_worker_states(db,actor,changes,authorize,**options):
    if not compare_worker_states(db,actor,changes,authorize,**options):
        raise WorkerStateConflict("Worker state changed")
    return True

def pause_running_workers(db,actor,identities,authorize,**options):
    return compare_worker_states(db,actor,{i:(False,True) for i in worker_selection(identities)},authorize,**options)

def resume_paused_workers(db,actor,identities,authorize,**options):
    return compare_worker_states(db,actor,{i:(True,False) for i in worker_selection(identities)},authorize,**options)

def worker_transition_summary(changes):
    rows=worker_transition_plan(changes)
    return {"workers":len(rows),"pause":sum(target and not expected for _,expected,target in rows),"resume":sum(expected and not target for _,expected,target in rows),"unchanged":sum(expected==target for _,expected,target in rows)}

def worker_state_snapshot(db,actor,identities,authorize,*,now=None):
    from .orm_tools import sync_call
    ids=worker_selection(identities)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,i,"read") is not True for i in ids):
        raise PermissionError("Worker selection unavailable")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:
        raise ValueError("Invalid time")
    with db.transaction() as s:
        rows=s.execute(select(Worker.id,Worker.paused).where(Worker.id.in_(ids),Worker.state!="stopped",Worker.expires>stamp)).all()
        values=dict(rows)
    if set(values)!=set(ids):
        raise LookupError("Worker selection unavailable")
    return {i:values[i] for i in ids}

def conditional_worker_router(db,current_user,authorize):
    if not callable(current_user) or not callable(authorize):
        raise TypeError("Authentication and policy required")
    class WorkerChange(BaseModel):
        model_config=ConfigDict(extra="forbid",strict=True)
        expected:bool
        paused:bool
    router=APIRouter(prefix="/horizon")
    @router.get("/workers/conditional-state")
    def snapshot(response:Response,workers:list[str]=Query(min_length=1,max_length=100),user=Depends(current_user)):
        headers={"Cache-Control":"no-store"}
        response.headers.update(headers)
        try:return {"workers":worker_state_snapshot(db,user,workers,authorize)}
        except ValueError:raise HTTPException(422,"Invalid worker selection",headers=headers) from None
        except (PermissionError,LookupError):raise HTTPException(403,"Worker selection unavailable",headers=headers) from None

    @router.post("/workers/conditional-state")
    def change(data:dict[str,WorkerChange],response:Response,user=Depends(current_user)):
        headers={"Cache-Control":"no-store"}
        response.headers.update(headers)
        try:
            require_worker_states(db,user,{i:(v.expected,v.paused) for i,v in data.items()},authorize)
        except ValueError: raise HTTPException(422,"Invalid worker selection",headers=headers) from None
        except PermissionError: raise HTTPException(403,"Worker selection unavailable",headers=headers) from None
        except WorkerStateConflict: raise HTTPException(409,"Worker fleet changed",headers=headers) from None
        return {"updated":len(data)}
    return router
