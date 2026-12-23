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

    def count(self):
        return len(self._handlers)

    def handler_for(self,kind):
        return self._handlers[_exception(kind)]

    def replace(self,kind,callback):
        kind=_exception(kind)
        if kind not in self._handlers: raise KeyError(kind)
        if not callable(callback): raise TypeError('Expected callback')
        self._handlers[kind]=callback
        return self

    def register_many(self,handlers):
        from collections.abc import Mapping
        if not isinstance(handlers,Mapping) or len(handlers)>100: raise ValueError('Invalid handler mapping')
        for kind,callback in handlers.items():
            _exception(kind)
            if not callable(callback) or kind in self._handlers: raise ValueError('Invalid or duplicate handler')
        self._handlers.update(handlers)
        return self

    def missing_kinds(self,kinds):
        if not isinstance(kinds,(list,tuple)) or len(kinds)>100: raise ValueError('Invalid selection')
        return tuple(k for k in dict.fromkeys(map(_exception,kinds)) if k not in self._handlers)

    def clone(self):
        result=ExceptionHandlers(); result._handlers=dict(self._handlers)
        return result

    def select(self,kinds):
        if not isinstance(kinds,(list,tuple)) or len(kinds)>100: raise ValueError('Invalid selection')
        result=ExceptionHandlers()
        return result.register_many({k:self.handler_for(k) for k in kinds})

    def merge(self,other):
        if not isinstance(other,ExceptionHandlers): raise TypeError('Expected registry')
        return self.clone().register_many(other._handlers)

    def matched_kind(self,error):
        if not isinstance(error,Exception): raise TypeError('Expected exception')
        return next((k for k in type(error).__mro__ if k in self._handlers),None)

    def catalog(self):
        return tuple({'exception':kind.__module__+'.'+kind.__qualname__,'async':iscoroutinefunction(callback)} for kind,callback in self._handlers.items())
