"""Historical aggregates of captured watcher observations (not total traffic)."""
import time
from sqlalchemy import select,func,case,cast,Integer,and_,or_
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from .watchers import WatcherEntry
from .watcher_hooks import ACTIONS,muted
from .orm_tools import sync_call


def _kinds(kinds):
    if kinds is None:
        return tuple(ACTIONS)
    if (not isinstance(kinds,(list,tuple)) or not 1<=len(kinds)<=len(ACTIONS)
            or any(not isinstance(k,str) or k not in ACTIONS for k in kinds)
            or len(set(kinds))!=len(kinds)):
        raise ValueError("Invalid watcher selection")
    return tuple(kinds)


def _window(minutes,bucket_minutes,now):
    if (type(minutes) is not int or type(bucket_minutes) is not int
            or not 1<=bucket_minutes<=minutes<=10080 or minutes%bucket_minutes
            or minutes//bucket_minutes>300):
        raise ValueError("Invalid metrics window")
    now=int(time.time()) if now is None else now
    if type(now) is not int or not 0<=now<=2**62:
        raise ValueError("Invalid metrics clock")
    width=bucket_minutes*60
    end=(now//width+1)*width
    return end-minutes*60,end,width,now


def _metrics():
    e=WatcherEntry
    return (func.count(),func.sum(e.count),
            func.sum(case((e.outcome=="error",1),else_=0)),
            func.sum(case((e.slow.is_(True),1),else_=0)),
            func.avg(e.duration_ms),func.max(e.duration_ms))


def _row(values):
    n,count,errors,slow,avg,maximum=values
    return {"observations":int(n),"operations":int(count or 0),
            "error_observations":int(errors or 0),"slow_observations":int(slow or 0),
            "mean_ms":float(avg or 0),"max_ms":int(maximum or 0)}


class WatcherMetrics:
    def __init__(self,db):
        self.db=db

    def report(self,*,minutes=60,bucket_minutes=5,kinds=None,now=None,actions=None,outcome=None,slow_only=False,include_series=True):
        kinds=_kinds(kinds)
        start,end,width,now=_window(minutes,bucket_minutes,now)
        e=WatcherEntry
        # Restrict to framework-defined pairs; never expose arbitrary labels.
        known={a for k in kinds for a in ACTIONS[k]}
        if actions is not None and (not isinstance(actions,(list,tuple)) or not 1<=len(actions)<=len(known) or any(not isinstance(a,str) or a not in known for a in actions) or len(set(actions))!=len(actions)):raise ValueError('Invalid action selection')
        if outcome is not None and outcome not in ('ok','error'):raise ValueError('Invalid outcome')
        if type(slow_only) is not bool or type(include_series) is not bool:raise ValueError('Invalid report options')
        selected={k:tuple(a for a in ACTIONS[k] if actions is None or a in actions) for k in kinds}
        pairs=or_(*(and_(e.kind==kind,e.action.in_(selected[kind])) for kind in kinds))
        conditions=(e.recorded>=start,e.recorded<=now,e.recorded<end,pairs)
        if outcome is not None:conditions+=(e.outcome==outcome,)
        if slow_only:conditions+=(e.slow.is_(True),)
        bucket=cast((e.recorded-e.recorded%width)/width,Integer)
        with muted(),self.db.transaction() as session:
            totals=session.execute(select(e.kind,e.action,*_metrics()).where(*conditions)
                                   .group_by(e.kind,e.action)).all()
            series=session.execute(select(bucket,e.kind,*_metrics()).where(*conditions)
                                   .group_by(bucket,e.kind)).all() if include_series else []
        empty=_row((0,0,0,0,0,0))
        grouped={(kind,action):_row(row) for kind,action,*row in totals}
        buckets={(int(stamp)*width,kind):_row(row) for stamp,kind,*row in series}
        return {"start":start,"end":end,"as_of":now,"bucket_minutes":bucket_minutes,
                "actions":[{"kind":k,"action":a,**grouped.get((k,a),empty)}
                           for k in kinds for a in selected[k]],
                "series":[{"start":stamp,"kind":k,**buckets.get((stamp,k),empty)}
                          for stamp in range(start,end,width) for k in kinds if selected[k]] if include_series else [],
                "basis":"captured_watcher_observations"}


def watcher_metrics_router(db,current_user,authorize):
    if not callable(current_user) or not callable(authorize):
        raise TypeError("Authentication and policy required")
    router=APIRouter(prefix="/pulse")
    service=WatcherMetrics(db)
    private={"Cache-Control":"private, no-store"}
    @router.get("/watcher-metrics")
    def metrics(response:Response,minutes:int=Query(60,ge=1,le=10080),
                bucket_minutes:int=Query(5,ge=1,le=1440),
                kind:list[str]|None=Query(None),action:list[str]|None=Query(None),outcome:str|None=Query(None),slow_only:bool=False,include_series:bool=True,user=Depends(current_user)):
        if user is None or sync_call(authorize,user,"watcher-metrics") is not True:
            raise HTTPException(403,"Denied",headers=private)
        try:
            report=service.report(minutes=minutes,bucket_minutes=bucket_minutes,kinds=kind,actions=action,outcome=outcome,slow_only=slow_only,include_series=include_series)
        except ValueError:
            raise HTTPException(422,"Invalid metrics selection",headers=private) from None
        response.headers.update(private)
        return report
    return router
