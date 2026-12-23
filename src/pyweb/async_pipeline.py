"""Bounded, immutable async middleware pipeline with single-use continuations."""
from inspect import isawaitable
from itertools import islice
from dataclasses import dataclass

async def _invoke(fn,*args):
    result=fn(*args)
    return await result if isawaitable(result) else result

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
            if index==len(self.steps): return await _invoke(destination,current)
            used=False
            async def proceed(updated):
                nonlocal used
                if used: raise RuntimeError('Continuation already used')
                used=True
                return await invoke(index+1,updated)
            return await _invoke(self.steps[index],current,proceed)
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
            async with asyncio.timeout(seconds): return await proceed(value)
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
