"""Bounded, immutable async middleware pipeline with single-use continuations."""
import asyncio
import math
from contextvars import ContextVar
from contextlib import asynccontextmanager
from copy import deepcopy
from inspect import isawaitable
from itertools import islice
from dataclasses import dataclass

async def _invoke(fn,*args):
    result=fn(*args)
    return await result if isawaitable(result) else result

# Propagate an absolute deadline across nested pipelines and branches.
_deadline=ContextVar("pyweb_pipeline_deadline",default=None)

def _seconds(value):
    if type(value) not in (int,float) or not math.isfinite(value) or not 0<value<=300:
        raise ValueError("Invalid pipeline deadline")
    return value

def _check():
    end=_deadline.get()
    if end is not None and asyncio.get_running_loop().time()>=end:
        raise TimeoutError("Pipeline deadline exceeded")

@asynccontextmanager
async def _budget(seconds):
    end=asyncio.get_running_loop().time()+_seconds(seconds)
    inherited=_deadline.get()
    if inherited is not None:end=min(end,inherited)
    token=_deadline.set(end)
    try:
        timer=asyncio.timeout_at(end)
        async with timer:
            _check()
            yield
            _check()
        if timer.expired():raise TimeoutError("Pipeline deadline exceeded")
    finally:_deadline.reset(token)

@dataclass(frozen=True)
class AsyncPipeline:
    steps:tuple=()

    def __post_init__(self):
        if isinstance(self.steps,(str,bytes,dict)):
            raise ValueError('Invalid middleware sequence')
        steps=tuple(islice(self.steps,33))
        if len(steps)>32 or any(not callable(step) for step in steps):
            raise ValueError('Expected at most 32 middleware callbacks')
        object.__setattr__(self,'steps',steps)

    def through(self,*steps):
        return AsyncPipeline(steps)

    def append(self,*steps):
        return AsyncPipeline((*self.steps,*steps))

    def prepend(self,*steps):
        return AsyncPipeline((*steps,*self.steps))

    def without(self,step):
        return AsyncPipeline(tuple(fn for fn in self.steps if fn is not step))

    def count(self):
        return len(self.steps)

    def when(self,condition,*steps):
        if type(condition) is not bool: raise TypeError('Expected boolean')
        return self.append(*steps) if condition else self

    def unless(self,condition,*steps):
        if type(condition) is not bool: raise TypeError('Expected boolean')
        return self.when(not condition,*steps)

    async def run(self,value,destination):
        if not callable(destination): raise TypeError('Expected destination')
        async def invoke(index,current):
            _check()
            if index==len(self.steps):
                result=await _invoke(destination,current)
                _check()
                return result
            used=False;active=True;owner=asyncio.current_task()
            async def proceed(updated):
                nonlocal used
                _check()
                if not active:raise RuntimeError('Continuation expired')
                if asyncio.current_task() is not owner:raise RuntimeError('Continuation belongs to another task')
                if used: raise RuntimeError('Continuation already used')
                used=True
                return await invoke(index+1,updated)
            try:
                result=await _invoke(self.steps[index],current,proceed)
                _check()
                return result
            finally:active=False
        return await invoke(0,value)

    async def then_return(self,value):
        return await self.run(value,lambda item:item)

    async def run_finally(self,value,destination,cleanup):
        if not callable(cleanup): raise TypeError('Expected cleanup')
        try:
            return await self.run(value,destination)
        finally:
            await _invoke(cleanup)

    def transform(self,callback):
        if not callable(callback): raise TypeError('Expected callback')
        async def step(value,proceed): return await proceed(await _invoke(callback,value))
        return self.append(step)

    def transform_result(self,callback):
        if not callable(callback): raise TypeError('Expected callback')
        async def step(value,proceed): return await _invoke(callback,await proceed(value))
        return self.append(step)

    def authorize(self,callback):
        if not callable(callback): raise TypeError('Expected callback')
        async def step(value,proceed):
            if await _invoke(callback,value) is not True: raise PermissionError('Pipeline denied')
            return await proceed(value)
        return self.append(step)

    def conditional(self,predicate,middleware):
        if not callable(predicate) or not callable(middleware): raise TypeError('Expected callbacks')
        async def step(value,proceed):
            decision=await _invoke(predicate,value)
            if type(decision) is not bool: raise TypeError('Expected boolean')
            return await _invoke(middleware,value,proceed) if decision else await proceed(value)
        return self.append(step)

    def tap(self,callback):
        if not callable(callback): raise TypeError('Expected callback')
        async def step(value,proceed):
            await _invoke(callback,value)
            return await proceed(value)
        return self.append(step)

    def recover(self,exceptions,callback):
        if not isinstance(exceptions,tuple) or not exceptions or any(not isinstance(e,type) or not issubclass(e,Exception) for e in exceptions) or not callable(callback): raise TypeError('Invalid recovery')
        async def step(value,proceed):
            try: return await proceed(value)
            except exceptions as exc: return await _invoke(callback,exc)
        return self.append(step)

    def timeout(self,seconds):
        import asyncio,math
        if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=300: raise ValueError('Invalid timeout')
        async def step(value,proceed):
            async with _budget(seconds):return await proceed(value)
        return self.append(step)

    async def run_many(self,values,destination,*,maximum=100):
        if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid batch budget')
        items=tuple(islice(values,maximum+1))
        if len(items)>maximum: raise ValueError('Pipeline batch exceeds budget')
        return tuple([await self.run(v,destination) for v in items])

    async def run_settled(self,values,destination,*,maximum=100):
        if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid batch budget')
        items=tuple(islice(values,maximum+1))
        if len(items)>maximum: raise ValueError('Pipeline batch exceeds budget')
        results=[];errors={}
        for i,v in enumerate(items):
            try: results.append((i,await self.run(v,destination)))
            except Exception as exc: errors[i]=exc
        return {'results':tuple(results),'errors':errors}

    def compose(self,other):
        if not isinstance(other,AsyncPipeline): raise TypeError('Expected AsyncPipeline')
        return self.append(*other.steps)

    def validate(self, predicate, *, message="Pipeline validation failed"):
        if not callable(predicate) or not isinstance(message, str):
            raise TypeError("Invalid validation contract")
        async def step(value, proceed):
            if await _invoke(predicate, value) is not True:
                raise ValueError(message)
            return await proceed(value)
        return self.append(step)

    def stop_if(self, predicate, fallback):
        if not callable(predicate) or not callable(fallback):
            raise TypeError("Expected callbacks")
        async def step(value, proceed):
            decision = await _invoke(predicate, value)
            if type(decision) is not bool:
                raise TypeError("Expected boolean")
            return await _invoke(fallback, value) if decision else await proceed(value)
        return self.append(step)

    def tap_result(self, callback):
        if not callable(callback):
            raise TypeError("Expected callback")
        async def step(value, proceed):
            result = await proceed(value)
            await _invoke(callback, result)
            return result
        return self.append(step)

    def on_error(self, callback):
        if not callable(callback):
            raise TypeError("Expected callback")
        async def step(value, proceed):
            try:
                return await proceed(value)
            except Exception as exc:
                await _invoke(callback, exc)
                raise
        return self.append(step)

    def ensure(self, callback):
        if not callable(callback):
            raise TypeError("Expected callback")
        async def step(value, proceed):
            try:
                return await proceed(value)
            finally:
                await _invoke(callback, value)
        return self.append(step)

    def branch(self, predicate, yes, no):
        if not callable(predicate) or not isinstance(yes, AsyncPipeline) or not isinstance(no, AsyncPipeline):
            raise TypeError("Invalid branch")
        async def step(value, proceed):
            decision = await _invoke(predicate, value)
            if type(decision) is not bool:
                raise TypeError("Expected boolean")
            return await (yes if decision else no).run(value, proceed)
        return self.append(step)

    def substitute(self, old, new):
        if not callable(old) or not callable(new):
            raise TypeError("Expected middleware")
        if not any(step is old for step in self.steps):
            raise LookupError("Middleware not found")
        return AsyncPipeline(tuple(new if step is old else step for step in self.steps))

    def insert_at(self, index, middleware):
        if type(index) is not int or not 0 <= index <= len(self.steps):
            raise ValueError("Invalid middleware position")
        return AsyncPipeline(self.steps[:index] + (middleware,) + self.steps[index:])

    async def run_concurrent(self, values, destination, *, concurrency=4, maximum=100):
        """Run bounded jobs concurrently, preserving input order and cancelling siblings on failure."""
        import asyncio
        if type(maximum) is not int or not 1 <= maximum <= 1000 or type(concurrency) is not int or not 1 <= concurrency <= 64:
            raise ValueError("Invalid concurrency budget")
        if not callable(destination):
            raise TypeError("Expected destination")
        items = tuple(islice(values, maximum + 1))
        if len(items) > maximum:
            raise ValueError("Pipeline batch exceeds budget")
        semaphore = asyncio.Semaphore(concurrency)
        async def invoke(item):
            async with semaphore:
                return await self.run(item, destination)
        async with asyncio.TaskGroup() as group:
            tasks = [group.create_task(invoke(item)) for item in items]
        return tuple(task.result() for task in tasks)

    async def run_until(self, values, destination, predicate, *, maximum=100):
        """Process sequentially until the result satisfies a strict boolean predicate."""
        if type(maximum) is not int or not 1 <= maximum <= 1000:
            raise ValueError("Invalid batch budget")
        if not callable(destination) or not callable(predicate):
            raise TypeError("Expected callbacks")
        results = []
        for index, item in enumerate(islice(values, maximum + 1)):
            if index == maximum:
                raise ValueError("Pipeline batch exceeds budget")
            result = await self.run(item, destination)
            results.append(result)
            decision = await _invoke(predicate, result)
            if type(decision) is not bool:
                raise TypeError("Expected boolean")
            if decision:
                break
        return tuple(results)

    def contains(self,step):
        return any(fn is step for fn in self.steps)

    def slice(self,start=None,stop=None):
        if any(v is not None and type(v) is not int for v in (start,stop)): raise ValueError("Invalid slice")
        return AsyncPipeline(self.steps[slice(start,stop)])

    def reverse(self):
        return AsyncPipeline(tuple(reversed(self.steps)))

    def unique(self):
        seen=set(); result=[]
        for fn in self.steps:
            if id(fn) not in seen: result.append(fn); seen.add(id(fn))
        return AsyncPipeline(tuple(result))

    def remove_at(self,index):
        if type(index) is not int or not 0<=index<len(self.steps): raise ValueError("Invalid position")
        return AsyncPipeline(self.steps[:index]+self.steps[index+1:])

    def replace_at(self,index,middleware):
        if type(index) is not int or not 0<=index<len(self.steps): raise ValueError("Invalid position")
        return AsyncPipeline(self.steps[:index]+(middleware,)+self.steps[index+1:])

    async def run_named(self,values,destination,*,maximum=100):
        from collections.abc import Mapping
        if not isinstance(values,Mapping) or type(maximum) is not int or not 1<=maximum<=1000 or len(values)>maximum or any(not isinstance(k,str) or not k for k in values): raise ValueError("Invalid named batch")
        if not callable(destination): raise TypeError("Expected destination")
        return {k:await self.run(v,destination) for k,v in values.items()}

    async def run_named_concurrent(self,values,destination,*,concurrency=4,maximum=100):
        from collections.abc import Mapping
        if not isinstance(values,Mapping) or type(maximum) is not int or not 1<=maximum<=1000 or len(values)>maximum or any(not isinstance(k,str) or not k for k in values): raise ValueError("Invalid named batch")
        keys=tuple(values)
        return dict(zip(keys,await self.run_concurrent([values[k] for k in keys],destination,concurrency=concurrency,maximum=maximum)))

    async def run_reduce(self,values,destination,reducer,initial,*,maximum=100):
        if not callable(reducer): raise TypeError("Expected reducer")
        result=initial
        for value in await self.run_many(values,destination,maximum=maximum): result=await _invoke(reducer,result,value)
        return result

    def map_destination(self,callback):
        if not callable(callback): raise TypeError("Expected callback")
        async def execute(value,destination):
            async def mapped(item): return await _invoke(callback,await _invoke(destination,item))
            return await self.run(value,mapped)
        return execute

    def stream_scoped(self, values, destination, **options):
        """Return an async context manager for bounded isolated pipeline jobs."""
        from .async_pipeline_scoped_stream import scoped_stream
        return scoped_stream(self, values, destination, **options)

    async def run_required(self,value,destination):
        """Reject short circuits or recovered destination failures."""
        if not callable(destination):raise TypeError("Expected destination")
        completed=False
        async def terminal(item):
            nonlocal completed
            result=await _invoke(destination,item)
            completed=True
            return result
        result=await self.run(value,terminal)
        if not completed:raise RuntimeError("Pipeline destination did not complete")
        return result

    async def run_deadline(self,value,destination,*,seconds=30):
        import math
        if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=300:
            raise ValueError("Invalid deadline")
        async with _budget(seconds):return await self.run(value,destination)

    async def run_authorized(self,value,destination,*,actor,authorize):
        if actor is None or not callable(authorize) or await _invoke(authorize,actor,value) is not True:
            raise PermissionError("Pipeline denied")
        return await self.run(value,destination)

    def finally_result(self,callback):
        """Observe success or failure without replacing the destination result.

        Callback receives a boolean and either the result or the exception.
        Cancellation is not converted into an ordinary failure.
        """
        if not callable(callback):raise TypeError("Expected callback")
        async def step(value,proceed):
            try:result=await proceed(value)
            except Exception as exc:
                await _invoke(callback,False,exc)
                raise
            await _invoke(callback,True,result)
            return result
        return self.append(step)

    async def run_concurrent_settled(self,values,destination,*,maximum=100,concurrency=4,seconds=30):
        """Independent ordinary failures are reported; cancellation propagates."""
        import math
        if type(maximum) is not int or not 1<=maximum<=1000 or type(concurrency) is not int or not 1<=concurrency<=64:
            raise ValueError("Invalid batch budget")
        if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=300:raise ValueError("Invalid deadline")
        if not callable(destination):raise TypeError("Expected destination")
        rows=tuple(islice(values,maximum+1))
        if len(rows)>maximum:raise ValueError("Pipeline batch exceeds budget")
        semaphore=asyncio.Semaphore(concurrency)
        async def work(item):
            async with semaphore:
                try:return {"ok":True,"value":await self.run_deadline(item,destination,seconds=seconds),"error_type":None}
                except Exception as exc:return {"ok":False,"value":None,"error_type":type(exc).__name__}
        tasks=[asyncio.create_task(work(item)) for item in rows]
        try:return tuple(await asyncio.gather(*tasks))
        finally:
            for task in tasks:
                if not task.done():task.cancel()
            if tasks:await asyncio.gather(*tasks,return_exceptions=True)

    async def run_required_deadline(self,value,destination,*,seconds=30):
        async with _budget(seconds):return await self.run_required(value,destination)

    async def run_authorized_deadline(self,value,destination,*,actor,authorize,seconds=30,required=False):
        if actor is None or not callable(authorize):raise PermissionError("Pipeline denied")
        if not callable(destination) or type(required) is not bool:raise ValueError("Invalid pipeline execution policy")
        async with _budget(seconds):
            if await _invoke(authorize,actor,deepcopy(value)) is not True:raise PermissionError("Pipeline denied")
            _check()
            return await (self.run_required if required else self.run)(value,destination)

    async def run_reviewed_batch(self,values,destination,*,actor,authorize,seconds=30,
                                 maximum=100,concurrency=4,required=False,settled=False):
        """Preflight all named inputs, then execute with a shared deadline.

        Inputs must be deepcopy-compatible. Authorization receives independent
        snapshots; no destination starts until the whole batch is admitted.
        Ordinary failures can be reported, but deadline/cancellation propagate.
        Side effects already completed are not rolled back.
        """
        if actor is None or not callable(authorize):raise PermissionError("Pipeline denied")
        if not callable(destination) or type(required) is not bool or type(settled) is not bool:
            raise ValueError("Invalid pipeline execution policy")
        if type(maximum) is not int or not 1<=maximum<=1000 or type(concurrency) is not int or not 1<=concurrency<=64:
            raise ValueError("Invalid batch budget")
        if not isinstance(values,dict) or not 1<=len(values)<=maximum or any(not isinstance(k,str) or not 1<=len(k)<=128 for k in values):
            raise ValueError("Invalid named inputs")
        async with _budget(seconds):
            rows=deepcopy(values)
            for key,item in rows.items():
                if await _invoke(authorize,actor,key,deepcopy(item)) is not True:raise PermissionError("Pipeline denied")
                _check()
            semaphore=asyncio.Semaphore(concurrency)
            async def work(item):
                async with semaphore:
                    _check()
                    try:value=await (self.run_required if required else self.run)(item,destination)
                    except Exception as exc:
                        _check()
                        if not settled:raise
                        return {"ok":False,"value":None,"error_type":type(exc).__name__}
                    return {"ok":True,"value":value,"error_type":None}
            async with asyncio.TaskGroup() as group:
                tasks={key:group.create_task(work(item)) for key,item in rows.items()}
            _check()
            return {key:task.result() for key,task in tasks.items()}
