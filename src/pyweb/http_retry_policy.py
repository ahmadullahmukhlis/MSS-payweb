"""Bounded retry policy for synchronous HTTP transports."""
from dataclasses import dataclass
from time import sleep
from typing import Callable
from math import isfinite
@dataclass(frozen=True)
class RetryPolicy:
    attempts:int=3
    delay:float=0.25
    maximum_delay:float=5.0
    statuses:frozenset[int]=frozenset({429,502,503,504})
    methods:frozenset[str]=frozenset({"GET","HEAD","OPTIONS"})
    respect_retry_after:bool=False
    def __post_init__(self):
        if type(self.attempts) is not int or not 1<=self.attempts<=20 or any(type(v) not in (int,float) or not isfinite(v) for v in (self.delay,self.maximum_delay)) or not 0<=self.delay<=self.maximum_delay<=300 or type(self.respect_retry_after) is not bool: raise ValueError("Invalid retry configuration")
        if not isinstance(self.statuses,(set,frozenset)) or any(type(v) is not int or not 400<=v<=599 for v in self.statuses): raise ValueError("Invalid retry statuses")
        if not isinstance(self.methods,(set,frozenset)) or any(not isinstance(v,str) or not v.isascii() or not v.isalpha() or v!=v.upper() for v in self.methods): raise ValueError("Invalid retry methods")
        object.__setattr__(self,"statuses",frozenset(self.statuses))
        object.__setattr__(self,"methods",frozenset(self.methods))
    def execute(self,method:str,send:Callable,*,wait:Callable=sleep):
        if not isinstance(method,str) or not callable(send) or not callable(wait): raise ValueError("Invalid retry operation")
        for attempt in range(self.attempts):
            response=send()
            if method.upper() not in self.methods or response.status_code not in self.statuses or attempt+1==self.attempts: return response
            delay=min(self.maximum_delay,self.delay*2**attempt)
            if self.respect_retry_after:
                raw=getattr(response,"headers",{}).get("Retry-After","")
                if isinstance(raw,str) and 1<=len(raw)<=9 and raw.isascii() and raw.isdecimal(): delay=min(self.maximum_delay,max(delay,int(raw)))
            response.close()
            wait(delay)

    def retryable(self,method,status):
        if not isinstance(method,str) or type(status) is not int or not 100<=status<=599: raise ValueError('Invalid response')
        return method.upper() in self.methods and status in self.statuses

    def delay_for(self,attempt,*,header=None,now=None):
        if type(attempt) is not int or not 1<=attempt<self.attempts: raise ValueError('Invalid retry attempt')
        base=min(self.maximum_delay,self.delay*2**(attempt-1))
        if self.respect_retry_after and header is not None:
            from .http_retry_after import retry_after
            try: base=max(base,retry_after(header,now=now,maximum=int(self.maximum_delay)))
            except (ValueError,OverflowError,TypeError): pass
        return min(self.maximum_delay,base)

    def schedule(self):
        return tuple(self.delay_for(n) for n in range(1,self.attempts))

    def total_delay(self):
        return sum(self.schedule())

    def with_attempts(self,attempts):
        from dataclasses import replace
        return replace(self,attempts=attempts)

    def with_statuses(self,statuses):
        from dataclasses import replace
        return replace(self,statuses=statuses)

    def with_methods(self,methods):
        from dataclasses import replace
        return replace(self,methods=methods)

    def with_retry_after(self,enabled=True):
        from dataclasses import replace
        return replace(self,respect_retry_after=enabled)

    def within_budget(self,seconds):
        if type(seconds) not in (int,float) or not isfinite(seconds) or seconds<0: raise ValueError('Invalid delay budget')
        return self.total_delay()<=seconds

    def execute_bounded(self,method,send,*,max_wait,wait=sleep,now=None):
        if not isinstance(method,str) or not callable(send) or not callable(wait) or type(max_wait) not in (int,float) or not isfinite(max_wait) or max_wait<0: raise ValueError('Invalid retry budget')
        spent=0
        for attempt in range(1,self.attempts+1):
            response=send()
            if not self.retryable(method,response.status_code) or attempt==self.attempts: return response
            delay=self.delay_for(attempt,header=getattr(response,'headers',{}).get('Retry-After'),now=now)
            if spent+delay>max_wait: return response
            response.close();wait(delay);spent+=delay

    async def execute_async(self, method, send, *, max_wait=30.0,
                            deadline_seconds=60.0, wait=None, now=None,
                            transport_errors=False, jitter=None, observe=None):
        """Retry replayable async requests; return the final open response.

        The caller supplies a fresh request on each invocation of send.
        Budget exhaustion returns the last response; cancellation propagates.
        """
        import asyncio
        from datetime import datetime, timezone
        from inspect import isawaitable
        from .http_retry_after import _retry_after_uncapped
        import httpx

        if (not isinstance(method, str) or not callable(send)
                or type(max_wait) not in (int, float) or not isfinite(max_wait)
                or max_wait < 0 or type(deadline_seconds) not in (int, float)
                or not isfinite(deadline_seconds) or deadline_seconds <= 0
                or (wait is not None and not callable(wait))
                or type(transport_errors) is not bool
                or (jitter is not None and not callable(jitter))
                or (observe is not None and not callable(observe))):
            raise ValueError("Invalid asynchronous retry budget")
        sleeper = asyncio.sleep if wait is None else wait
        def backoff(attempt):
            delay = self.delay_for(attempt)
            if jitter is None:
                return delay
            factor = jitter()
            if type(factor) not in (int, float) or not isfinite(factor) or not 0 <= factor <= 1:
                raise ValueError("Invalid retry jitter")
            return delay * factor

        spent = 0.0
        loop = asyncio.get_running_loop()
        async with asyncio.timeout(deadline_seconds) as timeout:
            def check_deadline():
                if timeout.expired() or loop.time() >= timeout.when():
                    raise TimeoutError("HTTP retry deadline exceeded")

            async def notify(attempt, outcome, *, status=None, delay=None):
                if observe is not None:
                    row={"attempt":attempt,"outcome":outcome,"status":status,"delay":delay}
                    result=observe(row)
                    if isawaitable(result):await result
                check_deadline()

            async def pause(delay):
                check_deadline()
                pending=sleeper(delay)
                if not isawaitable(pending):raise TypeError("Expected asynchronous wait")
                await pending
                check_deadline()

            for attempt in range(1, self.attempts + 1):
                check_deadline()
                pending = send()
                if not isawaitable(pending):
                    raise TypeError("Expected asynchronous send")
                try:
                    response = await pending
                except (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout,
                        httpx.ReadError, httpx.WriteTimeout, httpx.WriteError, httpx.PoolTimeout, TimeoutError):
                    check_deadline()
                    # No implicit replay of a potentially committed mutation.
                    # Callers of this low-level API must provide replayable sends.
                    if not transport_errors or method.upper() not in self.methods or attempt == self.attempts:
                        raise
                    delay = backoff(attempt)
                    if spent + delay > max_wait or delay >= timeout.when() - loop.time():
                        raise
                    await notify(attempt,"retry-transport",delay=delay)
                    await pause(delay)
                    spent += delay
                    continue
                try:
                    check_deadline()
                    if not self.retryable(method, response.status_code) or attempt == self.attempts:
                        await notify(attempt,"returned",status=response.status_code)
                        return response
                    delay = backoff(attempt)
                    if self.respect_retry_after:
                        headers = response.headers
                        if hasattr(headers, "get_list"):
                            values = headers.get_list("Retry-After")
                        elif hasattr(headers, "getlist"):
                            values = headers.getlist("Retry-After")
                        else:
                            value = headers.get("Retry-After")
                            values = [] if value is None else [value]
                        if len(values) > 1:
                            await notify(attempt,"returned",status=response.status_code)
                            return response
                        if values:
                            try:
                                requested = _retry_after_uncapped(values[0], now=now or datetime.now(timezone.utc))
                            except (ValueError, TypeError, OverflowError):
                                await notify(attempt,"returned",status=response.status_code)
                                return response
                            delay = max(delay, requested)
                    if (delay > self.maximum_delay or spent + delay > max_wait
                            or delay >= timeout.when() - loop.time()):
                        await notify(attempt,"returned",status=response.status_code)
                        return response
                    await notify(attempt,"retry-status",status=response.status_code,delay=delay)
                except BaseException:
                    await response.aclose()
                    raise
                await response.aclose()
                await pause(delay)
                spent += delay


    def execute_strict(self,method,send,*,max_wait=30,wait=sleep,now=None):
        """Return the final open response; never shorten a server Retry-After."""
        from datetime import datetime,timezone
        from .http_retry_after import _retry_after_uncapped
        if not isinstance(method,str) or not callable(send) or not callable(wait) or type(max_wait) not in (int,float) or not isfinite(max_wait) or max_wait<0:
            raise ValueError("Invalid retry operation")
        spent=0.0
        for attempt in range(1,self.attempts+1):
            response=send()
            try:
                if not self.retryable(method,response.status_code) or attempt==self.attempts:return response
                delay=min(self.maximum_delay,self.delay*2**(attempt-1))
                if self.respect_retry_after:
                    headers=getattr(response,"headers",{})
                    if hasattr(headers,"get_list"):values=headers.get_list("Retry-After")
                    elif hasattr(headers,"getlist"):values=headers.getlist("Retry-After")
                    else:
                        value=headers.get("Retry-After")
                        values=[] if value is None else [value]
                    if len(values)>1:return response
                    if values:
                        try:delay=max(delay,_retry_after_uncapped(values[0],now=now or datetime.now(timezone.utc)))
                        except (ValueError,TypeError,OverflowError):return response
                if delay>self.maximum_delay or spent+delay>max_wait:return response
            except BaseException:
                response.close()
                raise
            response.close()
            wait(delay)
            spent+=delay
