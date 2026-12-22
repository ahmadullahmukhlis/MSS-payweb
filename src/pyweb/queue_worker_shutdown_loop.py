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

def worker_backoff_policy(*,initial=0.1,maximum=10,multiplier=2):
    import math
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in (initial,maximum,multiplier)) or not 0<initial<=maximum<=60 or not 1<=multiplier<=4:raise ValueError("Invalid backoff policy")
    return {"initial":initial,"maximum":maximum,"multiplier":multiplier}

def worker_backoff_delay(policy,idle_count):
    policy=worker_backoff_policy(**policy)
    if type(idle_count) is not int or not 1<=idle_count<=1000000:raise ValueError("Invalid idle count")
    from math import log, exp
    if policy["multiplier"] == 1: return policy["initial"]
    exponent = (idle_count-1)*log(policy["multiplier"])
    if exponent >= log(policy["maximum"]/policy["initial"]): return policy["maximum"]
    return policy["initial"]*exp(exponent)

def worker_lifecycle_event(kind,*,polls,jobs,idle):
    if kind not in ("start","job","idle","stop","error") or any(type(v) is not int or v<0 for v in (polls,jobs,idle)) or jobs+idle>polls:raise ValueError("Invalid lifecycle event")
    return {"kind":kind,"polls":polls,"jobs":jobs,"idle":idle}

def worker_observer(*callbacks):
    from .orm_tools import sync_call
    if not 1<=len(callbacks)<=20 or any(not callable(v) for v in callbacks):raise ValueError("Invalid observers")
    def observe(event):
        for callback in callbacks:sync_call(callback,dict(event))
    return observe

def run_backoff_worker(queue,stop,*,policy=None,max_polls=100,max_jobs=100,pause=sleep,observe=None):
    from .orm_tools import sync_call
    policy=worker_backoff_policy(**(policy or {}))
    validate_worker_limits(max_polls,max_jobs,policy["initial"])
    if not callable(pause) or observe is not None and not callable(observe):raise TypeError("Expected callbacks")
    polls=jobs=idle=consecutive=0
    def emit(kind):
        if observe is not None:sync_call(observe,worker_lifecycle_event(kind,polls=polls,jobs=jobs,idle=idle))
    emit("start")
    try:
        while polls<max_polls and jobs<max_jobs:
            if stop_requested(stop):reason="stop";break
            polls+=1
            if queue.once():jobs+=1;consecutive=0;emit("job")
            else:
                idle+=1;consecutive+=1;emit("idle")
                if stop_requested(stop):reason="stop";break
                if polls<max_polls:sync_call(pause,worker_backoff_delay(policy,consecutive))
        else:reason="jobs" if jobs>=max_jobs else "polls"
    except Exception:
        emit("error");raise
    emit("stop")
    return worker_report({"polls":polls,"jobs":jobs,"idle":idle,"reason":reason})

def worker_stop_event(event):
    if not callable(getattr(event,"is_set",None)):raise TypeError("Expected stop event")
    return lambda:stop_requested(event.is_set)

def worker_deadline_event(seconds,clock):
    import math
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=86400 or not callable(clock):raise ValueError("Invalid deadline")
    start=clock();previous=start
    if not math.isfinite(start):raise ValueError("Invalid clock")
    def stop():
        nonlocal previous
        now=clock()
        if not math.isfinite(now) or now<previous:raise ValueError("Invalid clock")
        previous=now
        return now-start>=seconds
    return stop

def worker_run_with_deadline(queue,stop,*,seconds,clock,**options):
    return run_backoff_worker(queue,combine_stop(stop,worker_deadline_event(seconds,clock)),**options)

def worker_require_jobs(report,minimum):
    if type(minimum) is not int or minimum<0:raise ValueError("Invalid job minimum")
    if worker_report(report)["jobs"]<minimum:raise RuntimeError("Job target not reached")
    return report

def worker_lifecycle_summary(events):
    from collections import Counter
    from itertools import islice
    rows=tuple(islice(events,100001))
    if len(rows)>100000:raise ValueError("Event budget exceeded")
    for row in rows:worker_lifecycle_event(**row)
    return dict(Counter(row["kind"] for row in rows))

async def async_worker_call(callback,*args):
    from inspect import isawaitable
    if not callable(callback):raise TypeError("Expected callback")
    value=callback(*args)
    return await value if isawaitable(value) else value

async def async_worker_stop(stop):
    value=await async_worker_call(stop)
    if type(value) is not bool:raise TypeError("Expected stop decision")
    return value

async def async_worker_poll(queue):
    value=await async_worker_call(queue.once)
    if type(value) is not bool:raise TypeError("Expected poll result")
    return value

async def async_worker_drain(queue,stop,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=100000:raise ValueError("Invalid drain budget")
    jobs=0
    while jobs<maximum:
        if await async_worker_stop(stop):return {"jobs":jobs,"reason":"stop"}
        if not await async_worker_poll(queue):return {"jobs":jobs,"reason":"idle"}
        jobs+=1
    return {"jobs":jobs,"reason":"jobs"}

async def async_worker_backoff(queue,stop,*,policy=None,max_polls=100,max_jobs=100,pause=None,observe=None):
    import asyncio
    policy=worker_backoff_policy(**(policy or {}));validate_worker_limits(max_polls,max_jobs,policy["initial"])
    pause=asyncio.sleep if pause is None else pause
    if not callable(pause) or observe is not None and not callable(observe):raise TypeError("Expected callbacks")
    polls=jobs=idle=consecutive=0
    async def emit(kind):
        if observe is not None:await async_worker_call(observe,worker_lifecycle_event(kind,polls=polls,jobs=jobs,idle=idle))
    await emit("start")
    try:
        while polls<max_polls and jobs<max_jobs:
            if await async_worker_stop(stop):reason="stop";break
            polls+=1
            if await async_worker_poll(queue):jobs+=1;consecutive=0;await emit("job")
            else:
                idle+=1;consecutive+=1;await emit("idle")
                if await async_worker_stop(stop):reason="stop";break
                if polls<max_polls:await async_worker_call(pause,worker_backoff_delay(policy,consecutive))
        else:reason="jobs" if jobs>=max_jobs else "polls"
    except Exception:
        await emit("error");raise
    await emit("stop")
    return worker_report({"polls":polls,"jobs":jobs,"idle":idle,"reason":reason})

def async_worker_stop_any(*checks):
    if not 1<=len(checks)<=32 or any(not callable(v) for v in checks):raise ValueError("Invalid checks")
    async def stop():
        for check in checks:
            if await async_worker_stop(check):return True
        return False
    return stop

async def async_worker_observed(queue,stop,*,observe,**options):
    if not callable(observe):raise TypeError("Expected observer")
    return await async_worker_backoff(queue,stop,observe=observe,**options)

async def async_worker_timed(queue,stop,*,clock,**options):
    start=await async_worker_call(clock)
    result=await async_worker_backoff(queue,stop,**options)
    end=await async_worker_call(clock)
    from math import isfinite
    if any(type(v) not in (int,float) or not isfinite(v) for v in (start,end)) or end<start:raise ValueError("Invalid clock")
    return {**result,"seconds":end-start}

async def async_worker_require_idle(queue,stop,*,maximum=100):
    return require_idle(await async_worker_drain(queue,stop,maximum=maximum))

async def async_worker_authorized(queue,stop,*,actor,authorize,**options):
    if actor is None or await async_worker_call(authorize,actor) is not True:raise PermissionError("Worker denied")
    return await async_worker_backoff(queue,stop,**options)


async def worker_async_call(callback,*args):
    from inspect import isawaitable
    if not callable(callback):raise TypeError('Expected callback')
    value=callback(*args)
    return await value if isawaitable(value) else value

async def worker_async_stop(stop):
    value=await worker_async_call(stop)
    if type(value) is not bool:raise ValueError('Invalid stop state')
    return value

async def worker_async_backoff(queue,stop,*,policy=None,max_polls=100,max_jobs=100,pause=None,observe=None):
    import asyncio
    policy=worker_backoff_policy(**(policy or {}));validate_worker_limits(max_polls,max_jobs,policy['initial'])
    pause=asyncio.sleep if pause is None else pause
    if not callable(pause) or observe is not None and not callable(observe):raise TypeError('Expected callbacks')
    polls=jobs=idle=consecutive=0
    async def emit(kind):
        if observe is not None:await worker_async_call(observe,worker_lifecycle_event(kind,polls=polls,jobs=jobs,idle=idle))
    await emit('start')
    try:
        while polls<max_polls and jobs<max_jobs:
            if await worker_async_stop(stop):reason='stop';break
            polls+=1;value=await worker_async_call(queue.once)
            if type(value) is not bool:raise TypeError('Expected boolean queue result')
            if value:jobs+=1;consecutive=0;await emit('job')
            else:
                idle+=1;consecutive+=1;await emit('idle')
                if await worker_async_stop(stop):reason='stop';break
                if polls<max_polls:await worker_async_call(pause,worker_backoff_delay(policy,consecutive))
        else:reason='jobs' if jobs>=max_jobs else 'polls'
    except Exception:
        await emit('error');raise
    await emit('stop')
    return worker_report({'polls':polls,'jobs':jobs,'idle':idle,'reason':reason})

def worker_async_combine_stop(*checks):
    if not 1<=len(checks)<=32 or any(not callable(v) for v in checks):raise ValueError('Invalid checks')
    async def stop():
        for v in checks:
            if await worker_async_stop(v):return True
        return False
    return stop

async def worker_async_deadline(queue,stop,*,seconds,clock,**options):
    return await worker_async_backoff(queue,worker_async_combine_stop(stop,worker_deadline_event(seconds,clock)),**options)

async def worker_async_until_idle(queue,stop,*,max_jobs=100):
    if type(max_jobs) is not int or not 1<=max_jobs<=100000:raise ValueError('Invalid budget')
    for count in range(max_jobs):
        if await worker_async_stop(stop):return {'jobs':count,'reason':'stop'}
        value=await worker_async_call(queue.once)
        if type(value) is not bool:raise TypeError('Expected boolean queue result')
        if not value:return {'jobs':count,'reason':'idle'}
    return {'jobs':max_jobs,'reason':'jobs'}

async def worker_async_require_idle(queue,stop,**options):
    return require_idle(await worker_async_until_idle(queue,stop,**options))

def worker_async_observer(*callbacks):
    if not 1<=len(callbacks)<=20 or any(not callable(v) for v in callbacks):raise ValueError('Invalid observers')
    async def observe(event):
        for callback in callbacks:await worker_async_call(callback,dict(event))
    return observe

def worker_report_remaining(report,*,max_polls,max_jobs):
    validate_worker_limits(max_polls,max_jobs,1);row=worker_report(report)
    if row['polls']>max_polls or row['jobs']>max_jobs:raise ValueError('Budget exceeded')
    return {'polls':max_polls-row['polls'],'jobs':max_jobs-row['jobs']}

async def worker_async_timed(queue,stop,*,clock,**options):
    from math import isfinite
    start=clock();report=await worker_async_backoff(queue,stop,**options);end=clock()
    if any(type(v) not in (int,float) or not isfinite(v) for v in (start,end)) or end<start:raise ValueError('Invalid clock')
    return {**report,'seconds':end-start}
