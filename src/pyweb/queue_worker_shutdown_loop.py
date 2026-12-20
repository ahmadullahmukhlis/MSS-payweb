from time import sleep

def work_until(queue,stop,*,idle_seconds=1,pause=sleep,max_iterations=None,max_polls=None):
    if not callable(stop) or not callable(pause) or type(idle_seconds) not in (int,float) or not 0<idle_seconds<=60:raise ValueError("Invalid worker configuration")
    for value in (max_iterations,max_polls):
        if value is not None and (type(value) is not int or not 1<=value<=1000000):raise ValueError("Invalid worker budget")
    iterations=polls=0
    while not stop():
        if max_polls is not None and polls>=max_polls:break
        polls+=1
        if queue.once():
            iterations+=1
            if max_iterations is not None and iterations>=max_iterations:break
        elif (max_polls is None or polls<max_polls) and not stop():pause(idle_seconds)
    return iterations

def validate_worker_limits(max_polls,max_jobs,idle_seconds):
    import math
    if type(max_polls) is not int or not 1<=max_polls<=100000 or type(max_jobs) is not int or not 1<=max_jobs<=max_polls or type(idle_seconds) not in (int,float) or not math.isfinite(idle_seconds) or not 0<idle_seconds<=60:raise ValueError("Invalid worker limits")
    return max_polls,max_jobs,idle_seconds

def stop_requested(stop):
    if not callable(stop):raise TypeError("Stop callback required")
    value=stop()
    if type(value) is not bool:raise ValueError("Stop callback must return bool")
    return value

def run_bounded(queue,stop,*,max_polls=100,max_jobs=100,idle_seconds=1,pause=sleep):
    validate_worker_limits(max_polls,max_jobs,idle_seconds)
    if not callable(pause):raise TypeError("Pause callback required")
    polls=jobs=idle=0
    while polls<max_polls and jobs<max_jobs:
        if stop_requested(stop):return {"polls":polls,"jobs":jobs,"idle":idle,"reason":"stop"}
        polls+=1
        if queue.once():jobs+=1
        else:
            idle+=1
            if stop_requested(stop):return {"polls":polls,"jobs":jobs,"idle":idle,"reason":"stop"}
            if polls<max_polls:pause(idle_seconds)
    return {"polls":polls,"jobs":jobs,"idle":idle,"reason":"jobs" if jobs>=max_jobs else "polls"}

def run_until_idle(queue,stop,*,max_jobs=100):
    if type(max_jobs) is not int or not 1<=max_jobs<=100000:raise ValueError("Invalid job budget")
    jobs=0
    while jobs<max_jobs:
        if stop_requested(stop):return {"jobs":jobs,"reason":"stop"}
        if not queue.once():return {"jobs":jobs,"reason":"idle"}
        jobs+=1
    return {"jobs":jobs,"reason":"jobs"}

def combine_stop(*checks):
    if not 1<=len(checks)<=32 or any(not callable(c) for c in checks):raise ValueError("Invalid stop checks")
    return lambda:any(stop_requested(c) for c in checks)

def deadline_stop(seconds,*,clock):
    import math
    if type(seconds) not in (int,float) or not 0<seconds<=86400 or not math.isfinite(seconds):raise ValueError("Invalid duration")
    start=clock()
    if not math.isfinite(start):raise ValueError("Invalid clock")
    return lambda:clock()-start>=seconds

def worker_report(result):
    polls,jobs,idle=(result[k] for k in ("polls","jobs","idle"))
    if any(type(v) is not int or v<0 for v in (polls,jobs,idle)) or jobs+idle!=polls:raise ValueError("Invalid worker counts")
    return {**result,"utilization":jobs/polls if polls else 0.0}

def run_timed(queue,stop,*,clock,**options):
    start=clock();result=run_bounded(queue,stop,**options);elapsed=clock()-start
    if elapsed<0:raise ValueError("Invalid clock")
    return {**worker_report(result),"seconds":elapsed}

def require_idle(result):
    if result.get("reason")!="idle":raise RuntimeError("Worker did not reach idle")
    return result

def drain_checked(queue,stop,*,max_jobs=100):
    return require_idle(run_until_idle(queue,stop,max_jobs=max_jobs))
