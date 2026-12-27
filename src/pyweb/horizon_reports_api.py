"""Opt-in authenticated operational reports over existing queue services."""
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from .queue import Queue
from .horizon_worker_history import worker_history,history_batch,history_fleet_summary
from .horizon_job_backlog import job_backlog,job_admission_metrics
from .orm_tools import sync_call
from .horizon_due_age import due_age_histogram
from .horizon_expired_leases import expired_leases

def reports_router(queue,current_user,authorize):
    if not isinstance(queue,Queue) or not callable(current_user) or not callable(authorize):
        raise TypeError("Queue and trusted authorization required")
    router=APIRouter(prefix="/horizon/reports")
    headers={"Cache-Control":"private, no-store"}
    def run(response,fn):
        response.headers.update(headers)
        try:return fn()
        except PermissionError:raise HTTPException(403,"Report denied",headers=headers) from None
        except ValueError:raise HTTPException(422,"Invalid report",headers=headers) from None
    def permit(user,action,key):
        return user is not None and sync_call(authorize,user,action,key) is True

    @router.get("/fleet/history")
    def fleet(response:Response,workers:list[str]=Query(min_length=1,max_length=100),
              minutes:int=Query(60,ge=1,le=1440),now:int|None=Query(None,ge=0,lt=2**63),user=Depends(current_user)):
        def report():
            rows=history_batch(queue.db,user,workers,lambda u,w:permit(u,"worker_history",w),minutes=minutes,now=now)
            return {"workers":rows,"summary":history_fleet_summary(rows)}
        return run(response,report)

    @router.get("/admission")
    def admission(response:Response,names:list[str]=Query(min_length=1,max_length=100),
                  now:int|None=Query(None,ge=0,lt=2**63),user=Depends(current_user)):
        return run(response,lambda:job_admission_metrics(queue,user,names,lambda u,n:permit(u,"backlog",n),now=now))

    @router.get("/workers/{worker}")
    def worker(worker:str,response:Response,minutes:int=Query(60,ge=1,le=1440),now:int|None=Query(None,ge=0,lt=2**63),user=Depends(current_user)):
        return run(response,lambda:worker_history(queue.db,user,worker,lambda u,w:permit(u,"worker_history",w),minutes=minutes,now=now))
    @router.get("/backlog")
    def backlog(response:Response,names:list[str]=Query(min_length=1,max_length=100),user=Depends(current_user)):
        return run(response,lambda:job_backlog(queue,user,names,lambda u,n:permit(u,"backlog",n)))
    @router.get("/expired-leases")
    def leases(response:Response,names:list[str]=Query(min_length=1,max_length=100),after:int=Query(0,ge=0,lt=2**63),limit:int=Query(100,ge=1,le=500),now:int|None=Query(None,ge=0,lt=2**63),user=Depends(current_user)):
        return run(response,lambda:expired_leases(queue,user,names,lambda u,n:permit(u,"expired_leases",n),after=after,limit=limit,now=now))
    @router.get("/due-age")
    def due_age(response:Response,names:list[str]=Query(min_length=1,max_length=100),
                boundaries:list[int]=Query(default=[30,60,300,900,3600]),now:int|None=Query(None,ge=0,lt=2**63),user=Depends(current_user)):
        return run(response,lambda:due_age_histogram(queue,user,names,
                   lambda u,n:permit(u,"due_age",n),boundaries=boundaries,now=now))
    return router
