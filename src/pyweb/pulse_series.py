"""Request analytics bucketed using SQL aggregation, without request bodies."""
import time
from sqlalchemy import select,func,case,cast,Integer
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from .request_diagnostics import RequestEntry
from .pulse import Pulse

def series(db,*,minutes=60,bucket_minutes=5,now=None,completed_only=False):
    if type(completed_only) is not bool:raise ValueError('Invalid bucket policy')
    if type(minutes) is not int or type(bucket_minutes) is not int or not 1<=bucket_minutes<=minutes<=10080 or minutes%bucket_minutes or minutes//bucket_minutes>300:raise ValueError("Invalid time series")
    now=int(time.time()) if now is None else now
    if type(now) is not int or now<0:raise ValueError("Invalid clock")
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
        if authorize(user,"metrics") is not True:raise HTTPException(403,"Denied")
        response.headers["Cache-Control"]="no-store"
        try:return {"series":series(db,minutes=minutes,bucket_minutes=bucket_minutes),"summary":Pulse(db).requests(minutes=minutes)}
        except ValueError:raise HTTPException(422,"Invalid interval") from None
    return router
