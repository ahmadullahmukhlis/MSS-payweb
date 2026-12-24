"""Request analytics bucketed using SQL aggregation, without request bodies."""
import time
from sqlalchemy import select,func,case,cast,Integer
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from .request_diagnostics import RequestEntry
from .pulse import Pulse
from .orm_tools import sync_call

def series(db,*,minutes=60,bucket_minutes=5,now=None,completed_only=False):
    if type(completed_only) is not bool:raise ValueError('Invalid bucket policy')
    if type(minutes) is not int or type(bucket_minutes) is not int or not 1<=bucket_minutes<=minutes<=10080 or minutes%bucket_minutes or minutes//bucket_minutes>300:raise ValueError("Invalid time series")
    now=int(time.time()) if now is None else now
    if type(now) is not int or not 0<=now<2**63-604800:raise ValueError("Invalid clock")
    width=bucket_minutes*60;end=(now//width+(0 if completed_only else 1))*width;start=end-minutes*60
    bucket=cast((RequestEntry.recorded-(RequestEntry.recorded%width))/width,Integer)
    with db.transaction() as s:
        rows=s.execute(select(bucket,func.count(),func.sum(case((RequestEntry.status>=500,1),else_=0)),func.avg(RequestEntry.duration_ms))
            .where(RequestEntry.recorded>=start,RequestEntry.recorded<=now,RequestEntry.recorded<end).group_by(bucket)).all()
    by={int(k)*width:(n,e,avg) for k,n,e,avg in rows}
    return [{"start":stamp,"requests":int(by.get(stamp,(0,0,0))[0]),"errors":int(by.get(stamp,(0,0,0))[1] or 0),
             "mean_ms":round(float(by.get(stamp,(0,0,0))[2] or 0),2)} for stamp in range(start,end,width)]

def pulse_router(db,current_user,authorize):
    if not callable(authorize):raise TypeError("Policy required")
    router=APIRouter(prefix="/pulse")
    @router.get("/metrics")
    def metrics(response:Response,minutes:int=Query(60,ge=1,le=10080),bucket_minutes:int=Query(5,ge=1,le=1440),user=Depends(current_user)):
        if user is None or sync_call(authorize,user,"metrics") is not True:raise HTTPException(403,"Denied",headers={"Cache-Control":"no-store"})
        response.headers["Cache-Control"]="no-store"
        try:
            stamp=int(time.time())
            return {"series":series(db,minutes=minutes,bucket_minutes=bucket_minutes,now=stamp),"summary":Pulse(db).requests(minutes=minutes,now=stamp)}
        except ValueError:raise HTTPException(422,"Invalid interval") from None
    return router

def route_series(db,routes,*,actor,authorize,minutes=60,bucket_minutes=5,now=None,completed_only=False):
    if (not isinstance(routes,(list,tuple)) or not 1<=len(routes)<=100
        or any(not isinstance(r,str) or not r.startswith("/") or len(r)>255 or any(ord(c)<32 or ord(c)==127 for c in r) for r in routes)
        or len(set(routes))!=len(routes)):
        raise ValueError("Invalid routes")
    if type(completed_only) is not bool or type(minutes) is not int or type(bucket_minutes) is not int or not 1<=bucket_minutes<=minutes<=10080 or minutes%bucket_minutes or minutes//bucket_minutes>300 or len(routes)*(minutes//bucket_minutes)>10000:
        raise ValueError("Invalid time series")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63-604800:raise ValueError("Invalid clock")
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,r) is not True for r in routes):
        raise PermissionError("Metrics denied")
    width=bucket_minutes*60
    end=(stamp//width+(0 if completed_only else 1))*width
    start=end-minutes*60
    bucket=cast((RequestEntry.recorded-(RequestEntry.recorded%width))/width,Integer)
    with db.transaction() as s:
        rows=s.execute(select(RequestEntry.route,bucket,func.count(),
            func.sum(case((RequestEntry.status>=500,1),else_=0)),
            func.sum(case((RequestEntry.incomplete.is_(True),1),else_=0)),
            func.avg(RequestEntry.duration_ms),func.sum(RequestEntry.queries))
            .where(RequestEntry.route.in_(routes),RequestEntry.recorded>=start,
                RequestEntry.recorded<=stamp,RequestEntry.recorded<end)
            .group_by(RequestEntry.route,bucket)).all()
    by={(r,int(k)*width):(n,e,i,avg,q) for r,k,n,e,i,avg,q in rows}
    result={}
    for route in routes:
        points=[]
        for boundary in range(start,end,width):
            n,e,i,avg,q=by.get((route,boundary),(0,0,0,0,0))
            points.append({"start":boundary,"requests":int(n),"errors":int(e or 0),
                "incomplete":int(i or 0),"mean_ms":round(float(avg or 0),2),"queries":int(q or 0)})
        result[route]=points
    return {"as_of":stamp,"completed_only":completed_only,"routes":result}

def pulse_route_series_router(db,current_user,authorize):
    if not callable(current_user) or not callable(authorize):raise TypeError("Explicit policy required")
    router=APIRouter(prefix="/pulse")
    @router.get("/metrics/routes")
    def metrics(response:Response,routes:list[str]=Query(min_length=1,max_length=100),
                minutes:int=Query(60,ge=1,le=10080),bucket_minutes:int=Query(5,ge=1,le=1440),
                completed_only:bool=Query(False),user=Depends(current_user)):
        headers={"Cache-Control":"private, no-store"}
        response.headers.update(headers)
        try:return route_series(db,routes,actor=user,authorize=authorize,minutes=minutes,
            bucket_minutes=bucket_minutes,completed_only=completed_only)
        except PermissionError:raise HTTPException(403,"Denied",headers=headers) from None
        except ValueError:raise HTTPException(422,"Invalid interval or routes",headers=headers) from None
    return router
