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
