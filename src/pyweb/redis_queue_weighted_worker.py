"""Weighted named-queue worker, with bounded admission and graceful stop.

A local scheduling policy, not a distributed Horizon autoscaler. Deadlines
are checked between jobs. Running synchronous callbacks are not interrupted.
"""
import math
from collections.abc import Mapping
from time import monotonic
from .redis_job_queue import RedisQueue,_label,_integer
from .orm_tools import sync_call

OUTCOMES=("completed","failed","lease_lost")


def weighted_cycle(queues,weights):
    if not isinstance(queues,Mapping) or not 1<=len(queues)<=100 or not isinstance(weights,Mapping) or set(weights)!=set(queues):
        raise ValueError("Invalid queue selection")
    if any(not isinstance(q,RedisQueue) for q in queues.values()):
        raise TypeError("Expected RedisQueue")
    if len({q.keys for q in queues.values()})!=len(queues):
        raise ValueError("Duplicate queue storage")
    for name,weight in weights.items():
        _label(name);_integer(weight,1,100)
    if sum(weights.values())>1000:
        raise ValueError("Weighted cycle exceeds budget")
    # Interleave queues instead of serving all high-weight jobs consecutively.
    return tuple(name for i in range(max(weights.values())) for name in queues if weights[name]>i)


def run_weighted_worker(queues,weights,stop,*,max_jobs=1000,max_seconds=3600,
                        idle_seconds=1,retry_delay=0,stop_when_idle=False,clock=monotonic,processors=None):
    if not isinstance(queues,Mapping) or not isinstance(weights,Mapping):
        raise ValueError("Invalid worker registry")
    queues=dict(queues);weights=dict(weights)
    cycle=weighted_cycle(queues,weights)
    if processors is None:processors={name:q.work_once for name,q in queues.items()}
    elif not isinstance(processors,Mapping) or set(processors)!=set(queues) or any(not callable(p) for p in processors.values()):
        raise ValueError("Invalid processor inventory")
    processors=dict(processors)
    _integer(max_jobs,1,1000000);_integer(max_seconds,1,86400)
    _integer(retry_delay,0,365*86400)
    if type(idle_seconds) not in (int,float) or not math.isfinite(idle_seconds) or not 0<idle_seconds<=60 or type(stop_when_idle) is not bool:
        raise ValueError("Invalid idle policy")
    start=clock();previous=start
    if type(start) not in (int,float) or not math.isfinite(start):raise ValueError("Invalid worker clock")
    def now():
        nonlocal previous
        value=clock()
        if type(value) not in (int,float) or not math.isfinite(value) or value<previous:
            raise ValueError("Invalid worker clock")
        previous=value
        return value
    deadline=start+max_seconds
    counts={name:dict.fromkeys(OUTCOMES,0) for name in queues}
    jobs=0;index=0;idle=set()
    while True:
        if stop.is_set():reason="signal";break
        if jobs>=max_jobs:reason="jobs";break
        if now()>=deadline:reason="deadline";break
        name=cycle[index];index=(index+1)%len(cycle)
        if name in idle:
            continue
        result=sync_call(processors[name],retry_delay=retry_delay)
        if result is None:
            idle.add(name)
            if len(idle)==len(queues):
                if stop_when_idle:reason="idle";break
                stop.wait(min(idle_seconds,max(0,deadline-now())))
                idle.clear()
            continue
        if not isinstance(result,dict) or result.get("outcome") not in OUTCOMES:
            raise RuntimeError("Invalid queue worker result")
        counts[name][result["outcome"]]+=1
        jobs+=1
        # Empty queues are eligible again after another job completes.
        idle.clear()
    return {"reason":reason,"jobs":jobs,"queues":counts,
            "totals":{state:sum(row[state] for row in counts.values()) for state in OUTCOMES}}
