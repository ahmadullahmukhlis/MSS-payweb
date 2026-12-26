"""Multi-window route SLO burn-rate alerts from a single aggregate query."""
from dataclasses import dataclass
from math import isfinite
import time
from sqlalchemy import select,func,case,and_
from .request_diagnostics import RequestEntry,METHODS
from .orm_tools import sync_call

@dataclass(frozen=True)
class BurnWindow:
    short_minutes:int=5
    long_minutes:int=60
    threshold:float=14.4
    minimum_short:int=1
    minimum_long:int=1
    def __post_init__(self):
        if type(self.short_minutes) is not int or type(self.long_minutes) is not int or not 1<=self.short_minutes<self.long_minutes<=1440:
            raise ValueError("Invalid burn windows")
        if type(self.threshold) not in (int,float) or not isfinite(self.threshold) or not 0<self.threshold<=10000:
            raise ValueError("Invalid burn threshold")
        if any(type(v) is not int or not 1<=v<=1000000 for v in (self.minimum_short,self.minimum_long)):
            raise ValueError("Invalid sample budget")

def _window(total,bad,minimum,target,threshold):
    rate=None if not total else bad*10000/(total*(10000-target))
    return {"samples":total,"bad":bad,"burn_rate":rate,
            "breached":None if total<minimum else rate>=threshold}

class RouteBurnMonitor:
    """Sampled diagnostic events only; not an alert delivery service.

    Both windows must exceed the threshold. An insufficient window prevents
    a positive alert. Uses a single grouped SQL statement for consistency.
    """
    def __init__(self,db,windows,*,target_basis_points=9900,latency_ms=500):
        if not isinstance(windows,dict) or not 1<=len(windows)<=8 or any(not isinstance(k,str) or not 1<=len(k)<=64 or not isinstance(v,BurnWindow) for k,v in windows.items()):
            raise ValueError("Invalid burn policy")
        if type(target_basis_points) is not int or not 1<=target_basis_points<10000 or type(latency_ms) is not int or not 1<=latency_ms<=3600000:
            raise ValueError("Invalid SLO policy")
        self.db=db;self._windows=tuple(windows.items());self.target=target_basis_points;self.latency_ms=latency_ms

    def catalog(self):
        from dataclasses import asdict
        return {name:asdict(window) for name,window in self._windows}

    def report(self,routes,*,actor,authorize,method=None,now=None):
        if not isinstance(routes,(tuple,list)) or not 1<=len(routes)<=100 or any(not isinstance(r,str) or not r.startswith("/") or len(r)>255 or any(ord(c)<32 or ord(c)==127 for c in r) for r in routes) or len(set(routes))!=len(routes):
            raise ValueError("Invalid route inventory")
        routes=tuple(routes)
        if method is not None and method not in METHODS:raise ValueError("Invalid method")
        end=int(time.time()) if now is None else now
        if type(end) is not int or not 0<=end<2**63:raise ValueError("Invalid clock")
        if actor is None or not callable(authorize):raise PermissionError("Burn report denied")
        for route in routes:
            if sync_call(authorize,actor,route) is not True:raise PermissionError("Burn report denied")
        t=RequestEntry
        durations=tuple(sorted({v for _,w in self._windows for v in (w.short_minutes,w.long_minutes)}))
        bad=(t.status>=500)|t.incomplete.is_(True)|(t.duration_ms>self.latency_ms)
        columns=[]
        for duration in durations:
            inside=t.recorded>end-duration*60
            columns.extend((func.sum(case((inside,1),else_=0)),
                            func.sum(case((and_(inside,bad),1),else_=0))))
        stmt=select(t.route,*columns).where(t.route.in_(routes),t.recorded>end-max(durations)*60,t.recorded<=end)
        if method is not None:stmt=stmt.where(t.method==method)
        with self.db.transaction() as session:
            rows={row[0]:tuple(int(v or 0) for v in row[1:]) for row in session.execute(stmt.group_by(t.route))}
        results={}
        for route in routes:
            counts=rows.get(route,(0,)*(2*len(durations)))
            lookup={d:counts[2*i:2*i+2] for i,d in enumerate(durations)}
            reports={}
            for name,w in self._windows:
                short=_window(*lookup[w.short_minutes],w.minimum_short,self.target,w.threshold)
                long=_window(*lookup[w.long_minutes],w.minimum_long,self.target,w.threshold)
                status="insufficient-data" if None in (short["breached"],long["breached"]) else "breached" if short["breached"] and long["breached"] else "normal"
                reports[name]={"short":short,"long":long,"state":status}
            results[route]=reports
        return {"end":end,"target_basis_points":self.target,"routes":results}

    def summary(self,routes,**options):
        report=self.report(routes,**options)
        states={"breached":0,"normal":0,"insufficient-data":0}
        alerts=[]
        for route,rows in report["routes"].items():
            for name,row in rows.items():
                states[row["state"]]+=1
                if row["state"]=="breached":alerts.append({"route":route,"policy":name})
        return {"end":report["end"],"states":states,"alerts":tuple(alerts)}

    def require_normal(self,routes,**options):
        result=self.summary(routes,**options)
        if result["states"]["breached"] or result["states"]["insufficient-data"]:
            raise RuntimeError("Route SLO burn gate not met")
        return result

    def router(self,current_user,authorize,*,path="/telescope/burn-rates"):
        from fastapi import APIRouter,Depends,Query,HTTPException
        from fastapi.responses import JSONResponse
        if not callable(current_user) or not callable(authorize) or not isinstance(path,str) or not path.startswith("/") or path.startswith("//"):
            raise ValueError("Invalid route")
        router=APIRouter()
        private={"Cache-Control":"private, no-store"}
        @router.get(path)
        def report(route:list[str]=Query(...,min_length=1,max_length=100),method:str|None=None,actor=Depends(current_user)):
            try:result=self.report(route,actor=actor,authorize=authorize,method=method)
            except PermissionError:raise HTTPException(403,"Burn report denied",headers=private) from None
            except ValueError:raise HTTPException(422,"Invalid burn report selection",headers=private) from None
            return JSONResponse(result,headers=private)
        return router


def burn_report_transitions(before,after):
    """Classify state changes without treating insufficient data as recovery."""
    def states(report):
        if not isinstance(report,dict) or not isinstance(report.get("routes"),dict) or not 1<=len(report["routes"])<=100 or type(report.get("end")) is not int or report["end"]<0 or type(report.get("target_basis_points")) is not int or not 1<=report["target_basis_points"]<10000:
            raise ValueError("Invalid burn report")
        result={}
        for route,policies in report["routes"].items():
            if not isinstance(route,str) or not route.startswith("/") or not isinstance(policies,dict) or not 1<=len(policies)<=8:
                raise ValueError("Invalid policy inventory")
            for key,row in policies.items():
                if not isinstance(key,str) or not isinstance(row,dict) or row.get("state") not in ("normal","breached","insufficient-data"):
                    raise ValueError("Invalid burn state")
                result[(route,key)]=row["state"]
        return result
    a,b=states(before),states(after)
    if a.keys()!=b.keys() or before["target_basis_points"]!=after["target_basis_points"] or before["end"]>=after["end"]:
        raise ValueError("Incompatible burn reports")
    return {"new":tuple(k for k in b if b[k]=="breached" and a[k]!="breached"),
            "resolved":tuple(k for k in b if b[k]=="normal" and a[k]=="breached"),
            "continuing":tuple(k for k in b if b[k]==a[k]=="breached"),
            "insufficient":tuple(k for k in b if b[k]=="insufficient-data")}
