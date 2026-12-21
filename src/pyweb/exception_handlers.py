"""Application-owned exception mappings with non-disclosing default responses."""
from .structured_errors import Problem,problem_response
from inspect import iscoroutinefunction

def _exception(kind):
    if not isinstance(kind,type) or not issubclass(kind,Exception):
        raise TypeError('Expected exception class')
    return kind

class ExceptionHandlers:
    def __init__(self):
        self._handlers={}

    def register(self,kind,callback):
        kind=_exception(kind)
        if not callable(callback) or kind in self._handlers: raise ValueError('Invalid or duplicate exception handler')
        self._handlers[kind]=callback
        return self

    def register_if_missing(self,kind,callback):
        if self.has(kind): return False
        self.register(kind,callback)
        return True

    def register_problem(self,kind,problem):
        if not isinstance(problem,Problem): raise TypeError('Expected Problem')
        return self.register(kind,lambda request,error:problem)

    def has(self,kind):
        return _exception(kind) in self._handlers

    def kinds(self):
        return tuple(self._handlers)

    def forget(self,kind):
        return self._handlers.pop(_exception(kind),None) is not None

    def clear(self):
        count=len(self._handlers)
        self._handlers.clear()
        return count

    def resolve(self,error):
        if not isinstance(error,Exception): raise TypeError('Expected exception')
        return next((self._handlers[k] for k in type(error).__mro__ if k in self._handlers),None)

    async def render(self,request,error):
        from inspect import isawaitable
        from starlette.concurrency import run_in_threadpool
        callback=self.resolve(error)
        if callback is None: result=Problem(500,'Internal Server Error')
        elif iscoroutinefunction(callback): result=await callback(request,error)
        else:
            result=await run_in_threadpool(callback,request,error)
            if isawaitable(result): result=await result
        if not isinstance(result,Problem): raise TypeError('Expected Problem')
        return problem_response(result,headers={'Cache-Control':'no-store'})

    def install(self,app):
        if any(kind in app.exception_handlers for kind in self.kinds()):
            raise ValueError('Application exception handler already exists')
        for kind in self.kinds():
            app.add_exception_handler(kind,self.render)
        return app
