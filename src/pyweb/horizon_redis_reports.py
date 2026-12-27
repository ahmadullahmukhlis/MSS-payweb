"""Opt-in private Redis queue operational reporting.

Queue and job permissions are application-defined. This router is read-only:
it exposes neither payloads nor lease tokens and does not reclaim jobs.
"""
import re
from collections.abc import Mapping
from types import MappingProxyType
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from .redis_job_queue import RedisQueue
from .orm_tools import sync_call

HEADERS={"Cache-Control":"private, no-store"}
COUNTS=("due","delayed","active","expired","terminal","total")


def validate_metrics(report):
    keys={"timestamp_ms","oldest_due_ms",*COUNTS}
    if not isinstance(report,dict) or set(report)!=keys or any(type(v) is not int or not 0<=v<=2**53-1 for v in report.values()):
        raise ValueError("Invalid Redis metrics")
    if sum(report[k] for k in COUNTS[:-1])!=report["total"]:
        raise ValueError("Inconsistent Redis metrics")
    if report["oldest_due_ms"]>report["timestamp_ms"] or report["due"]==0 and report["oldest_due_ms"]!=0:
        raise ValueError("Invalid due age")
    return dict(report)


def evaluate_metrics(report,*,max_expired=0,max_due=1000,max_due_ms=60000):
    report=validate_metrics(report)
    limits={"expired":max_expired,"due":max_due,"oldest_due_ms":max_due_ms}
    if any(type(v) is not int or not 0<=v<=2**53-1 for v in limits.values()):
        raise ValueError("Invalid Redis thresholds")
    exceeded=tuple(key for key,value in limits.items() if report[key]>value)
    return {"metrics":report,"healthy":not exceeded,"exceeded":exceeded}


def _registry(queues):
    if not isinstance(queues,Mapping) or not 1<=len(queues)<=100:
        raise ValueError("Invalid Redis queue registry")
    if any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}",k)
            or not isinstance(v,RedisQueue) for k,v in queues.items()):
        raise ValueError("Invalid Redis queue registry")
    if len({q.keys for q in queues.values()})!=len(queues):
        raise ValueError("Duplicate Redis queue storage")
    return MappingProxyType(dict(queues))


def redis_fleet_report(queues,actor,authorize,names,*,max_snapshot_skew_ms=None,**limits):
    if max_snapshot_skew_ms is not None and (type(max_snapshot_skew_ms) is not int or not 0<=max_snapshot_skew_ms<=86400000):raise ValueError('Invalid snapshot skew budget')
    registry=_registry(queues)
    if not isinstance(names,(tuple,list)) or not 1<=len(names)<=100 or any(not isinstance(n,str) for n in names):
        raise ValueError("Invalid selection")
    if len(set(names))!=len(names):raise ValueError("Duplicate queue selection")
    names=tuple(names)
    if actor is None or not callable(authorize) or any(
            name not in registry or sync_call(authorize,actor,"metrics",name,None) is not True for name in names):
        raise PermissionError("Redis report denied")
    # Validate thresholds before touching any backend.
    evaluate_metrics(dict.fromkeys(("timestamp_ms","oldest_due_ms",*COUNTS),0),**limits)
    rows={name:evaluate_metrics(registry[name].metrics(),**limits) for name in names}
    totals={key:sum(row["metrics"][key] for row in rows.values()) for key in COUNTS}
    result={"queues":rows,"totals":totals,"healthy":all(row["healthy"] for row in rows.values()),
            "oldest_due_ms":max(row["metrics"]["oldest_due_ms"] for row in rows.values())}
    if max_snapshot_skew_ms is not None:
        stamps=[row['metrics']['timestamp_ms'] for row in rows.values()]
        skew=max(stamps)-min(stamps)
        result.update(snapshot_min_ms=min(stamps),snapshot_max_ms=max(stamps),snapshot_skew_ms=skew,snapshot_consistent=skew<=max_snapshot_skew_ms)
        result['healthy']=result['healthy'] and result['snapshot_consistent']
    return result


def redis_reports_router(queues,current_user,authorize):
    registry=_registry(queues)
    if not callable(current_user) or not callable(authorize):raise TypeError("Authorization required")
    router=APIRouter(prefix="/horizon/redis")
    def guard(response,callback):
        response.headers.update(HEADERS)
        try:return callback()
        except PermissionError:raise HTTPException(403,"Report denied",headers=HEADERS) from None
        except ValueError:raise HTTPException(422,"Invalid report",headers=HEADERS) from None
        except Exception:raise HTTPException(503,"Redis report unavailable",headers=HEADERS) from None

    @router.get("/fleet")
    def fleet(response:Response,names:list[str]=Query(min_length=1,max_length=100),
              max_expired:int=Query(0,ge=0,le=1000000),max_due:int=Query(1000,ge=0,le=1000000),
              max_due_ms:int=Query(60000,ge=0,le=86400000),max_snapshot_skew_ms:int|None=Query(None,ge=0,le=86400000),user=Depends(current_user)):
        return guard(response,lambda:redis_fleet_report(registry,user,authorize,names,
            max_expired=max_expired,max_due=max_due,max_due_ms=max_due_ms,max_snapshot_skew_ms=max_snapshot_skew_ms))

    @router.get("/{name}/jobs/{identity}")
    def status(name:str,identity:str,response:Response,user=Depends(current_user)):
        def read():
            if user is None or name not in registry or sync_call(authorize,user,"status",name,identity) is not True:
                raise PermissionError("Report denied")
            if not re.fullmatch(r"[a-f0-9]{32}",identity):raise ValueError("Invalid job")
            row=registry[name].status(identity)
            if row is None:return None
            return {k:row[k] for k in ("name","state","attempts","maximum")}
        result=guard(response,read)
        if result is None:raise HTTPException(404,"Job not found",headers=HEADERS)
        return result
    return router
