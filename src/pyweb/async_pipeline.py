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
