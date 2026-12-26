"""Bounded multi-recipient async notification delivery with preflight policies."""
import asyncio
from dataclasses import dataclass
from types import MappingProxyType
from inspect import isawaitable, iscoroutinefunction
from starlette.concurrency import run_in_threadpool
from .notification_async_fanout import AsyncDelivery, channel_registry, selected_channels, deliver_one, delivery_timeout
from .notification_payload_budget import encode_notification, decode_notification
from .notification_preference_policy import NotificationPreferences


async def _invoke(fn,*args):
    result=await fn(*args) if iscoroutinefunction(fn) else await run_in_threadpool(fn,*args)
    return await result if isawaitable(result) else result


@dataclass(frozen=True)
class RecipientNotification:
    recipient:str
    topic:str
    message:dict
    channels:tuple


class AsyncNotificationBatch:
    """Authorize every planned delivery before any send. No durable queue or retry."""

    def __init__(self, channels, preferences, authorize, *, concurrency=8,
                 maximum_recipients=100, maximum_deliveries=500, maximum_bytes=1048576):
        self.channels=MappingProxyType(channel_registry(channels))
        if not callable(preferences) or not callable(authorize):raise TypeError("Explicit delivery policies required")
        self.preferences,self.authorize=preferences,authorize
        for value,limit in ((concurrency,32),(maximum_recipients,1000),(maximum_deliveries,1000),(maximum_bytes,16777216)):
            if type(value) is not int or not 1<=value<=limit:raise ValueError("Invalid delivery budget")
        self.concurrency=concurrency;self.maximum_recipients=maximum_recipients
        self.maximum_deliveries=maximum_deliveries;self.maximum_bytes=maximum_bytes

    def _snapshot(self, rows, registry):
        if not isinstance(rows,(tuple,list)) or not 1<=len(rows)<=self.maximum_recipients:
            raise ValueError("Invalid recipient inventory")
        values=[];seen=set();total=0;count=0
        for row in rows:
            if not isinstance(row,RecipientNotification) or any(not isinstance(v,str) or not 1<=len(v)<=160 for v in (row.recipient,row.topic)):
                raise ValueError("Invalid recipient notification")
            if row.recipient in seen:raise ValueError("Duplicate recipient")
            seen.add(row.recipient)
            if not isinstance(row.channels,(tuple,list)) or not row.channels:
                raise ValueError("Explicit nonempty channel selection required")
            names=selected_channels(registry,row.channels)
            raw=encode_notification(row.message,maximum=min(self.maximum_bytes,65536))
            total+=len(raw)*max(1,len(names));count+=len(names)
            if total>self.maximum_bytes or count>self.maximum_deliveries:raise ValueError("Batch exceeds budget")
            values.append((row.recipient,row.topic,raw,names))
        return tuple(values)

    async def _plan(self,actor,rows,registry,*,preflight_timeout):
        if actor is None:raise PermissionError("Delivery denied")
        values=self._snapshot(rows,registry)
        authorize,preferences_loader=self.authorize,self.preferences
        result=[];skipped={}
        timer=asyncio.timeout(delivery_timeout(preflight_timeout))
        async with timer:
            # Check the entire requested inventory before reading ANY preferences.
            # Disabled and muted channels do not bypass the actor's policy.
            for recipient,topic,raw,names in values:
                for name in names:
                    if await _invoke(authorize,actor,recipient,name,topic) is not True:
                        raise PermissionError("Delivery denied")
            for recipient,topic,raw,names in values:
                preferences=await _invoke(preferences_loader,recipient)
                if not isinstance(preferences,NotificationPreferences):raise TypeError("Invalid preferences")
                skipped[recipient]={}
                for name in names:
                    decision=preferences.decision(name,topic)
                    if not decision["allowed"]:
                        skipped[recipient][name]=decision["reason"];continue
                    result.append((recipient,name,raw))
        if timer.expired():raise TimeoutError("Notification preflight expired")
        return tuple(result),skipped

    async def preview(self,actor,rows,*,preflight_timeout=30):
        registry=dict(self.channels)
        plan,skipped=await self._plan(actor,rows,registry,preflight_timeout=preflight_timeout)
        return {"deliveries":[{"recipient":r,"channel":n} for r,n,_ in plan],"skipped":skipped}

    async def deliver(self,actor,rows,*,seconds=15,deadline=60,preflight_timeout=30):
        seconds=delivery_timeout(seconds);deadline=delivery_timeout(deadline)
        registry=dict(self.channels)
        plan,skipped=await self._plan(actor,rows,registry,preflight_timeout=preflight_timeout)
        sem=asyncio.Semaphore(self.concurrency)
        results={};started=set()
        async def send(index,recipient,name,raw):
            async with sem:
                started.add(index)
                message=decode_notification(raw,maximum=min(self.maximum_bytes,65536))
                results[index]=await deliver_one(name,registry[name],recipient,message,seconds=seconds)
        tasks={asyncio.create_task(send(i,*row)):i for i,row in enumerate(plan)}
        expired=set()
        try:
            if tasks:
                done,pending=await asyncio.wait(tasks,timeout=deadline)
                expired={tasks[t] for t in pending}
                for t in done:
                    if not t.cancelled():t.result()
        finally:
            for t in tasks:
                if not t.done():t.cancel()
            if tasks:await asyncio.gather(*tasks,return_exceptions=True)
        outcomes={r:[] for r in skipped}
        for i,(recipient,name,_) in enumerate(plan):
            outcome=results[i] if i in results and i not in expired else AsyncDelivery(name,False,
                    "DeadlineOutcomeUnknown" if i in started else "DeadlineNotStarted")
            outcomes[recipient].append(outcome)
        return {"outcomes":{k:tuple(v) for k,v in outcomes.items()},"skipped":skipped}
