from itertools import islice
from .orm_tools import sync_call
from collections.abc import Mapping
from inspect import iscoroutinefunction

def _payload_rows(payloads,maximum):
    if isinstance(payloads,(str,bytes,Mapping)):raise ValueError("Expected payload inventory")
    try:rows=tuple(islice(iter(payloads),maximum+1))
    except TypeError:raise ValueError("Expected payload inventory") from None
    if len(rows)>maximum:raise ValueError("Batch exceeds budget")
    return rows

class JobPipeline:
    def __init__(self,handler,middleware=(),*,single_use=False,thread_bound=False):
        if not callable(handler) or type(single_use) is not bool or type(thread_bound) is not bool or isinstance(middleware,(str,bytes)):raise ValueError("Invalid pipeline")
        self.middleware=validate_middleware(middleware)
        if iscoroutinefunction(handler) or any(iscoroutinefunction(m) for m in self.middleware):raise TypeError("Expected synchronous pipeline callbacks")
        self.handler,self.single_use,self.thread_bound=handler,single_use,thread_bound
    def __call__(self,payload):
        from threading import get_ident
        owner=get_ident()
        handler,middleware,single_use,thread_bound=self.handler,self.middleware,self.single_use,self.thread_bound
        def invoke(index,value):
            if index==len(middleware):return sync_call(handler,value)
            used=False
            active=True
            def proceed(next_value):
                nonlocal used
                if (thread_bound and get_ident()!=owner) or not active or single_use and used:raise RuntimeError("Middleware continuation already consumed or expired")
                used=True
                return invoke(index+1,next_value)
            try:return sync_call(middleware[index],value,proceed)
            finally:active=False
        return invoke(0,payload)

    def append(self,*middleware):
        return JobPipeline(self.handler,(*self.middleware,*middleware),single_use=self.single_use,thread_bound=self.thread_bound)

    def prepend(self,*middleware):
        return JobPipeline(self.handler,(*middleware,*self.middleware),single_use=self.single_use,thread_bound=self.thread_bound)

    def without(self,middleware):
        return JobPipeline(self.handler,tuple(m for m in self.middleware if m is not middleware),single_use=self.single_use,thread_bound=self.thread_bound)

    def with_handler(self,handler):
        return JobPipeline(handler,self.middleware,single_use=self.single_use,thread_bound=self.thread_bound)

    def strict(self):
        return JobPipeline(self.handler,self.middleware,single_use=True,thread_bound=self.thread_bound)

    def owned(self):
        return JobPipeline(self.handler,self.middleware,single_use=True,thread_bound=True)

    def when(self,condition,*middleware):
        if type(condition) is not bool: raise TypeError('Expected boolean')
        return self.append(*middleware) if condition else self

    def count(self):
        return len(self.middleware)

    def tap(self,callback):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError('Expected callback')
        def step(value,proceed):
            sync_call(callback,value);return proceed(value)
        return self.append(step)

    def recover(self,exceptions,callback):
        from .orm_tools import sync_call
        if not isinstance(exceptions,tuple) or not exceptions or any(not isinstance(e,type) or not issubclass(e,Exception) for e in exceptions) or not callable(callback): raise TypeError('Invalid recovery')
        def step(value,proceed):
            try: return proceed(value)
            except exceptions as exc: return sync_call(callback,exc)
        return self.prepend(step)

    def run_many(self,payloads,*,maximum=100):
        from .orm_tools import sync_call
        if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid batch limit')
        rows=_payload_rows(payloads,maximum)
        return tuple(sync_call(self,row) for row in rows)

def validate_middleware(items):
    if isinstance(items,(str,bytes,Mapping)):raise ValueError("Invalid middleware")
    try:rows=tuple(islice(iter(items),33))
    except TypeError:raise ValueError("Invalid middleware") from None
    if len(rows)>32 or any(not callable(m) for m in rows):raise ValueError("Invalid middleware")
    return rows

def compose_pipeline(handler,*middleware):
    return JobPipeline(handler,validate_middleware(middleware))

def extend_pipeline(pipeline,*middleware):
    if not isinstance(pipeline,(JobPipeline,AsyncJobPipeline)):raise TypeError("Expected job pipeline")
    return pipeline.append(*middleware)

def conditional_middleware(predicate,middleware):
    if not callable(predicate) or not callable(middleware):raise TypeError("Callbacks required")
    def run(payload,next_call):
        decision=sync_call(predicate,payload)
        if type(decision) is not bool:raise ValueError("Invalid predicate")
        return sync_call(middleware,payload,next_call) if decision else sync_call(next_call,payload)
    return run

def single_continuation(middleware):
    if not callable(middleware):raise TypeError("Middleware required")
    def run(payload,next_call):
        called=False
        active=True
        def proceed(value):
            nonlocal called
            if called or not active:raise RuntimeError("Continuation already called or expired")
            called=True
            return sync_call(next_call,value)
        try:return sync_call(middleware,payload,proceed)
        finally:active=False
    return run

def guarded_pipeline(handler,*middleware):
    return compose_pipeline(handler,*(single_continuation(m) for m in validate_middleware(middleware)))

def authorize_middleware(authorize):
    if not callable(authorize):raise TypeError("Authorization required")
    def run(payload,next_call):
        if sync_call(authorize,payload) is not True:raise PermissionError("Job denied")
        return next_call(payload)
    return run

def transform_middleware(transform):
    if not callable(transform):raise TypeError("Transform required")
    return lambda payload,next_call:sync_call(next_call,sync_call(transform,payload))

def result_middleware(transform):
    if not callable(transform):raise TypeError("Transform required")
    return lambda payload,next_call:sync_call(transform,sync_call(next_call,payload))

def pipeline_report(pipeline):
    return {"middleware_count":len(validate_middleware(pipeline.middleware)),"handler_callable":callable(pipeline.handler)}

class AsyncJobPipeline:
    def __init__(self,handler,middleware=(),*,task_bound=False):
        if not callable(handler) or type(task_bound) is not bool:raise TypeError("Invalid async pipeline")
        self.handler=handler;self.middleware=validate_middleware(middleware);self.task_bound=task_bound

    async def execute(self,payload):
        import inspect,asyncio
        owner=asyncio.current_task()
        handler,middleware,task_bound=self.handler,self.middleware,self.task_bound
        async def call(fn,*args):
            value=fn(*args)
            return await value if inspect.isawaitable(value) else value
        async def invoke(index,value):
            if index==len(middleware):return await call(handler,value)
            used=False;active=True
            async def proceed(next_value):
                nonlocal used
                if (task_bound and asyncio.current_task() is not owner) or used or not active:raise RuntimeError("Continuation consumed or expired")
                used=True
                return await invoke(index+1,next_value)
            try:return await call(middleware[index],value,proceed)
            finally:active=False
        return await invoke(0,payload)

    def append(self,*middleware):
        return AsyncJobPipeline(self.handler,(*self.middleware,*middleware),task_bound=self.task_bound)

    def prepend(self,*middleware):
        return AsyncJobPipeline(self.handler,(*middleware,*self.middleware),task_bound=self.task_bound)

    def owned(self):
        return AsyncJobPipeline(self.handler,self.middleware,task_bound=True)

    async def timeout(self,payload,seconds):
        import asyncio,math
        if type(seconds) not in (int,float) or not math.isfinite(seconds) or seconds<=0:raise ValueError("Invalid timeout")
        timer=asyncio.timeout(seconds)
        async with timer:result=await self.execute(payload)
        if timer.expired():raise TimeoutError("Pipeline deadline exceeded")
        return result

    async def batch(self,payloads,*,maximum=100,concurrency=4):
        rows=_pipeline_batch_rows(payloads,maximum,concurrency)
        return await _pipeline_workers(self.execute,rows,concurrency,settled=False)


def async_authorize_middleware(authorize):
    import inspect
    if not callable(authorize):raise TypeError("Expected authorization")
    async def middleware(payload,proceed):
        decision=authorize(payload)
        if inspect.isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Job denied")
        return await proceed(payload)
    return middleware

def async_transform_middleware(transform):
    import inspect
    if not callable(transform):raise TypeError("Expected transform")
    async def middleware(payload,proceed):
        value=transform(payload)
        return await proceed(await value if inspect.isawaitable(value) else value)
    return middleware

def async_result_middleware(transform):
    import inspect
    if not callable(transform):raise TypeError("Expected transform")
    async def middleware(payload,proceed):
        value=transform(await proceed(payload))
        return await value if inspect.isawaitable(value) else value
    return middleware

def async_observe_middleware(observe):
    import inspect
    if not callable(observe):raise TypeError("Expected observer")
    async def middleware(payload,proceed):
        async def emit(event):
            value=observe(event)
            if inspect.isawaitable(value):await value
        await emit("start")
        try:result=await proceed(payload)
        except BaseException:
            try:await emit("failed")
            except Exception:pass
            raise
        await emit("completed")
        return result
    return middleware

def async_guarded_pipeline(handler,authorize,*middleware):
    return AsyncJobPipeline(handler,(async_authorize_middleware(authorize),*middleware))

async def async_pipeline_call(fn,*args):
    import inspect
    if not callable(fn): raise TypeError('Expected callback')
    value=fn(*args)
    return await value if inspect.isawaitable(value) else value

def async_pipeline(handler,*middleware):
    rows=validate_middleware(middleware)
    if not callable(handler): raise TypeError('Expected handler')
    async def run(payload):
        async def invoke(index,value):
            if index==len(rows): return await async_pipeline_call(handler,value)
            active=True;used=False
            async def proceed(next_value):
                nonlocal used
                if used or not active: raise RuntimeError('Continuation consumed or expired')
                used=True;return await invoke(index+1,next_value)
            try: return await async_pipeline_call(rows[index],value,proceed)
            finally: active=False
        return await invoke(0,payload)
    return run

def async_conditional_middleware(predicate,middleware):
    if not callable(predicate) or not callable(middleware): raise TypeError('Expected callbacks')
    async def run(payload,proceed):
        choice=await async_pipeline_call(predicate,payload)
        if type(choice) is not bool: raise ValueError('Invalid predicate')
        return await async_pipeline_call(middleware,payload,proceed) if choice else await proceed(payload)
    return run

def async_tap_middleware(callback):
    if not callable(callback): raise TypeError('Expected callback')
    async def run(payload,proceed):
        await async_pipeline_call(callback,payload);return await proceed(payload)
    return run

def async_recovery_middleware(exceptions,callback):
    if not isinstance(exceptions,tuple) or not exceptions or any(not isinstance(v,type) or not issubclass(v,Exception) for v in exceptions) or not callable(callback): raise ValueError('Invalid recovery')
    async def run(payload,proceed):
        try: return await proceed(payload)
        except exceptions as exc: return await async_pipeline_call(callback,exc)
    return run

async def async_pipeline_batch(pipeline,payloads,*,maximum=100):
    if not callable(pipeline) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid batch')
    rows=_payload_rows(payloads,maximum)
    return tuple([await async_pipeline_call(pipeline,v) for v in rows])

async def async_pipeline_outcomes(pipeline,payloads,*,maximum=100):
    if not callable(pipeline) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid batch')
    rows=_payload_rows(payloads,maximum)
    result=[]
    for i,v in enumerate(rows):
        try: value=await async_pipeline_call(pipeline,v)
        except Exception as exc: result.append({'index':i,'ok':False,'error_type':type(exc).__name__})
        else: result.append({'index':i,'ok':True,'result':value})
    return tuple(result)

def async_validate_payload_middleware(validate):
    if not callable(validate):raise TypeError('Expected validator')
    async def middleware(payload,proceed):
        if await async_pipeline_call(validate,payload) is not True:raise ValueError('Payload rejected')
        return await proceed(payload)
    return middleware

def async_validate_result_middleware(validate):
    if not callable(validate):raise TypeError('Expected validator')
    async def middleware(payload,proceed):
        result=await proceed(payload)
        if await async_pipeline_call(validate,result) is not True:raise ValueError('Result rejected')
        return result
    return middleware

def async_timeout_middleware(seconds):
    from math import isfinite
    if type(seconds) not in (int,float) or not isfinite(seconds) or not 0<seconds<=3600:raise ValueError('Invalid timeout')
    async def middleware(payload,proceed):
        import asyncio
        timer=asyncio.timeout(seconds)
        async with timer:result=await proceed(payload)
        if timer.expired():raise TimeoutError("Pipeline deadline exceeded")
        return result
    return middleware

def async_finally_middleware(callback):
    if not callable(callback):raise TypeError('Expected callback')
    async def middleware(payload,proceed):
        try:return await proceed(payload)
        finally:await async_pipeline_call(callback)
    return middleware

def _pipeline_batch_rows(payloads,maximum,concurrency):
    if type(maximum) is not int or not 1<=maximum<=1000 or type(concurrency) is not int or not 1<=concurrency<=32:
        raise ValueError("Invalid batch")
    return _payload_rows(payloads,maximum)


async def _pipeline_workers(pipeline,rows,concurrency,*,settled):
    import asyncio
    missing=object()
    results=[missing]*len(rows)
    work=iter(enumerate(rows))

    async def worker():
        for index,value in work:
            try:
                result=await async_pipeline_call(pipeline,value)
            except Exception as exc:
                if not settled:
                    raise
                results[index]={"index":index,"ok":False,"error_type":type(exc).__name__}
            else:
                results[index]={"index":index,"ok":True,"result":result} if settled else result

    async with asyncio.TaskGroup() as group:
        for _ in range(min(concurrency,len(rows))):
            group.create_task(worker())
    if any(result is missing for result in results):
        raise asyncio.CancelledError("Pipeline worker cancelled")
    return tuple(results)


async def async_pipeline_bounded_outcomes(pipeline,payloads,*,maximum=100,concurrency=4):
    if not callable(pipeline):
        raise TypeError("Expected pipeline")
    rows=_pipeline_batch_rows(payloads,maximum,concurrency)
    return await _pipeline_workers(pipeline,rows,concurrency,settled=True)


def pipeline_outcome_index(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>1000 or any(not isinstance(v,dict) or type(v.get('index')) is not int or v['index']!=i or type(v.get('ok')) is not bool for i,v in enumerate(rows)):raise ValueError('Invalid outcomes')
    return {v['index']:v for v in rows}

def pipeline_outcome_report(rows):
    rows=pipeline_outcome_index(rows)
    return {'count':len(rows),'failed':tuple(k for k,v in rows.items() if not v['ok']),'succeeded':sum(v['ok'] for v in rows.values())}

def pipeline_outcome_require(rows):
    r=pipeline_outcome_report(rows)
    if r['failed']:raise RuntimeError('Pipeline batch failed')
    return r

async def async_pipeline_require_batch(pipeline,payloads,**options):
    rows=await async_pipeline_bounded_outcomes(pipeline,payloads,**options);pipeline_outcome_require(rows)
    return tuple(v['result'] for v in rows)

def async_admitted_pipeline(handler,validate,authorize,*middleware):
    return async_pipeline(handler,async_validate_payload_middleware(validate),async_authorize_middleware(authorize),*middleware)
