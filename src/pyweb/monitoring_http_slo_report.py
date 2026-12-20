"""Aggregate bounded ResponseMetrics records into availability indicators."""
from itertools import islice
from math import isfinite

def availability_report(records,*,target=.999,maximum=10000):
    if type(target) not in (int,float) or not isfinite(target) or not 0<=target<=1 or type(maximum) is not int or not 1<=maximum<=100000:
        raise ValueError("Invalid availability policy")
    rows=list(islice(records,maximum+1))
    if len(rows)>maximum: raise ValueError("Record budget exceeded")
    ok=errors=incomplete=0
    for row in rows:
        if not isinstance(row,dict) or type(row.get("completed")) is not bool: raise ValueError("Invalid response record")
        status=row.get("status")
        if status is not None and (type(status) is not int or not 100<=status<=599): raise ValueError("Invalid status")
        if not row["completed"] or status is None: incomplete+=1
        elif status>=500: errors+=1
        else: ok+=1
    count=len(rows)
    ratio=ok/count if count else None
    return {"count":count,"successful":ok,"server_errors":errors,"incomplete":incomplete,"availability":ratio,"ready":ratio is not None and ratio>=target}
