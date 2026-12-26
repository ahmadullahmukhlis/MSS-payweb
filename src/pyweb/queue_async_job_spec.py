"""Compose typed asynchronous queue handlers with owned middleware continuations."""
import asyncio
from dataclasses import dataclass
from inspect import iscoroutinefunction
from .async_pipeline import AsyncPipeline,_invoke
from .queue_async_handler_bridge import async_handler,leased_async_handler,handler_timeout,heartbeat_interval
from .queue_handler_typed_validation import validate_schema,parse_job_exact

def _owned(step):
    async def middleware(value,proceed):
        owner=asyncio.current_task()
        active=True;used=False
        async def next_call(updated):
            nonlocal used
            if not active or used or asyncio.current_task() is not owner:
                raise RuntimeError("Job continuation expired, consumed or foreign")
            used=True
            return await proceed(updated)
        try:return await _invoke(step,value,next_call)
        finally:active=False
    return middleware

@dataclass(frozen=True)
class AsyncJobSpec:
    handler:object
    schema:object=None
    pipeline:AsyncPipeline=AsyncPipeline()
    timeout:float=30
    heartbeat:float|None=None
    authorize:object=None

    def __post_init__(self):
        if not iscoroutinefunction(self.handler) or not isinstance(self.pipeline,AsyncPipeline):
            raise TypeError("Expected async job and pipeline")
        if self.schema is not None:validate_schema(self.schema)
        if self.authorize is not None and not callable(self.authorize):raise TypeError("Expected authorization callback")
        handler_timeout(self.timeout)
        if self.heartbeat is not None:handler_timeout(self.heartbeat)

    def prepare(self,lease_seconds):
        if self.heartbeat is not None:heartbeat_interval(self.heartbeat,lease_seconds)
        pipeline=AsyncPipeline(tuple(_owned(step) for step in self.pipeline.steps))
        async def execute(payload,context=None):
            def checked(value):
                return parse_job_exact(self.schema,value) if self.schema is not None else value
            # Reject bad input before executing middleware; validate transformed
            # data again at the terminal boundary.
            checked(payload)
            async def destination(value):
                value=checked(value)
                if self.authorize is not None and await _invoke(self.authorize,value,context) is not True:
                    raise PermissionError("Job execution denied")
                if self.heartbeat is None:return await self.handler(value)
                return await self.handler(value,context)
            return await pipeline.run(payload,destination)
        if self.heartbeat is None:
            async def plain(payload):return await execute(payload)
            return async_handler(plain,timeout=self.timeout),False
        async def leased(payload,context):return await execute(payload,context)
        return leased_async_handler(leased,timeout=self.timeout,interval=self.heartbeat,
                                    lease_seconds=lease_seconds),True

def register_async_jobs(queue,specs,*,replace=False):
    """Startup-time registry operation. Do not mutate a running worker registry."""
    from .queue import Queue
    if not isinstance(queue,Queue) or not isinstance(specs,dict) or not 1<=len(specs)<=100 or type(replace) is not bool:
        raise ValueError("Invalid asynchronous job registry")
    prepared={}
    for name,spec in specs.items():
        if not isinstance(name,str) or not name.strip() or len(name)>200 or any(ord(c)<32 or ord(c)==127 for c in name) or not isinstance(spec,AsyncJobSpec):
            raise ValueError("Invalid job registration")
        if not replace and queue.registered(name):raise ValueError("Job handler already registered")
        prepared[name]=spec.prepare(queue.lease_seconds)
    for name,(callback,with_context) in prepared.items():
        queue.register(name,callback,with_context=with_context)
    return tuple(prepared)
