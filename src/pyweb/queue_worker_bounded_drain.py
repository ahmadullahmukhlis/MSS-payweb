from time import monotonic
from math import isfinite

def drain(queue,*,max_iterations=100,max_seconds=30,clock=monotonic,cancelled=None):
    if type(max_iterations) is not int or not 1<=max_iterations<=10000 or type(max_seconds) not in (int,float) or not isfinite(max_seconds) or not 0<max_seconds<=3600 or not callable(clock) or (cancelled is not None and not callable(cancelled)):raise ValueError("Invalid drain bounds")
    started=clock()
    if type(started) not in (int,float) or not isfinite(started):raise ValueError("Invalid clock")
    previous=started
    processed=0
    for _ in range(max_iterations):
        if cancelled is not None:
            stop=cancelled()
            if type(stop) is not bool:raise ValueError("Invalid cancellation state")
            if stop:return {"iterations":processed,"reason":"cancelled"}
        now=clock()
        if type(now) not in (int,float) or not isfinite(now) or now<previous:raise ValueError("Invalid clock")
        previous=now
        if now-started>=max_seconds:return {"iterations":processed,"reason":"deadline"}
        if not queue.once():return {"iterations":processed,"reason":"idle"}
        processed+=1
    return {"iterations":processed,"reason":"limit"}

def validate_drain_bounds(max_iterations,max_seconds):
    import math
    if type(max_iterations) is not int or not 1<=max_iterations<=10000 or type(max_seconds) not in (int,float) or not math.isfinite(max_seconds) or not 0<max_seconds<=3600:raise ValueError("Invalid drain bounds")
    return max_iterations,max_seconds

def drain_until(queue,*,stop,max_iterations=100,max_seconds=30,clock=monotonic):
    validate_drain_bounds(max_iterations,max_seconds)
    if not callable(stop) or not callable(clock):raise TypeError("Callbacks required")
    start=clock()
    for count in range(max_iterations):
        if stop() is True:return {"iterations":count,"reason":"stopped"}
        if clock()-start>=max_seconds:return {"iterations":count,"reason":"deadline"}
        if not queue.once():return {"iterations":count,"reason":"idle"}
    return {"iterations":max_iterations,"reason":"limit"}

def drain_observed(queue,*,on_processed,max_iterations=100,max_seconds=30,clock=monotonic):
    if not callable(on_processed):raise TypeError("Observer required")
    class Observed:
        count=0
        def once(self):
            result=queue.once()
            if result:
                self.count+=1;on_processed(self.count)
            return result
    return drain_until(Observed(),stop=lambda:False,max_iterations=max_iterations,max_seconds=max_seconds,clock=clock)

def drain_with_elapsed(queue,*,max_iterations=100,max_seconds=30,clock=monotonic):
    start=clock()
    result=drain_until(queue,stop=lambda:False,max_iterations=max_iterations,max_seconds=max_seconds,clock=clock)
    return {**result,"elapsed_seconds":max(0,clock()-start)}

def is_idle(report):return report["reason"]=="idle"

def budget_exhausted(report):return report["reason"] in ("deadline","limit")

def require_idle(report):
    if not is_idle(report):raise RuntimeError("Queue drain did not reach idle")
    return report

def drain_summary(reports):
    from collections import Counter
    reports=tuple(reports)
    return {"runs":len(reports),"iterations":sum(r["iterations"] for r in reports),"reasons":dict(Counter(r["reason"] for r in reports))}

def drain_queue_set(queues,*,max_iterations=100,max_seconds=30,clock=monotonic):
    validate_drain_bounds(max_iterations,max_seconds)
    if not isinstance(queues,dict) or not 1<=len(queues)<=100:raise ValueError("Invalid queue selection")
    started=clock();remaining=max_iterations;reports={}
    for name,queue in queues.items():
        seconds=max_seconds-(clock()-started)
        if remaining<=0 or seconds<=0:break
        report=drain_until(queue,stop=lambda:False,max_iterations=remaining,max_seconds=seconds,clock=clock)
        reports[name]=report;remaining-=report["iterations"]
    return {"reports":reports,"unvisited":tuple(n for n in queues if n not in reports)}

def drain_rate(report):
    elapsed=report["elapsed_seconds"]
    return report["iterations"]/elapsed if elapsed>0 else None
