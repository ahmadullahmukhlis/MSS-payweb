


"""Explicit retry execution with a bounded attempt count and injectable clocks."""
from dataclasses import dataclass,replace
import asyncio
import time
from inspect import isawaitable,iscoroutine
from .retry_policy import RetryPolicy

def _sync(fn,*args):
    result=fn(*args)
    if isawaitable(result):
        if iscoroutine(result): result.close()
        raise TypeError('Expected synchronous callback')
    return result

async def _async(fn,*args):
    result=fn(*args)
    return await result if isawaitable(result) else result

class RetryExhausted(RuntimeError):
    """All attempts returned retryable results without success."""
    def __init__(self,result,attempts):
        super().__init__('Retry attempts exhausted')
        self.result=result
        self.attempts=attempts

@dataclass(frozen=True)
class Retrier:
    policy:RetryPolicy=RetryPolicy()
    exceptions:tuple=(Exception,)
    result_predicate:object=None
    on_retry:object=None

    def __post_init__(self):
        if not isinstance(self.policy,RetryPolicy): raise TypeError('Expected RetryPolicy')
        if not isinstance(self.exceptions,tuple) or any(not isinstance(exc,type) or not issubclass(exc,Exception) for exc in self.exceptions):
            raise TypeError('Expected exception classes')
        if any(fn is not None and not callable(fn) for fn in (self.result_predicate,self.on_retry)):
            raise TypeError('Expected callback')

    def with_attempts(self,attempts):
        return replace(self,policy=replace(self.policy,attempts=attempts))

    def with_backoff(self,initial,maximum):
        return replace(self,policy=replace(self.policy,initial=initial,maximum=maximum))

    def retry_on(self,*exceptions):
        return replace(self,exceptions=exceptions)

    def retry_result(self,predicate):
        return replace(self,result_predicate=predicate)

    def notify(self,callback):
        return replace(self,on_retry=callback)

    def delays(self):
        return self.policy.schedule()

    def run(self,callback,*,sleep=time.sleep):
        if not callable(callback) or not callable(sleep): raise TypeError('Expected callback')
        for attempt in range(1,self.policy.attempts+1):
            error=None
            try: result=_sync(callback,attempt)
            except self.exceptions as exc:
                if not self.policy.can_retry(attempt): raise
                error=exc
            else:
                if self.result_predicate is None or _sync(self.result_predicate,result) is not True: return result
                if not self.policy.can_retry(attempt): raise RetryExhausted(result,attempt)
            delay=self.policy.delay(attempt)
            if self.on_retry is not None: _sync(self.on_retry,attempt,error,delay)
            _sync(sleep,delay)

    async def run_async(self,callback,*,sleep=asyncio.sleep):
        if not callable(callback) or not callable(sleep): raise TypeError('Expected callback')
        for attempt in range(1,self.policy.attempts+1):
            error=None
            try: result=await _async(callback,attempt)
            except self.exceptions as exc:
                if not self.policy.can_retry(attempt): raise
                error=exc
            else:
                if self.result_predicate is None or await _async(self.result_predicate,result) is not True: return result
                if not self.policy.can_retry(attempt): raise RetryExhausted(result,attempt)
            delay=self.policy.delay(attempt)
            if self.on_retry is not None: await _async(self.on_retry,attempt,error,delay)
            await _async(sleep,delay)

    def run_or(self,callback,default,*,sleep=time.sleep):
        try: return self.run(callback,sleep=sleep)
        except (RetryExhausted,*self.exceptions): return default

    async def run_or_async(self,callback,default,*,sleep=asyncio.sleep):
        try: return await self.run_async(callback,sleep=sleep)
        except (RetryExhausted,*self.exceptions): return default
