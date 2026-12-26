"""Bounded notification retries with explicit provider idempotency contracts."""
import asyncio
from dataclasses import dataclass
from inspect import isawaitable,iscoroutinefunction
from math import isfinite
from types import MappingProxyType
import hashlib
import hmac
import json
import re
from starlette.concurrency import run_in_threadpool
from .notification_async_fanout import AsyncDelivery,channel_registry,selected_channels,delivery_timeout,async_retry_plan
from .notification_payload_budget import encode_notification,decode_notification,notification_digest

@dataclass(frozen=True)
class RetryPolicy:
    attempts:int=3
    delay:float=.1
    maximum_delay:float=5
    retry_errors:tuple=("Rejected",)
    idempotent:tuple=()
    def __post_init__(self):
        if type(self.attempts) is not int or not 1<=self.attempts<=10:
            raise ValueError("Invalid attempt budget")
        if any(type(v) not in (int,float) or not isfinite(v) or not 0<=v<=60 for v in (self.delay,self.maximum_delay)) or self.delay>self.maximum_delay:
            raise ValueError("Invalid retry delay")
        for values in (self.retry_errors,self.idempotent):
            if not isinstance(values,(tuple,list)) or len(values)>32 or any(not isinstance(v,str) or not 1<=len(v)<=128 for v in values) or len(set(values))!=len(values):
                raise ValueError("Invalid retry selection")
        object.__setattr__(self,"retry_errors",tuple(self.retry_errors))
        object.__setattr__(self,"idempotent",tuple(self.idempotent))
    def backoff(self,attempt):
        if type(attempt) is not int or not 1<=attempt<=self.attempts:raise ValueError("Invalid attempt")
        return min(self.maximum_delay,self.delay*2**(attempt-1))

async def _call(fn,*args):
    value=await fn(*args) if iscoroutinefunction(fn) else await run_in_threadpool(fn,*args)
    return await value if isawaitable(value) else value

class RetryingNotifications:
    """Channels receive recipient, isolated message, and a stable delivery key.

    The application must supply a unique operation ID for each logical send.
    A channel declared idempotent MUST enforce that key at its actual delivery
    boundary. This class does not persist receipts or guarantee exactly once.
    False means confirmed rejection; ordinary exceptions have unknown outcome.
    """
    def __init__(self,channels,key,*,namespace,policy=None,concurrency=4):
        self._channels=MappingProxyType(channel_registry(channels))
        if not isinstance(key,bytes) or len(key)<32:raise ValueError("Invalid signing key")
        if not isinstance(namespace,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}",namespace):
            raise ValueError("Invalid namespace")
        if type(concurrency) is not int or not 1<=concurrency<=32:raise ValueError("Invalid concurrency")
        policy=RetryPolicy() if policy is None else policy
        if not isinstance(policy,RetryPolicy) or not set(policy.idempotent)<=self._channels.keys():
            raise ValueError("Invalid retry policy")
        if any(len(name)>80 for name in self._channels):raise ValueError("Invalid channel name")
        self.key=key;self.namespace=namespace;self.policy=policy;self.concurrency=concurrency

    def _identity(self,recipient,operation):
        for value in (recipient,operation):
            if not isinstance(value,str) or not 1<=len(value.encode())<=256 or any(ord(c)<32 or ord(c)==127 for c in value):
                raise ValueError("Invalid delivery identity")

    def delivery_keys(self,recipient,operation,message,*,selected=None):
        self._identity(recipient,operation)
        digest=notification_digest(message)
        names=selected_channels(self._channels,selected)
        return {name:hmac.new(self.key,json.dumps([self.namespace,recipient,operation,name,digest],
                     separators=(",",":"),ensure_ascii=False).encode(),hashlib.sha256).hexdigest() for name in names}

    async def deliver(self,recipient,operation,message,*,actor,authorize,selected=None,seconds=15,deadline=60):
        seconds=delivery_timeout(seconds);deadline=delivery_timeout(deadline)
        if actor is None or not callable(authorize):raise PermissionError("Delivery denied")
        raw=encode_notification(message)
        names=selected_channels(self._channels,selected)
        keys=self.delivery_keys(recipient,operation,decode_notification(raw),selected=names)
        policy=self.policy;registry=self._channels
        loop=asyncio.get_running_loop();end=loop.time()+deadline
        history={name:[] for name in names}
        outcomes={name:AsyncDelivery(name,False,"DeadlineNotStarted") for name in names}
        pending=names;blocked={}
        sem=asyncio.Semaphore(self.concurrency)

        async def admission(names):
            timer=asyncio.timeout_at(end)
            async with timer:
                for name in names:
                    if await _call(authorize,actor,recipient,name) is not True:raise PermissionError("Delivery denied")
                    if timer.expired():raise TimeoutError("Delivery admission expired")
            if timer.expired():raise TimeoutError("Delivery admission expired")

        async def attempt(name):
            async with sem:
                if loop.time()>=end:return AsyncDelivery(name,False,"DeadlineNotStarted")
                timer=asyncio.timeout_at(min(end,loop.time()+seconds))
                history[name].append(None)
                try:
                    async with timer:
                        value=await registry[name](recipient,decode_notification(raw),keys[name])
                    row=AsyncDelivery(name,value is True,None if value is True else "Rejected" if value is False else "InvalidChannelResponse")
                except Exception as exc:
                    row=AsyncDelivery(name,False,type(exc).__name__)
                if timer.expired():row=AsyncDelivery(name,False,"DeadlineOutcomeUnknown")
                history[name][-1]=row
                return row

        for index in range(1,policy.attempts+1):
            if not pending or loop.time()>=end:break
            try:await admission(pending)
            except TimeoutError:break
            tasks={name:asyncio.create_task(attempt(name)) for name in pending}
            try:
                done,_=await asyncio.wait(tuple(tasks.values()),timeout=max(0,end-loop.time()))
                for name,task in tasks.items():
                    if task in done and not task.cancelled():
                        row=task.result()
                        # An unstarted retry must not erase the earlier outcome.
                        if row.error_type!="DeadlineNotStarted":outcomes[name]=row
                    elif history[name] and history[name][-1] is None:
                        outcomes[name]=AsyncDelivery(name,False,"DeadlineOutcomeUnknown")
            finally:
                for task in tasks.values():
                    if not task.done():task.cancel()
                if tasks:await asyncio.gather(*tasks.values(),return_exceptions=True)
            if loop.time()>=end:break
            plan=async_retry_plan(tuple(outcomes.values()),attempt=index,maximum_attempts=policy.attempts,
                 retry_errors=policy.retry_errors,idempotent=tuple(n for n in policy.idempotent if n in names))
            blocked.update(plan["blocked"]);pending=plan["retry"]
            if pending and index<policy.attempts:
                delay=policy.backoff(index)
                if loop.time()+delay>=end:break
                await asyncio.sleep(delay)
        return {"outcomes":tuple(outcomes[n] for n in names),"attempts":{n:len(v) for n,v in history.items()},
                "blocked":blocked,"deadline_reached":loop.time()>=end}
