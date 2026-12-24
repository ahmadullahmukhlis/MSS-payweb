"""Explicit Redis queue CLI; SQL queues remain the default.

Expose an initialized RedisQueue as app.redis_queue, or a mapping of
named RedisQueue instances as app.redis_queues. No implicit fallback to SQL.
"""
import json
import re
import signal
from contextlib import contextmanager
from threading import Event
from time import monotonic
from .orm_tools import sync_call


def configure_redis_queue(sub):
    commands={
        "work":"Run a bounded Redis worker",
        "once":"Process at most one Redis job",
        "dispatch":"Dispatch a Redis job",
        "stats":"Show Redis queue counts",
        "status":"Show one Redis job status",
        "recover":"Recover expired Redis job leases",
        "cancel":"Cancel a pending Redis job",
        "retry":"Retry a failed Redis job",
        "purge":"Remove old terminal Redis records",
    }
    for name,description in commands.items():
        p=sub.add_parser("queue:redis-"+name,help=description)
        p.add_argument("--queue",default="default")
        if name in ("cancel","retry","purge"):p.add_argument("--yes",action="store_true")
        if name in ("status","cancel","retry"):p.add_argument("id")
        if name=="dispatch":
            p.add_argument("name")
            p.add_argument("--payload",default="null")
        if name in ("dispatch","retry"):p.add_argument("--delay",type=int,default=0)
        if name in ("once","work"):p.add_argument("--retry-delay",type=int,default=0)
        if name=="work":
            p.add_argument("--max-jobs",type=int,default=1000)
            p.add_argument("--max-seconds",type=int,default=3600)
            p.add_argument("--idle-seconds",type=float,default=1)
            p.add_argument("--stop-when-idle",action="store_true")
        if name in ("recover","purge"):p.add_argument("--limit",type=int,default=100)
        if name=="purge":p.add_argument("--older-than",type=int,default=86400)


def select_redis_queue(app,name):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}",name):
        raise ValueError("Invalid Redis queue name")
    from .redis_job_queue import RedisQueue
    registry=getattr(app,"redis_queues",None)
    if registry is not None:
        from collections.abc import Mapping
        if not isinstance(registry,Mapping):raise ValueError("Invalid Redis queue registry")
        queue=registry.get(name)
    else:
        queue=getattr(app,"redis_queue",None) if name=="default" else None
    if not isinstance(queue,RedisQueue):raise ValueError("Configure the selected Redis queue on the application")
    return queue


@contextmanager
def stop_signals():
    stop=Event()
    previous={}
    try:
        for sig in (signal.SIGINT,signal.SIGTERM):
            previous[sig]=signal.signal(sig,lambda *_:stop.set())
        yield stop
    finally:
        for sig,handler in previous.items():signal.signal(sig,handler)


def run_worker(queue,stop,*,max_jobs=1000,max_seconds=3600,idle_seconds=1,
               retry_delay=0,stop_when_idle=False,clock=monotonic):
    import math
    if (type(max_jobs) is not int or not 1<=max_jobs<=1000000
            or type(max_seconds) is not int or not 1<=max_seconds<=86400
            or type(idle_seconds) not in (int,float) or not math.isfinite(idle_seconds)
            or not 0<idle_seconds<=60 or type(retry_delay) is not int
            or not 0<=retry_delay<=365*86400 or type(stop_when_idle) is not bool):
        raise ValueError("Invalid Redis worker bounds")
    start=clock()
    if type(start) not in (int,float) or not math.isfinite(start):raise ValueError("Invalid clock")
    deadline=start+max_seconds
    previous=start
    counts={"completed":0,"failed":0,"lease_lost":0}
    while True:
        if stop.is_set():reason="signal";break
        if sum(counts.values())>=max_jobs:reason="jobs";break
        now=clock()
        if type(now) not in (int,float) or not math.isfinite(now) or now<previous:
            raise ValueError("Invalid clock")
        previous=now
        if now>=deadline:reason="deadline";break
        result=sync_call(queue.work_once,retry_delay=retry_delay)
        if result is None:
            if stop_when_idle:reason="idle";break
            stop.wait(min(idle_seconds,max(0,deadline-clock())))
            continue
        if not isinstance(result,dict) or result.get("outcome") not in counts:
            raise RuntimeError("Invalid Redis worker result")
        counts[result["outcome"]]+=1
    return {"reason":reason,"jobs":sum(counts.values()),**counts}


def run_redis_queue(app,args):
    queue=select_redis_queue(app,args.queue)
    action=args.command.removeprefix("queue:redis-")
    if action=="work":
        with stop_signals() as stop:
            result=run_worker(queue,stop,max_jobs=args.max_jobs,max_seconds=args.max_seconds,
                idle_seconds=args.idle_seconds,retry_delay=args.retry_delay,stop_when_idle=args.stop_when_idle)
    elif action=="once":result=queue.work_once(retry_delay=args.retry_delay)
    elif action=="dispatch":
        if len(args.payload.encode("utf-8"))>1048576:raise ValueError("Payload exceeds budget")
        from .redis_broadcast import _unique_pairs,_invalid_constant,_finite_float
        result={"id":queue.dispatch(args.name,json.loads(args.payload,object_pairs_hook=_unique_pairs,
                    parse_constant=_invalid_constant,parse_float=_finite_float),delay=args.delay)}
    elif action=="stats":result=queue.stats()
    elif action=="status":result=queue.status(args.id)
    elif action=="recover":result={"recovered":queue.recover(limit=args.limit)}
    elif action in ("cancel","retry","purge"):
        if args.yes is not True:raise PermissionError("Explicit --yes required")
        if action=="cancel":result={"changed":queue.cancel(args.id)}
        elif action=="retry":result={"changed":queue.retry(args.id,confirmed=True,delay=args.delay)}
        else:result={"purged":queue.purge(older_than=args.older_than,limit=args.limit,confirmed=True)}
    else:raise ValueError("Unknown Redis queue command")
    print(json.dumps(result,sort_keys=True))
    return int(result is None and action=="status" or isinstance(result,dict) and result.get("changed") is False)
