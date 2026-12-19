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
