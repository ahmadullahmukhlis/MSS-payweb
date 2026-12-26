"""Compose typed asynchronous queue handlers with owned middleware continuations."""
import asyncio
from dataclasses import dataclass
from copy import deepcopy
from inspect import iscoroutinefunction
from .async_pipeline import AsyncPipeline,_invoke
from .queue_async_handler_bridge import async_handler,leased_async_handler,handler_timeout,heartbeat_interval
from .queue_handler_typed_validation import validate_schema,parse_job_exact
from .queue_job_dispatch_contract import prepare_payload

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
    admit:object=None
    require_completion:bool=False
    max_payload_bytes:int|None=None

    def __post_init__(self):
        if not iscoroutinefunction(self.handler) or not isinstance(self.pipeline,AsyncPipeline):
            raise TypeError("Expected async job and pipeline")
        if self.schema is not None:validate_schema(self.schema)
        if self.authorize is not None and not callable(self.authorize):raise TypeError("Expected authorization callback")
        if self.admit is not None and not callable(self.admit):raise TypeError('Expected admission callback')
        if type(self.require_completion) is not bool:raise ValueError('Invalid completion policy')
        if self.max_payload_bytes is not None and (type(self.max_payload_bytes) is not int or not 1<=self.max_payload_bytes<=1048576):raise ValueError('Invalid job payload budget')
        handler_timeout(self.timeout)
        if self.heartbeat is not None:handler_timeout(self.heartbeat)

    def prepare(self,lease_seconds):
        if self.heartbeat is not None:heartbeat_interval(self.heartbeat,lease_seconds)
        pipeline=AsyncPipeline(tuple(_owned(step) for step in self.pipeline.steps))
        async def execute(payload,context=None):
            def budgeted(value):
                return value if self.max_payload_bytes is None else prepare_payload(value,max_bytes=self.max_payload_bytes)
            def checked(value):
                return parse_job_exact(self.schema,value) if self.schema is not None else value
            payload=budgeted(payload)
            parsed=checked(payload)
            # Admission and terminal authorization are separate: middleware
            # may transform input, so terminal authorization still applies.
            if self.admit is not None and await _invoke(self.admit,deepcopy(parsed),context) is not True:
                raise PermissionError("Job admission denied")
            completed=False
            async def destination(value):
                nonlocal completed
                value=checked(budgeted(value))
                if self.authorize is not None and await _invoke(self.authorize,value,context) is not True:
                    raise PermissionError("Job execution denied")
                result=await self.handler(value) if self.heartbeat is None else await self.handler(value,context)
                completed=True
                return result
            result=await pipeline.run(payload,destination)
            if self.require_completion and not completed:
                raise RuntimeError("Job handler did not complete")
            return result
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
