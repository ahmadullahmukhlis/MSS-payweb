"""CLI binding for existing Redis worker policies."""
from .redis_job_queue import _label,_integer
from .redis_queue_renewed_worker import _policy,work_once_renewed
from .redis_queue_weighted_worker import run_weighted_worker,weighted_cycle


def parse_weights(values):
    if not isinstance(values,(tuple,list)) or not 1<=len(values)<=100:
        raise ValueError("Invalid weight inventory")
    weights={}
    for value in values:
        if not isinstance(value,str) or len(value)>105 or value.count("=")!=1:
            raise ValueError("Expected queue=weight")
        name,raw=value.split("=")
        _label(name)
        if name in weights or not raw.isascii() or not raw.isdecimal() or len(raw)>3:
            raise ValueError("Invalid or duplicate queue weight")
        weights[name]=_integer(int(raw),1,100)
    if sum(weights.values())>1000:raise ValueError("Weighted cycle exceeds budget")
    return weights


def worker_processor(queue,args):
    renew=getattr(args,"renew",False)
    interval=getattr(args,"renew_interval",None)
    maximum=getattr(args,"max_renew_seconds",3600)
    if not renew:
        if interval is not None or maximum!=3600:raise ValueError("Renewal options require --renew")
        processor=queue.work_once
        if getattr(args,"telemetry",False):
            from .redis_worker_history import observed_processor
            processor=observed_processor(queue,processor)
        return processor
    interval=_policy(queue,interval,maximum,args.retry_delay,100)
    def process(*,retry_delay):
        return work_once_renewed(queue,interval=interval,max_renew_seconds=maximum,retry_delay=retry_delay)
    if getattr(args,"telemetry",False):
        from .redis_worker_history import observed_processor
        return observed_processor(queue,process)
    return process


def weighted_command(app,args,stop):
    from .cli_redis_queue import select_redis_queue
    weights=parse_weights(args.weight)
    if args.queue!="default":raise ValueError("Select weighted queues using --weight")
    queues={name:select_redis_queue(app,name) for name in weights}
    weighted_cycle(queues,weights)
    processors={name:worker_processor(q,args) for name,q in queues.items()}
    return run_weighted_worker(queues,weights,stop,max_jobs=args.max_jobs,max_seconds=args.max_seconds,
        idle_seconds=args.idle_seconds,retry_delay=args.retry_delay,stop_when_idle=args.stop_when_idle,
        processors=processors)
