"""Opt-in operator dashboard; never expose job payloads, error text or lease tokens."""
import secrets
import time
from fastapi import APIRouter, Depends, HTTPException, Query, Path as Param, Response, Request
from starlette.responses import HTMLResponse
from sqlalchemy import select, func
from .queue import Job

STATES = ('pending','waiting','running','failed','done','cancelled','callback_waiting','callback_skipped')
SAFE = {'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'}
GROUP = r'^[a-f0-9]{32}$'


def operator_router(auth,queue,metrics,operator_ids,*,diagnostics=None):
    allowed=frozenset(operator_ids)
    router=APIRouter(prefix='/operations',tags=['operations'])
    def operator(response:Response,user=Depends(auth.current_user)):
        if user['id'] not in allowed: raise HTTPException(403,'Operator access required',headers=SAFE)
        response.headers.update(SAFE)
        return user

    @router.get('/queues')
    def queues(state:str|None=Query(None,max_length=20),group:str|None=Query(None,pattern=GROUP),
               before:int|None=Query(None,ge=1,le=2**63-1),limit:int=Query(100,ge=1,le=100),user=Depends(operator)):
        if state is not None and state not in STATES:
            raise HTTPException(400,'Unknown job state',headers=SAFE)
        now=int(time.time())
        stmt=select(Job.id,Job.name,Job.state,Job.attempts,Job.group_id,Job.chain_step,Job.available,Job.lease_until)
        if state is not None:stmt=stmt.where(Job.state==state)
        if group is not None:stmt=stmt.where(Job.group_id==group)
        if before is not None:stmt=stmt.where(Job.id<before)
        with queue.db.transaction() as s:
            rows=s.execute(stmt.order_by(Job.id.desc()).limit(limit+1)).all()
            jobs=[{'id':j.id,'name':j.name,'state':j.state,'attempts':j.attempts,'group_id':j.group_id,
                   'is_callback':j.chain_step is not None and j.chain_step<0,
                   'available':j.available,'lease_expired':j.state=='running' and j.lease_until is not None and j.lease_until<=now} for j in rows[:limit]]
            counts=dict(s.execute(select(Job.state,func.count()).group_by(Job.state)).all())
            ready=s.scalar(select(func.count()).select_from(Job).where(Job.state=='pending',Job.available<=now))
            expired=s.scalar(select(func.count()).select_from(Job).where(Job.state=='running',Job.lease_until<=now))
        return {'counts':counts,'jobs':jobs,'ready':ready,'expired_leases':expired,
                'next_before':jobs[-1]['id'] if len(rows)>limit else None}

    @router.post('/queues/{job_id}/retry')
    def retry(job_id:int=Param(...,ge=1,le=2**63-1),user=Depends(operator)):
        if not queue.retry(job_id): raise HTTPException(409,'Job is not failed',headers=SAFE)
        return {'status':'pending'}

    @router.get('/groups/{group}')
    def group_status(group:str=Param(...,pattern=GROUP),user=Depends(operator)):
        status=queue.group_status(group)
        if status is None:raise HTTPException(404,'Group not found',headers=SAFE)
        return {'group':status,'callbacks':queue.group_callbacks(group)}

    @router.post('/groups/{group}/cancel')
    def cancel(group:str=Param(...,pattern=GROUP),user=Depends(operator)):
        if queue.group_status(group) is None:raise HTTPException(404,'Group not found',headers=SAFE)
        return {'cancelled':queue.cancel_group(group)}

    @router.get('/queue-history')
    def queue_history(minutes:int=Query(60,ge=1,le=1440),user=Depends(operator)):
        if not queue.history_enabled:return {'enabled':False}
        from .queue_history import history
        return history(queue.db,minutes)

    @router.get('/workers')
    def workers(user=Depends(operator)):
        if not queue.supervision_enabled:return {'enabled':False,'workers':[]}
        from .queue_supervision import WorkerRegistry
        registry=WorkerRegistry(queue.db)
        return {'enabled':True,'workers':registry.listing(),'summary':registry.summary()}

    @router.post('/workers/{worker}/pause')
    @router.post('/workers/{worker}/resume')
    def worker_control(request:Request,worker:str=Param(...,pattern=GROUP),user=Depends(operator)):
        if not queue.supervision_enabled:raise HTTPException(409,'Worker supervision disabled',headers=SAFE)
        from .queue_supervision import WorkerRegistry
        paused=request.url.path.endswith('/pause')
        if not WorkerRegistry(queue.db).pause(worker,paused):raise HTTPException(404,'Worker not available',headers=SAFE)
        return {'pause_requested':paused}

    @router.get('/requests')
    def requests(before:int|None=Query(None,ge=1,le=2**63-1),limit:int=Query(50,ge=1,le=100),
                 status:int|None=Query(None,ge=100,le=599),slow_ms:int|None=Query(None,ge=0,le=3600000),user=Depends(operator)):
        if diagnostics is None:return {'enabled':False,'entries':[],'next_before':None}
        return diagnostics.listing(before=before,limit=limit,status=status,slow_ms=slow_ms)

    @router.get('/watchers')
    def watchers(kind:str|None=Query(None,max_length=16),before:int|None=Query(None,ge=1,le=2**63-1),
                 limit:int=Query(50,ge=1,le=100),slow:bool=False,correlation:str|None=Query(None,pattern=GROUP),user=Depends(operator)):
        if diagnostics is None or diagnostics.watchers is None:return {'enabled':False,'entries':[],'next_before':None}
        try:return diagnostics.watchers.listing(kind=kind,before=before,limit=limit,slow=slow,correlation=correlation)
        except ValueError:raise HTTPException(400,'Invalid watcher filter',headers=SAFE) from None

    @router.get('/metrics')
    def request_metrics(user=Depends(operator)): return metrics.snapshot()

    @router.get('',response_class=HTMLResponse,include_in_schema=False)
    def dashboard():
        nonce=secrets.token_urlsafe(24)
        from .operations_ui import PAGE
        return HTMLResponse(PAGE.replace('__NONCE__',nonce),headers={**SAFE,
            'Content-Security-Policy':"default-src 'none'; script-src 'nonce-"+nonce+"'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"})
    return router
