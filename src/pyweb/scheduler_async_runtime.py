import asyncio
import inspect
import math
from dataclasses import dataclass
from collections import Counter,deque

@dataclass(frozen=True)
class PeriodicTask:
    name:str
    interval:float
    callback:object
    timeout:float

def periodic_task(name,interval,callback,*,timeout=30):
    if not isinstance(name,str) or not name or len(name)>128 or not callable(callback):raise ValueError("Invalid task")
    if any(type(v) not in (int,float) or not math.isfinite(v) or not 0<v<=86400 for v in (interval,timeout)):raise ValueError("Invalid task timing")
    return PeriodicTask(name,float(interval),callback,float(timeout))

class AsyncScheduler:
    """Single event-loop runtime; not a durable or cross-process scheduler."""
    def __init__(self,*,concurrency=4,clock=None,max_pending=1000,history_limit=1000):
        if type(concurrency) is not int or not 1<=concurrency<=32:raise ValueError("Invalid concurrency")
        if type(max_pending) is not int or not concurrency<=max_pending<=1000:raise ValueError("Invalid pending budget")
        if type(history_limit) is not int or not 1<=history_limit<=10000:raise ValueError('Invalid history budget')
        self._history=deque(maxlen=history_limit)
        self._active_history={}
        self._sequence=0
        self._discarded_history=0
        self.max_pending=max_pending
        self.concurrency=concurrency
        self.clock=clock
        self._tasks={}
        self._paused=set()
        self._due={}
        self._running={}
        self._results={}
        self._sem=None
        self._loop=None
        self._stopping=False
        self._serving=False
        self._last_time=None
        self._wake=asyncio.Event()
    def _bind(self):
        loop=asyncio.get_running_loop()
        if self._loop is None:self._loop=loop
        if self._loop is not loop:raise RuntimeError("Scheduler belongs to another event loop")
        return loop
    def now(self):
        value=asyncio.get_running_loop().time() if self.clock is None else self.clock()
        if type(value) not in (int,float) or not math.isfinite(value):
            raise ValueError("Invalid scheduler clock")
        if self._last_time is not None and value<self._last_time:
            raise ValueError("Scheduler clock moved backward")
        self._last_time=value
        return value
    def register(self,name,interval,callback,*,timeout=30):
        task=periodic_task(name,interval,callback,timeout=timeout)
        if name in self._tasks or len(self._tasks)>=1000:raise ValueError("Duplicate or excessive task")
        due=self.now()+task.interval
        if not math.isfinite(due) or due<=self._last_time:raise ValueError("Invalid schedule deadline")
        self._tasks[name]=task
        self._due[name]=due
        self._wake.set()
        return task
    def unregister(self,name):
        if name in self._running:raise RuntimeError("Task is running")
        self._paused.discard(name)
        self._due.pop(name,None)
        self._results.pop(name,None)
        task=self._tasks.pop(name,None)
        self._wake.set()
        return task
    def _due_at(self,now):
        return tuple(n for n,due in self._due.items() if due<=now and n not in self._running and n not in self._paused)
    def due(self):
        return self._due_at(self.now())
    async def _run(self,name):
        task=self._tasks[name]
        try:
            async with self._sem:
                self._active_history[name]['started']=asyncio.get_running_loop().time()
                timer=asyncio.timeout(task.timeout)
                async with timer:
                    value=task.callback()
                    if not inspect.isawaitable(value):raise TypeError("Async callback required")
                    await value
                if timer.expired():raise TimeoutError("Task deadline exceeded")
                self._results[name]="completed"
        except asyncio.CancelledError:
            self._results[name]="cancelled"
            raise
        except Exception as exc:self._results[name]=type(exc).__name__
    def _finished(self,name,task):
        if self._running.get(name) is task:
            self._running.pop(name,None)
            if task.cancelled():self._results[name]="cancelled"
        record=self._active_history.pop(name,None)
        if record is not None:
            finished=self._loop.time()
            started=record["started"]
            result=self._results.get(name,"unknown")
            outcome="cancelled" if task.cancelled() else "completed" if result=="completed" else "failed"
            record.update(finished=finished,outcome=outcome,error_type=result if outcome=="failed" else None,
                          queue_seconds=(finished if started is None else started)-record["queued"],
                          run_seconds=None if started is None else finished-started)
            if len(self._history)==self._history.maxlen:self._discarded_history+=1
            self._history.append(record)
        if not task.cancelled():task.exception()
        self._wake.set()
    async def tick(self):
        loop=self._bind()
        if self._stopping:return ()
        if self._sem is None:self._sem=asyncio.Semaphore(self.concurrency)
        now=self.now()
        capacity=max(0,self.max_pending-len(self._running))
        # Oldest overdue first; insertion order breaks equal-deadline ties.
        names=tuple(sorted(self._due_at(now),key=self._due.__getitem__)[:capacity])
        deadlines={};missed={}
        for name in names:
            interval=self._tasks[name].interval
            skipped=math.floor((now-self._due[name])/interval)
            missed[name]=skipped
            next_due=self._due[name]+interval*(1+skipped)
            if not math.isfinite(next_due) or next_due<=now:
                raise ValueError("Schedule deadline cannot advance")
            deadlines[name]=next_due
        for name in names:
            self._sequence+=1
            self._active_history[name]={"id":self._sequence,"name":name,"scheduled_due":self._due[name],
                "missed_intervals":missed[name],"queued":loop.time(),"started":None}
            self._due[name]=deadlines[name]
            task=loop.create_task(self._run(name))
            self._running[name]=task
            task.add_done_callback(lambda done,n=name:self._finished(n,done))
        return names
    def running(self):
        return tuple(self._running)
    def results(self):
        return dict(self._results)
    async def drain(self):
        self._bind()
        tasks=tuple(self._running.values())
        if asyncio.current_task() in tasks:raise RuntimeError("Scheduler cannot drain itself")
        await asyncio.gather(*(asyncio.shield(t) for t in tasks),return_exceptions=True)
        return self.results()
    async def stop(self):
        self._bind()
        tasks=tuple(self._running.values())
        if asyncio.current_task() in tasks:raise RuntimeError("Scheduler cannot stop itself")
        if self._stopping:raise RuntimeError("Scheduler stop already in progress")
        self._stopping=True
        try:
            for task in tasks:task.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)
        finally:self._stopping=False
    async def serve(self,stop,*,poll=0.1):
        """Wake on registration, rescheduling, completion, or the next deadline.

        poll is the maximum idle wait and supports externally advanced clocks.
        All registry mutations must occur on the owning event loop.
        """
        if type(poll) not in (int,float) or not math.isfinite(poll) or not 0<poll<=60:raise ValueError("Invalid polling")
        if not isinstance(stop,asyncio.Event):raise TypeError("Expected stop event")
        self._bind()
        if self._serving:raise RuntimeError("Scheduler already serving")
        self._serving=True
        stopper=asyncio.create_task(stop.wait())
        try:
            while not stop.is_set():
                self._wake.clear()
                await self.tick()
                delay=self.wakeup_delay(maximum=poll)
                wake=asyncio.create_task(self._wake.wait())
                try:
                    await asyncio.wait((stopper,wake),timeout=delay,return_when=asyncio.FIRST_COMPLETED)
                finally:
                    wake.cancel()
                    await asyncio.gather(wake,return_exceptions=True)
        finally:
            stopper.cancel()
            try:
                await asyncio.gather(stopper,return_exceptions=True)
                await self.stop()
            finally:self._serving=False

    def wakeup_delay(self,*,maximum=60):
        if type(maximum) not in (int,float) or not math.isfinite(maximum) or not 0<maximum<=60:
            raise ValueError("Invalid wakeup budget")
        if len(self._running)>=self.max_pending:return float(maximum)
        due=self.next_wakeup()
        return float(maximum) if due is None else min(float(maximum),max(0,due-self.now()))

    def pending_capacity(self):
        return {"maximum":self.max_pending,"running":len(self._running),
                "available":max(0,self.max_pending-len(self._running))}

    def names(self):
        return tuple(self._tasks)

    def paused(self):
        return tuple(n for n in self._tasks if n in self._paused)

    def is_paused(self,name):
        if name not in self._tasks:raise KeyError(name)
        return name in self._paused

    def pause(self,name):
        if name not in self._tasks:raise KeyError(name)
        if name in self._running:raise RuntimeError("Task is running")
        self._paused.add(name)
        self._wake.set()

    def resume(self,name,*,restart=True):
        if type(restart) is not bool:raise ValueError("Invalid restart policy")
        if name not in self._tasks:raise KeyError(name)
        if name not in self._paused:return False
        if restart:
            due=self.now()+self._tasks[name].interval
            if not math.isfinite(due):raise ValueError("Invalid schedule deadline")
            self._due[name]=due
        self._paused.remove(name)
        self._wake.set()
        return True

    def next_due(self,name):
        return self._due[name]

    def catalog(self):
        return {n:{"interval":task.interval,"timeout":task.timeout,"next_due":self._due[n],
                   "paused":n in self._paused,"running":n in self._running,
                   "last_result":self._results.get(n)} for n,task in self._tasks.items()}

    def register_many(self,tasks):
        """Validate every task and deadline before publishing any registration."""
        if not isinstance(tasks,(tuple,list)) or not 1<=len(tasks)<=1000:
            raise ValueError("Invalid task inventory")
        prepared={}
        for item in tasks:
            if not isinstance(item,PeriodicTask):raise TypeError("Expected periodic task")
            task=periodic_task(item.name,item.interval,item.callback,timeout=item.timeout)
            if task.name in prepared or task.name in self._tasks:raise ValueError("Duplicate task")
            prepared[task.name]=task
        if len(prepared)+len(self._tasks)>1000:raise ValueError("Task budget exceeded")
        now=self.now()
        deadlines={n:now+task.interval for n,task in prepared.items()}
        if any(not math.isfinite(due) or due<=now for due in deadlines.values()):
            raise ValueError("Invalid schedule deadline")
        self._tasks.update(prepared)
        self._due.update(deadlines)
        self._wake.set()
        return tuple(prepared)

    def reschedule(self,name,interval,*,timeout=None):
        if name not in self._tasks:raise KeyError(name)
        if name in self._running:raise RuntimeError("Task is running")
        previous=self._tasks[name]
        task=periodic_task(name,interval,previous.callback,timeout=previous.timeout if timeout is None else timeout)
        now=self.now()
        due=now+task.interval
        if not math.isfinite(due) or due<=now:raise ValueError("Invalid schedule deadline")
        self._tasks[name]=task
        self._due[name]=due
        self._wake.set()
        return task

    def schedule_now(self,name):
        if name not in self._tasks:raise KeyError(name)
        if name in self._paused or name in self._running:
            raise RuntimeError("Task is paused or running")
        self._due[name]=self.now()
        self._wake.set()

    def _selection(self,names):
        if not isinstance(names,(tuple,list)) or not 1<=len(names)<=1000 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):
            raise ValueError("Invalid task selection")
        if any(n not in self._tasks for n in names):raise KeyError("Unknown task")
        return tuple(names)

    def pause_many(self,names):
        names=self._selection(names)
        if any(n in self._running for n in names):raise RuntimeError("Task is running")
        self._paused.update(names)
        self._wake.set()
        return names

    def resume_many(self,names,*,restart=True):
        names=self._selection(names)
        if type(restart) is not bool:raise ValueError("Invalid restart policy")
        selected=tuple(n for n in names if n in self._paused)
        if restart:
            now=self.now()
            deadlines={n:now+self._tasks[n].interval for n in selected}
            if any(not math.isfinite(v) or v<=now for v in deadlines.values()):raise ValueError("Invalid schedule deadline")
            self._due.update(deadlines)
        self._paused.difference_update(selected)
        self._wake.set()
        return selected

    def unregister_many(self,names):
        names=self._selection(names)
        if any(n in self._running for n in names):raise RuntimeError("Task is running")
        return {n:self.unregister(n) for n in names}

    def schedule_many_now(self,names):
        names=self._selection(names)
        if any(n in self._running or n in self._paused for n in names):raise RuntimeError("Task unavailable")
        now=self.now()
        self._due.update({n:now for n in names})
        self._wake.set()
        return names

    def replace_callback(self,name,callback):
        self._selection([name])
        if name in self._running:raise RuntimeError("Task is running")
        old=self._tasks[name]
        task=periodic_task(name,old.interval,callback,timeout=old.timeout)
        self._tasks[name]=task
        return task

    def clear_results(self,names):
        names=self._selection(names)
        if any(n in self._running for n in names):raise RuntimeError("Task is running")
        return {n:self._results.pop(n,None) for n in names}

    def next_wakeup(self):
        deadlines=[due for n,due in self._due.items() if n not in self._paused and n not in self._running]
        return min(deadlines,default=None)

    def time_until_due(self,name):
        self._selection([name])
        if name in self._paused or name in self._running:return None
        return max(0,self._due[name]-self.now())

    async def cancel_many(self,names):
        self._bind()
        names=self._selection(names)
        tasks={n:self._running[n] for n in names if n in self._running}
        if asyncio.current_task() in tasks.values():raise RuntimeError("Task cannot cancel itself")
        for task in tasks.values():task.cancel()
        await asyncio.gather(*tasks.values(),return_exceptions=True)
        return tuple(tasks)

    async def drain_many(self,names):
        self._bind()
        names=self._selection(names)
        tasks=tuple(self._running[n] for n in names if n in self._running)
        if asyncio.current_task() in tasks:raise RuntimeError("Task cannot drain itself")
        await asyncio.gather(*(asyncio.shield(t) for t in tasks),return_exceptions=True)
        return {n:self._results.get(n) for n in names}

    def history(self,*,names=None,outcome=None,limit=100,before=None):
        """Newest completion first, bounded retained history.

        The sequence ID denotes admission order, not completion order.
        before is an admission-ID filter, not a stable completion cursor.
        Timestamps use event-loop monotonic time except scheduled_due,
        which uses the configured scheduler clock.
        """
        if type(limit) is not int or not 1<=limit<=1000 or outcome not in (None,"completed","failed","cancelled"):
            raise ValueError("Invalid history selection")
        if before is not None and (type(before) is not int or not 1<=before<=self._sequence+1):
            raise ValueError("Invalid history filter")
        if names is not None:
            if not isinstance(names,(tuple,list)) or not 1<=len(names)<=1000 or any(not isinstance(n,str) or not 1<=len(n)<=128 for n in names) or len(set(names))!=len(names):
                raise ValueError("Invalid task selection")
            names=set(names)
        from itertools import islice
        return tuple(dict(row) for row in islice((r for r in reversed(self._history)
            if (names is None or r["name"] in names) and (outcome is None or r["outcome"]==outcome)
            and (before is None or r["id"]<before)),limit))

    def active_runs(self):
        return {name:dict(row) for name,row in self._active_history.items()}

    def history_summary(self):
        rows=tuple(self._history)
        outcomes=Counter(row["outcome"] for row in rows)
        return {"retained":len(rows),"capacity":self._history.maxlen,"evicted":self._discarded_history,
                "outcomes":{k:outcomes.get(k,0) for k in ("completed","failed","cancelled")},
                "missed_intervals":sum(r["missed_intervals"] for r in rows),
                "queued":sum(r["started"] is None for r in self._active_history.values()),
                "executing":sum(r["started"] is not None for r in self._active_history.values())}

    def clear_history(self,*,confirmed=False):
        if confirmed is not True:raise PermissionError("Explicit history confirmation required")
        count=len(self._history)
        self._history.clear()
        return count

    async def authorized_history(self,*,actor,authorize,names,**options):
        if actor is None or not callable(authorize):raise PermissionError("History denied")
        # Validate the requested name selection before exposing retained data.
        if not isinstance(names,(tuple,list)) or not 1<=len(names)<=1000 or any(not isinstance(n,str) or not 1<=len(n)<=128 for n in names) or len(set(names))!=len(names):
            raise ValueError("Invalid task selection")
        names=tuple(names)
        for name in names:
            allowed=authorize(actor,name)
            if inspect.isawaitable(allowed):allowed=await allowed
            if allowed is not True:raise PermissionError("History denied")
        return self.history(names=names,**options)
