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
