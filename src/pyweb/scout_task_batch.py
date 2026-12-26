"""Monitor a bounded set of Meilisearch indexing tasks.

Every task read uses MeiliEngine.task, which enforces index ownership.
Timeout is a shared polling budget, not a transport cancellation deadline.
"""
from dataclasses import dataclass
import math
import time
from .scout import MeiliEngine
from .orm_tools import sync_call

TERMINAL=frozenset(("succeeded","failed","canceled"))
STATES=TERMINAL|{"enqueued","processing"}


def task_selection(identities):
    if not isinstance(identities,(tuple,list)) or not 1<=len(identities)<=100:
        raise ValueError("Invalid task inventory")
    ids=tuple(identities)
    if any(type(i) is not int or not 0<=i<2**63 for i in ids) or len(set(ids))!=len(ids):
        raise ValueError("Invalid or duplicate task")
    return ids


def _admit(engine,actor,authorize,identities):
    if not isinstance(engine,MeiliEngine) or not callable(authorize):
        raise TypeError("Engine and task policy required")
    ids=task_selection(identities)
    if actor is None or any(sync_call(authorize,actor,engine.index,i) is not True for i in ids):
        raise PermissionError("Task inventory denied")
    return ids


def _read(engine,identity):
    status=engine.task(identity)
    if status not in STATES:raise ValueError("Invalid task state")
    return status


def _report(ids,states,reason,polls):
    rows=tuple({"id":i,"state":states.get(i,"unobserved")} for i in ids)
    counts={k:sum(row["state"]==k for row in rows) for k in sorted(STATES|{"unobserved"})}
    return {"tasks":rows,"counts":counts,"reason":reason,"polls":polls,
            "complete":all(states.get(i) in TERMINAL for i in ids),
            "successful":all(states.get(i)=="succeeded" for i in ids)}


def task_statuses(engine,actor,authorize,identities):
    ids=_admit(engine,actor,authorize,identities)
    return _report(ids,{i:_read(engine,i) for i in ids},"snapshot",1)


def wait_tasks(engine,actor,authorize,identities,*,timeout=10,interval=.2,max_polls=100,
               stop_on_failure=False,clock=time.monotonic,sleep=time.sleep):
    ids=_admit(engine,actor,authorize,identities)
    if (type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=60
            or type(interval) not in (int,float) or not math.isfinite(interval) or not .01<=interval<=5
            or type(max_polls) is not int or not 1<=max_polls<=1000 or type(stop_on_failure) is not bool):
        raise ValueError("Invalid polling policy")
    start=clock();previous=start
    if type(start) not in (int,float) or not math.isfinite(start):raise ValueError("Invalid clock")
    def now():
        nonlocal previous
        value=clock()
        if type(value) not in (int,float) or not math.isfinite(value) or value<previous:
            raise ValueError("Invalid clock")
        previous=value
        return value
    deadline=start+timeout
    states={}
    for polls in range(1,max_polls+1):
        for i in ids:
            if states.get(i) in TERMINAL:continue
            if now()>=deadline:return _report(ids,states,"deadline",polls)
            # Reauthorize before each individual backend read.
            if sync_call(authorize,actor,engine.index,i) is not True:raise PermissionError("Task inventory denied")
            states[i]=_read(engine,i)
            if stop_on_failure and states[i] in ("failed","canceled"):
                return _report(ids,states,"failure",polls)
        if all(states.get(i) in TERMINAL for i in ids):return _report(ids,states,"complete",polls)
        remaining=deadline-now()
        if remaining<=0:return _report(ids,states,"deadline",polls)
        if polls<max_polls:sleep(min(interval,remaining))
    return _report(ids,states,"poll-budget",max_polls)
