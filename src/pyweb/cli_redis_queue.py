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
        "weighted-work":"Run weighted named queues",
        "once":"Process at most one Redis job",
        "dispatch":"Dispatch a Redis job",
        "batch-dispatch":"Preview or submit a JSON batch",
        "inventory":"List private queue job metadata",
        "schedule-status":"Read pending job schedules",
        "schedule-plan":"Review or apply a reschedule plan",
        "transition-plan":"Review or apply a state transition plan",
        "stats":"Show Redis queue counts",
        "metrics":"Show server-clock backlog metrics",
        "history":"Show recorded processing attempts",
        "health":"Check Redis queue health thresholds",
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
            payload=p.add_mutually_exclusive_group()
            payload.add_argument("--payload",default="null")
            payload.add_argument("--payload-file")
            p.add_argument("--idempotency-key")
        if name=="batch-dispatch":
            p.add_argument("--payload-file",required=True)
            p.add_argument("--yes",action="store_true",help="Submit instead of preview")
        if name=="inventory":
            p.add_argument("--state",choices=("pending","running","terminal"),default="pending")
            p.add_argument("--offset",type=int,default=0)
            p.add_argument("--limit",type=int,default=50)
        if name=="schedule-status":
            p.add_argument("identities",nargs="+")
        if name in ("schedule-plan","transition-plan"):
            p.add_argument("--payload-file",required=True)
            p.add_argument("--digest")
            p.add_argument("--yes",action="store_true")
        if name=="history":p.add_argument("--minutes",type=int,default=60)
        if name=="health":
            p.add_argument("--max-expired",type=int,default=0)
            p.add_argument("--max-due",type=int,default=1000)
            p.add_argument("--max-due-ms",type=int,default=60000)
        if name in ("dispatch","retry"):p.add_argument("--delay",type=int,default=0)
        if name in ("once","work","weighted-work"):p.add_argument("--retry-delay",type=int,default=0)
        if name in ("once","work","weighted-work"):
            p.add_argument("--telemetry",action="store_true")
            p.add_argument("--renew",action="store_true")
            p.add_argument("--renew-interval",type=float)
            p.add_argument("--max-renew-seconds",type=int,default=3600)
        if name=="weighted-work":
            p.add_argument("--weight",action="append",required=True,help="Queue name and weight, e.g. mail=3")
        if name in ("work","weighted-work"):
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
               retry_delay=0,stop_when_idle=False,clock=monotonic,processor=None):
    import math
    if (type(max_jobs) is not int or not 1<=max_jobs<=1000000
            or type(max_seconds) is not int or not 1<=max_seconds<=86400
            or type(idle_seconds) not in (int,float) or not math.isfinite(idle_seconds)
            or not 0<idle_seconds<=60 or type(retry_delay) is not int
            or not 0<=retry_delay<=365*86400 or type(stop_when_idle) is not bool):
        raise ValueError("Invalid Redis worker bounds")
    if processor is not None and not callable(processor):raise TypeError("Expected processor")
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
        result=sync_call(queue.work_once if processor is None else processor,retry_delay=retry_delay)
        if result is None:
            if stop_when_idle:reason="idle";break
            stop.wait(min(idle_seconds,max(0,deadline-clock())))
            continue
        if not isinstance(result,dict) or result.get("outcome") not in counts:
            raise RuntimeError("Invalid Redis worker result")
        counts[result["outcome"]]+=1
    return {"reason":reason,"jobs":sum(counts.values()),**counts}


def read_dispatch_payload(args):
    """Read a bounded local JSON input without following a final symlink."""
    import os
    import stat
    maximum=1048576
    if args.payload_file is None:
        raw=args.payload.encode("utf-8")
    else:
        flags=os.O_RDONLY|getattr(os,"O_NONBLOCK",0)|getattr(os,"O_NOFOLLOW",0)
        try:
            if os.path.islink(args.payload_file):raise ValueError("Payload symlink not allowed")
            fd=os.open(args.payload_file,flags)
            with os.fdopen(fd,"rb") as stream:
                info=os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_size>maximum:
                    raise ValueError("Invalid payload file")
                raw=stream.read(maximum+1)
        except OSError:raise ValueError("Cannot read payload file") from None
    if len(raw)>maximum:raise ValueError("Payload exceeds budget")
    from .redis_broadcast import _unique_pairs,_invalid_constant,_finite_float
    try:
        return json.loads(raw.decode("utf-8"),object_pairs_hook=_unique_pairs,
                          parse_constant=_invalid_constant,parse_float=_finite_float)
    except (ValueError,UnicodeError,RecursionError):
        raise ValueError("Invalid JSON payload") from None


def run_redis_queue(app,args):
    action=args.command.removeprefix("queue:redis-")
    if action=="weighted-work":
        from .cli_redis_workers import weighted_command
        with stop_signals() as stop:result=weighted_command(app,args,stop)
        print(json.dumps(result,sort_keys=True))
        return 0
    queue=select_redis_queue(app,args.queue)
    if action in ("batch-dispatch","inventory","schedule-status","schedule-plan","transition-plan"):
        from .cli_redis_plans import run_plan_command
        result,code=run_plan_command(queue,args,action)
        print(json.dumps(result,sort_keys=True))
        return code
    if action in ("work","once"):
        from .cli_redis_workers import worker_processor
        processor=worker_processor(queue,args)
    if action=="work":
        with stop_signals() as stop:
            result=run_worker(queue,stop,max_jobs=args.max_jobs,max_seconds=args.max_seconds,
                idle_seconds=args.idle_seconds,retry_delay=args.retry_delay,stop_when_idle=args.stop_when_idle,processor=processor)
    elif action=="once":result=processor(retry_delay=args.retry_delay)
    elif action=="dispatch":
        payload=read_dispatch_payload(args)
        if args.idempotency_key is None:
            result={"id":queue.dispatch(args.name,payload,delay=args.delay)}
        else:
            from .redis_queue_idempotent import dispatch_idempotent
            receipt=dispatch_idempotent(queue,args.name,payload,key=args.idempotency_key,delay=args.delay)
            result={"id":receipt.id,"created":receipt.created}
    elif action=="stats":result=queue.stats()
    elif action=="history":
        from .redis_worker_history import RedisWorkerHistory
        result=RedisWorkerHistory(queue).report(minutes=args.minutes)
    elif action=="metrics":
        from .horizon_redis_reports import validate_metrics
        result=validate_metrics(queue.metrics())
    elif action=="health":
        from .horizon_redis_reports import evaluate_metrics,COUNTS
        limits=dict(max_expired=args.max_expired,max_due=args.max_due,max_due_ms=args.max_due_ms)
        evaluate_metrics(dict.fromkeys(("timestamp_ms","oldest_due_ms",*COUNTS),0),**limits)
        result=evaluate_metrics(queue.metrics(),**limits)
    elif action=="status":result=queue.status(args.id)
    elif action=="recover":result={"recovered":queue.recover(limit=args.limit)}
    elif action in ("cancel","retry","purge"):
        if args.yes is not True:raise PermissionError("Explicit --yes required")
        if action=="cancel":result={"changed":queue.cancel(args.id)}
        elif action=="retry":result={"changed":queue.retry(args.id,confirmed=True,delay=args.delay)}
        else:result={"purged":queue.purge(older_than=args.older_than,limit=args.limit,confirmed=True)}
    else:raise ValueError("Unknown Redis queue command")
    print(json.dumps(result,sort_keys=True))
    return int((action=="status" and result is None) or (action=="health" and not result["healthy"]) or (isinstance(result,dict) and result.get("changed") is False))
