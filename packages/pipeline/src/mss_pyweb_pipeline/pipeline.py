from itertools import islice
from inspect import isawaitable,iscoroutine,iscoroutinefunction
from pyweb.queue_handler_middleware_pipeline import JobPipeline

def _sync(fn):
    if not callable(fn) or iscoroutinefunction(fn):raise TypeError("Synchronous callable required")
    def wrapped(*args):
        result=fn(*args)
        if isawaitable(result):
            if iscoroutine(result):result.close()
            raise TypeError("Synchronous callable required")
        return result
    return wrapped

class Pipeline:
    def __init__(self,steps=()):
        if isinstance(steps,(str,bytes,dict)):raise ValueError("Invalid middleware sequence")
        self._steps=tuple(islice(steps,33))
        if len(self._steps)>32:raise ValueError("Middleware limit exceeded")
        for fn in self._steps:_sync(fn)
    def through(self,*steps):return Pipeline((*self._steps,*steps))
    def run(self,value,destination):
        return JobPipeline(_sync(destination),tuple(_sync(fn) for fn in self._steps),single_use=True)(value)


    def prepend(self,*steps): return Pipeline((*steps,*self._steps))

    def replace(self,*steps): return Pipeline(steps)

    def without(self,step): return Pipeline(tuple(fn for fn in self._steps if fn is not step))

    def steps(self): return self._steps

    def count(self): return len(self._steps)

    def when(self,condition,*steps):
        if type(condition) is not bool: raise TypeError('Expected boolean')
        return self.through(*steps) if condition else self

    def unless(self,condition,*steps):
        if type(condition) is not bool: raise TypeError('Expected boolean')
        return self.when(not condition,*steps)

    def then_return(self,value): return self.run(value,lambda item:item)

    def run_finally(self,value,destination,cleanup):
        cleanup=_sync(cleanup)
        try: return self.run(value,destination)
        finally: cleanup()

    def transform(self,callback):
        fn=_sync(callback)
        return self.through(lambda value,proceed:proceed(fn(value)))
