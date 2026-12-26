"""Opt-in synchronous Redis worker with bounded lease renewal.

The handler runs on its calling thread; a dedicated thread only renews
the lease. Redis clients must support concurrent calls and bounded socket
timeouts. Loss of ownership cannot interrupt a handler or undo its effects.
"""
import math
from threading import Event,Thread
from time import monotonic
from .redis_job_queue import RedisQueue,_integer
from .orm_tools import sync_call


def _policy(queue,interval,maximum,retry_delay,recovery_limit):
    if not isinstance(queue,RedisQueue):raise TypeError("Expected RedisQueue")
    if interval is None:interval=min(30,queue.lease_ms/3000)
    if type(interval) not in (int,float) or not math.isfinite(interval) or not .01<=interval<queue.lease_ms/2000:
        raise ValueError("Renewal interval must be shorter than half the lease")
    _integer(maximum,1,86400)
    _integer(retry_delay,0,365*86400)
    _integer(recovery_limit,1,1000)
    return interval


def work_once_renewed(queue,*,interval=None,max_renew_seconds=3600,retry_delay=0,recovery_limit=100):
    interval=_policy(queue,interval,max_renew_seconds,retry_delay,recovery_limit)
    job=queue.claim(recovery_limit=recovery_limit)
    if job is None:return None
    stop=Event()
    lost=Event()
    reasons=[]
    deadline=monotonic()+max_renew_seconds
    renewals=0

    def heartbeat():
        nonlocal renewals
        while not stop.wait(min(interval,max(0,deadline-monotonic()))):
            if monotonic()>=deadline:
                reasons.append("renewal_budget")
                lost.set()
                return
            try:owned=queue.renew(job)
            except Exception:
                reasons.append("renewal_unknown")
                lost.set()
                return
            if owned is not True:
                reasons.append("ownership_lost")
                lost.set()
                return
            renewals+=1

    worker=Thread(target=heartbeat,name="pyweb-redis-lease-renewal",daemon=True)
    worker.start()
    failed=False
    try:
        try:sync_call(queue.handlers[job.name],job.payload,job)
        except Exception:failed=True
    finally:
        stop.set()
        # Never race acknowledgement against a renewal still in flight.
        worker.join()
    result={"id":job.id,"renewals":renewals}
    if lost.is_set() or monotonic()>=deadline:
        return {**result,"outcome":"lease_lost","reason":reasons[0] if reasons else "renewal_budget"}
    try:
        owned=queue.fail(job,delay=retry_delay) if failed else queue.acknowledge(job)
    except Exception:
        return {**result,"outcome":"lease_lost","reason":"finalization_unknown"}
    if owned is not True:
        return {**result,"outcome":"lease_lost","reason":"ownership_lost"}
    return {**result,"outcome":"failed" if failed else "completed"}
