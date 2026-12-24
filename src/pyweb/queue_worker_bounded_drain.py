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

def drain_clock(clock,previous=None):
    if not callable(clock): raise TypeError('Expected clock')
    value=clock()
    if type(value) not in (int,float) or not isfinite(value) or previous is not None and value<previous: raise ValueError('Invalid clock')
    return value

def drain_validate_report(report):
    if not isinstance(report,dict) or type(report.get('iterations')) is not int or report['iterations']<0 or report.get('reason') not in ('idle','limit','deadline','cancelled','stopped'): raise ValueError('Invalid drain report')
    return report

async def async_drain_call(fn,*args):
    import inspect
    if not callable(fn): raise TypeError('Expected callback')
    result=fn(*args)
    return await result if inspect.isawaitable(result) else result

async def drain_async(queue,*,max_iterations=100,max_seconds=30,clock=monotonic,cancelled=None,on_processed=None):
    validate_drain_bounds(max_iterations,max_seconds)
    if cancelled is not None and not callable(cancelled) or on_processed is not None and not callable(on_processed): raise ValueError('Invalid callbacks')
    started=previous=drain_clock(clock);count=0
    for _ in range(max_iterations):
        if cancelled is not None:
            stop=await async_drain_call(cancelled)
            if type(stop) is not bool: raise ValueError('Invalid cancellation state')
            if stop: return {'iterations':count,'reason':'cancelled'}
        previous=drain_clock(clock,previous)
        if previous-started>=max_seconds: return {'iterations':count,'reason':'deadline'}
        result=await async_drain_call(queue.once)
        if type(result) is not bool: raise TypeError('Expected boolean queue result')
        if not result: return {'iterations':count,'reason':'idle'}
        count+=1
        if on_processed is not None: await async_drain_call(on_processed,count)
    return {'iterations':count,'reason':'limit'}

async def drain_async_elapsed(queue,*,clock=monotonic,**options):
    started=drain_clock(clock);report=await drain_async(queue,clock=clock,**options)
    return {**report,'elapsed_seconds':drain_clock(clock,started)-started}

async def drain_async_require_idle(queue,**options):
    return require_idle(await drain_async(queue,**options))

def drain_remaining_iterations(report,maximum):
    validate_drain_bounds(maximum,1);report=drain_validate_report(report)
    if report['iterations']>maximum: raise ValueError('Invalid iteration count')
    return maximum-report['iterations']

def drain_report_counts(reports):
    from itertools import islice
    rows=tuple(islice(reports,1001))
    if len(rows)>1000: raise ValueError('Report budget exceeded')
    return drain_summary(tuple(map(drain_validate_report,rows)))

async def drain_async_queue_set(queues,*,max_iterations=100,max_seconds=30,clock=monotonic):
    validate_drain_bounds(max_iterations,max_seconds)
    if not isinstance(queues,dict) or not 1<=len(queues)<=100: raise ValueError('Invalid queues')
    started=previous=drain_clock(clock);remaining=max_iterations;reports={}
    for name,queue in queues.items():
        previous=drain_clock(clock,previous);seconds=max_seconds-(previous-started)
        if remaining<=0 or seconds<=0: break
        row=await drain_async(queue,max_iterations=remaining,max_seconds=seconds,clock=clock);reports[name]=row;remaining-=row['iterations']
    return {'reports':reports,'unvisited':tuple(k for k in queues if k not in reports)}

def drain_queue_set_report(report):
    rows=report['reports'];summary=drain_report_counts(rows.values())
    return {**summary,'unvisited':tuple(report['unvisited']),'complete':not report['unvisited'] and all(is_idle(v) for v in rows.values())}

def drain_fair(queues,*,max_iterations=100,max_seconds=30,clock=monotonic,cancelled=None):
    validate_drain_bounds(max_iterations,max_seconds)
    if not isinstance(queues,dict) or not 1<=len(queues)<=100 or any(not isinstance(k,str) or not k or not callable(getattr(v,'once',None)) for k,v in queues.items()) or cancelled is not None and not callable(cancelled):raise ValueError('Invalid queues')
    from collections import deque
    pending=deque(queues);counts=dict.fromkeys(queues,0);idle=[];start=previous=drain_clock(clock);count=0
    while pending and count<max_iterations:
        if cancelled is not None:
            stop=cancelled()
            if type(stop) is not bool:raise ValueError('Invalid cancellation')
            if stop:return {'counts':counts,'idle':tuple(idle),'reason':'cancelled'}
        previous=drain_clock(clock,previous)
        if previous-start>=max_seconds:return {'counts':counts,'idle':tuple(idle),'reason':'deadline'}
        key=pending.popleft();result=queues[key].once()
        if type(result) is not bool:raise TypeError('Expected boolean queue result')
        if result:counts[key]+=1;count+=1;pending.append(key)
        else:idle.append(key)
    return {'counts':counts,'idle':tuple(idle),'reason':'idle' if not pending else 'limit'}

def drain_fair_validate(report):
    if not isinstance(report,dict) or set(report)!={'counts','idle','reason'} or not isinstance(report['counts'],dict) or not 1<=len(report['counts'])<=100 or any(not isinstance(k,str) or type(v) is not int or v<0 for k,v in report['counts'].items()) or not isinstance(report['idle'],(tuple,list)) or not set(report['idle'])<=report['counts'].keys() or len(set(report['idle']))!=len(report['idle']) or report['reason'] not in ('idle','limit','deadline','cancelled') or (report['reason']=='idle')!=(set(report['idle'])==report['counts'].keys()):raise ValueError('Invalid fair drain')
    return report

def drain_fair_total(report):
    return sum(drain_fair_validate(report)['counts'].values())

def drain_fair_pending(report):
    r=drain_fair_validate(report)
    return tuple(k for k in r['counts'] if k not in r['idle'])

def drain_fair_require_idle(report):
    r=drain_fair_validate(report)
    if r['reason']!='idle':raise RuntimeError('Queues not idle')
    return r

def drain_fair_remaining(report,maximum):
    validate_drain_bounds(maximum,1);total=drain_fair_total(report)
    if total>maximum:raise ValueError('Invalid budget')
    return maximum-total

def drain_fair_resume(queues,report,*,max_iterations=100,max_seconds=30,clock=monotonic):
    r=drain_fair_validate(report)
    if not isinstance(queues,dict) or queues.keys()!=r['counts'].keys():raise ValueError('Queue inventory changed')
    pending=drain_fair_pending(r)
    if not pending:return r
    next_report=drain_fair({k:queues[k] for k in pending},max_iterations=max_iterations,max_seconds=max_seconds,clock=clock)
    return {'counts':{k:v+next_report['counts'].get(k,0) for k,v in r['counts'].items()},'idle':(*r['idle'],*next_report['idle']),'reason':next_report['reason']}

def drain_fair_summary(report):
    r=drain_fair_validate(report)
    return {'processed':drain_fair_total(r),'queues':len(r['counts']),'idle':len(r['idle']),'reason':r['reason']}

def drain_fair_checkpoint(report):
    r=drain_fair_validate(report)
    return {'counts':dict(r['counts']),'idle':list(r['idle']),'reason':r['reason']}

def drain_fair_authorized(queues,*,actor,authorize,**options):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or not isinstance(queues,dict) or any(sync_call(authorize,actor,k) is not True for k in queues):raise PermissionError('Drain denied')
    return drain_fair(queues,**options)


async def drain_async_fair(queues,*,max_iterations=100,max_seconds=30,clock=monotonic,
                           cancelled=None,on_processed=None):
    """Round-robin admission; finish admitted work rather than cancel a job mid-commit.

    The time budget prevents new admissions, not completion of an admitted job.
    """
    from collections import deque
    validate_drain_bounds(max_iterations,max_seconds)
    if (not isinstance(queues,dict) or not 1<=len(queues)<=100
            or any(not isinstance(k,str) or not 1<=len(k)<=128
                   or not callable(getattr(v,"once",None)) for k,v in queues.items())
            or cancelled is not None and not callable(cancelled)
            or on_processed is not None and not callable(on_processed)):
        raise ValueError("Invalid async drain configuration")
    registry=dict(queues)
    pending=deque(registry)
    counts=dict.fromkeys(registry,0)
    idle=[]
    started=previous=drain_clock(clock)
    count=0

    def report(reason):
        return {"counts":dict(counts),"idle":tuple(idle),"reason":reason}

    while pending and count<max_iterations:
        if cancelled is not None:
            stop=await async_drain_call(cancelled)
            if type(stop) is not bool:
                raise ValueError("Invalid cancellation state")
            if stop:
                return report("cancelled")
        previous=drain_clock(clock,previous)
        if previous-started>=max_seconds:
            return report("deadline")
        key=pending.popleft()
        result=await async_drain_call(registry[key].once)
        if type(result) is not bool:
            raise TypeError("Expected boolean queue result")
        if result:
            counts[key]+=1
            count+=1
            pending.append(key)
            if on_processed is not None:
                await async_drain_call(on_processed,key,counts[key],count)
        else:
            idle.append(key)
    return report("idle" if not pending else "limit")


async def drain_async_fair_authorized(queues,*,actor,authorize,**options):
    if actor is None or not callable(authorize) or not isinstance(queues,dict) or not 1<=len(queues)<=100:
        raise PermissionError("Drain denied")
    registry=dict(queues)
    for key in registry:
        if await async_drain_call(authorize,actor,key) is not True:
            raise PermissionError("Drain denied")
    return await drain_async_fair(registry,**options)
