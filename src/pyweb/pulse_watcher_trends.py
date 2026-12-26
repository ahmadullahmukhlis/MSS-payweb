"""Completed-window watcher trends and consecutive threshold observations."""
from dataclasses import dataclass
from math import isfinite
import time
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from sqlalchemy import select,cast,Integer,and_,or_
from .watchers import WatcherEntry
from .watcher_hooks import ACTIONS,muted
from .pulse_watcher_metrics import _kinds,_metrics,_row
from .pulse_watcher_comparison import Threshold,_rates
from .orm_tools import sync_call

_PRIVATE={"Cache-Control":"private, no-store"}

@dataclass(frozen=True)
class SustainedThreshold:
    rule:Threshold
    consecutive:int=3
    def __post_init__(self):
        if not isinstance(self.rule,Threshold) or type(self.consecutive) is not int or not 1<=self.consecutive<=100:
            raise ValueError("Invalid sustained threshold")

class WatcherTrends:
    """Evaluate recorded observations, not total traffic or durable alerts."""
    def __init__(self,db,rules=()):
        if not isinstance(rules,(tuple,list)) or len(rules)>100 or any(not isinstance(r,SustainedThreshold) for r in rules):
            raise ValueError("Invalid rule inventory")
        keys=[(r.rule.kind,r.rule.action,r.rule.metric) for r in rules]
        if len(set(keys))!=len(keys):raise ValueError("Duplicate sustained threshold")
        self.db=db;self.rules=tuple(rules)

    def report(self,*,minutes=5,windows=12,kinds=None,now=None):
        kinds=_kinds(kinds)
        if type(minutes) is not int or not 1<=minutes<=1440 or type(windows) is not int or not 1<=windows<=100 or windows*minutes>10080:
            raise ValueError("Invalid trend window")
        if windows*sum(len(ACTIONS[k]) for k in kinds)>10000:raise ValueError("Trend budget exceeded")
        now=int(time.time()) if now is None else now
        if type(now) is not int or not 0<=now<=2**62:raise ValueError("Invalid clock")
        width=minutes*60;end=now//width*width;start=end-windows*width
        if start<0:raise ValueError("Insufficient timestamp history")
        e=WatcherEntry
        pairs=or_(*(and_(e.kind==k,e.action.in_(ACTIONS[k])) for k in kinds))
        bucket=cast((e.recorded-e.recorded%width)/width,Integer)
        stmt=select(bucket,e.kind,e.action,*_metrics()).where(e.recorded>=start,e.recorded<end,pairs).group_by(bucket,e.kind,e.action)
        with muted(),self.db.transaction() as session:rows=session.execute(stmt).all()
        lookup={(int(b)*width,k,a):_rates(_row(values)) for b,k,a,*values in rows}
        empty=_rates(_row((0,0,0,0,0,0)))
        series=[]
        for k in kinds:
            for a in ACTIONS[k]:
                series.append({"kind":k,"action":a,"windows":[{"start":stamp,"end":stamp+width,**lookup.get((stamp,k,a),empty)} for stamp in range(start,end,width)]})
        by={(r["kind"],r["action"]):r["windows"] for r in series}
        alerts=[]
        for policy in self.rules:
            rule=policy.rule
            points=by.get((rule.kind,rule.action))
            if points is None:continue
            streak=0;longest=0;states=[]
            for point in points:
                value=point[rule.metric]
                if point["observations"]<rule.minimum_observations or value is None:
                    state="insufficient-data"
                elif value>=rule.limit:state="breached"
                else:state="normal"
                streak=streak+1 if state=="breached" else 0
                longest=max(longest,streak);states.append(state)
            latest=states[-1]
            alerts.append({"kind":rule.kind,"action":rule.action,"metric":rule.metric,
                "limit":rule.limit,"required_windows":policy.consecutive,"streak":streak,"longest_streak":longest,
                "states":states,"state":"insufficient-data" if latest=="insufficient-data" or windows<policy.consecutive else
                "breached" if streak>=policy.consecutive else "pending" if streak else "normal"})
        return {"start":start,"end":end,"window_minutes":minutes,"basis":"captured_watcher_observations","series":series,"thresholds":alerts}

    def authorized_report(self,actor,authorize,*,kinds=None,**options):
        kinds=_kinds(kinds)
        if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in kinds):
            raise PermissionError("Metrics denied")
        return self.report(kinds=kinds,**options)

    def router(self,current_user,authorize):
        if not callable(current_user) or not callable(authorize):raise TypeError("Explicit metrics policy required")
        router=APIRouter(prefix="/pulse")
        @router.get("/watcher-trends")
        def report(response:Response,minutes:int=Query(5,ge=1,le=1440),windows:int=Query(12,ge=1,le=100),kind:list[str]|None=Query(None),actor=Depends(current_user)):
            try:result=self.authorized_report(actor,authorize,kinds=kind,minutes=minutes,windows=windows)
            except PermissionError:raise HTTPException(403,"Denied",headers=_PRIVATE) from None
            except ValueError:raise HTTPException(422,"Invalid trend selection",headers=_PRIVATE) from None
            response.headers.update(_PRIVATE)
            return result
        return router
