from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
import time
from math import isfinite

def readiness(db,*,clock=time.monotonic,max_elapsed_ms=None):
    if not callable(clock) or (max_elapsed_ms is not None and (type(max_elapsed_ms) not in (int,float) or not 0<=max_elapsed_ms<=86400000)):raise ValueError("Invalid readiness policy")
    def stamp():
        try:
            value=clock()
            if type(value) in (int,float) and isfinite(value):return value
        except Exception:pass
        return None
    started=stamp()
    try:
        with db.engine.connect() as connection:
            ready=connection.scalar(text("SELECT 1"))==1
    except SQLAlchemyError:
        ready=False
    ended=stamp()
    elapsed=None
    if started is not None and ended is not None:
        try:
            value=max(0,ended-started)*1000
            if isfinite(value):elapsed=round(value,3)
        except (OverflowError,ValueError):pass
    if max_elapsed_ms is not None:
        ready=ready and elapsed is not None and elapsed<=max_elapsed_ms
    return {"ready":ready,"elapsed_ms":elapsed}

def readiness_validate_report(row):
    if not isinstance(row,dict) or set(row)!={'ready','elapsed_ms'} or type(row['ready']) is not bool: raise ValueError('Invalid readiness result')
    v=row['elapsed_ms']
    if v is not None and (type(v) not in (int,float) or not isfinite(v) or v<0): raise ValueError('Invalid elapsed time')
    return dict(row)

def readiness_inventory(rows):
    if not isinstance(rows,dict) or not 1<=len(rows)<=100 or any(not isinstance(k,str) or not k for k in rows): raise ValueError('Invalid fleet')
    return {k:readiness_validate_report(v) for k,v in rows.items()}

def readiness_probe_fleet(databases,*,clock=time.monotonic,max_elapsed_ms=None):
    if not isinstance(databases,dict) or not 1<=len(databases)<=100 or any(not isinstance(k,str) or not k or not hasattr(v,'engine') for k,v in databases.items()): raise ValueError('Invalid fleet')
    return {k:readiness(v,clock=clock,max_elapsed_ms=max_elapsed_ms) for k,v in databases.items()}

def readiness_failures(rows):
    return tuple(sorted(k for k,v in readiness_inventory(rows).items() if not v['ready']))

def readiness_require_fleet(rows):
    rows=readiness_inventory(rows)
    if readiness_failures(rows): raise RuntimeError('Database fleet not ready')
    return rows

def readiness_latency_budget(rows,maximum):
    if type(maximum) not in (int,float) or not isfinite(maximum) or maximum<0: raise ValueError('Invalid latency budget')
    rows=readiness_inventory(rows)
    return tuple(sorted(k for k,v in rows.items() if v['elapsed_ms'] is None or v['elapsed_ms']>maximum))

def readiness_fleet_report(rows):
    rows=readiness_inventory(rows);failed=readiness_failures(rows)
    return {'count':len(rows),'ready':not failed,'failed':failed,'peak_ms':max((v['elapsed_ms'] for v in rows.values() if v['elapsed_ms'] is not None),default=None)}

def readiness_transitions(before,after):
    a,b=map(readiness_inventory,(before,after));common=a.keys()&b.keys()
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'regressed':tuple(sorted(k for k in common if a[k]['ready'] and not b[k]['ready'])),'recovered':tuple(sorted(k for k in common if not a[k]['ready'] and b[k]['ready']))}

def readiness_require_quorum(rows,minimum):
    rows=readiness_inventory(rows)
    if type(minimum) is not int or not 1<=minimum<=len(rows): raise ValueError('Invalid quorum')
    ready=tuple(sorted(k for k,v in rows.items() if v['ready']))
    if len(ready)<minimum: raise RuntimeError('Database quorum unavailable')
    return ready

def readiness_gate(databases,operation,*,minimum=None,**options):
    from .orm_tools import sync_call
    if not callable(operation): raise TypeError('Expected operation')
    rows=readiness_probe_fleet(databases,**options)
    ready=readiness_require_quorum(rows,len(rows) if minimum is None else minimum)
    return sync_call(operation,ready)
