"""Aggregate correlated diagnostic events without exposing sensitive payloads."""
import re
from sqlalchemy import select,func
from .watchers import WatcherEntry
from .watcher_hooks import ACTIONS
from .orm_tools import sync_call

def trace_summary(db, actor, correlation, authorize):
    if not isinstance(correlation,str) or not re.fullmatch(r"[a-f0-9]{32}",correlation):
        raise ValueError("Invalid correlation")
    if actor is None or not callable(authorize) or sync_call(authorize,actor,correlation) is not True:
        raise PermissionError("Trace access denied")
    with db.transaction() as s:
        rows=s.execute(select(WatcherEntry.kind,WatcherEntry.outcome,func.count(),
                func.sum(WatcherEntry.duration_ms),func.max(WatcherEntry.duration_ms))
            .where(WatcherEntry.correlation==correlation,WatcherEntry.kind.in_(tuple(ACTIONS)),
                   WatcherEntry.outcome.in_(("ok","error")))
            .group_by(WatcherEntry.kind,WatcherEntry.outcome)
            .order_by(WatcherEntry.kind,WatcherEntry.outcome)).all()
    return {"correlation":correlation,"events":sum(row[2] for row in rows),
            "errors":sum(row[2] for row in rows if row[1]=="error"),
            "groups":[{"kind":kind,"outcome":outcome,"events":count,
                       "total_duration_ms":int(total or 0),"max_duration_ms":maximum}
                      for kind,outcome,count,total,maximum in rows]}


def trace_summaries(db,actor,correlations,authorize,*,start=None,end=None,kinds=None):
    """Aggregate only explicitly authorized correlations; omit event payloads.

    The optional time window is inclusive at the start, exclusive at the end.
    Empty or unmatched correlations retain their own zero-count summary.
    """
    if (not isinstance(correlations,(tuple,list)) or not 1<=len(correlations)<=100
            or any(not isinstance(c,str) or not re.fullmatch(r"[a-f0-9]{32}",c) for c in correlations)
            or len(set(correlations))!=len(correlations)):
        raise ValueError("Invalid correlation inventory")
    correlations=tuple(correlations)
    if kinds is None:
        kinds=tuple(ACTIONS)
    if (not isinstance(kinds,(tuple,list)) or not 1<=len(kinds)<=len(ACTIONS)
            or any(not isinstance(k,str) or k not in ACTIONS for k in kinds)
            or len(set(kinds))!=len(kinds)):
        raise ValueError("Invalid watcher selection")
    if (any(v is not None and (type(v) is not int or not 0<=v<2**63) for v in (start,end))
            or start is not None and end is not None and start>=end):
        raise ValueError("Invalid trace window")
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,c) is not True for c in correlations):
        raise PermissionError("Trace access denied")
    result={c:{"correlation":c,"events":0,"errors":0,"groups":[]} for c in correlations}
    stmt=select(WatcherEntry.correlation,WatcherEntry.kind,WatcherEntry.outcome,func.count(),
                func.sum(WatcherEntry.duration_ms),func.max(WatcherEntry.duration_ms)).where(
                    WatcherEntry.correlation.in_(correlations),WatcherEntry.kind.in_(kinds),
                    WatcherEntry.outcome.in_(("ok","error")))
    if start is not None:stmt=stmt.where(WatcherEntry.recorded>=start)
    if end is not None:stmt=stmt.where(WatcherEntry.recorded<end)
    stmt=stmt.group_by(WatcherEntry.correlation,WatcherEntry.kind,WatcherEntry.outcome).order_by(
        WatcherEntry.correlation,WatcherEntry.kind,WatcherEntry.outcome)
    with db.transaction() as session:
        for correlation,kind,outcome,count,total,maximum in session.execute(stmt):
            row=result[correlation]
            row["events"]+=count
            if outcome=="error":row["errors"]+=count
            row["groups"].append({"kind":kind,"outcome":outcome,"events":count,
                                  "total_duration_ms":int(total or 0),"max_duration_ms":maximum})
    return result


def trace_summary_rollup(db,actor,correlations,authorize,**options):
    """Aggregate authorized trace summaries by watcher kind and outcome."""
    rows=trace_summaries(db,actor,correlations,authorize,**options)
    groups={}
    for row in rows.values():
        for group in row["groups"]:
            key=(group["kind"],group["outcome"])
            item=groups.setdefault(key,{"kind":key[0],"outcome":key[1],"events":0,
                                         "total_duration_ms":0,"max_duration_ms":None})
            item["events"]+=group["events"]
            item["total_duration_ms"]+=group["total_duration_ms"]
            value=group["max_duration_ms"]
            if value is not None and (item["max_duration_ms"] is None or value>item["max_duration_ms"]):
                item["max_duration_ms"]=value
    events=sum(row["events"] for row in rows.values())
    errors=sum(row["errors"] for row in rows.values())
    return {"correlations":len(rows),"nonempty":sum(row["events"]>0 for row in rows.values()),
            "events":events,"errors":errors,"error_rate":errors/events if events else None,
            "groups":[groups[key] for key in sorted(groups)]}
