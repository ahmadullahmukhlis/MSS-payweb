from dataclasses import dataclass
from .orm_tools import sync_call

class ConfirmedNotDelivered(Exception):
    """Transport must raise only when no message recipient could have accepted delivery."""

@dataclass(frozen=True)
class MailAttempt:
    transport:str
    status:str

def transport_registry(transports):
    if not isinstance(transports,dict) or not 1<=len(transports)<=16 or any(not isinstance(k,str) or not k or not callable(v) for k,v in transports.items()):raise ValueError("Invalid transports")
    return dict(transports)

def transport_order(transports,order=None):
    from itertools import islice
    if isinstance(order,(str,bytes)):
        raise ValueError("Invalid transport order")
    names=tuple(transports) if order is None else tuple(islice(order,17))
    if not names or len(names)>16 or any(not isinstance(n,str) or n not in transports for n in names) or len(set(names))!=len(names):raise ValueError("Invalid transport order")
    return names

def failover_plan(transports,order=None):
    registry=transport_registry(transports)
    return tuple((n,registry[n]) for n in transport_order(registry,order))

def attempt_transport(name,transport,message):
    try:value=sync_call(transport,message)
    except ConfirmedNotDelivered:return MailAttempt(name,"not_delivered"),None
    return MailAttempt(name,"submitted"),value

def send_failover(transports,message,*,order=None):
    attempts=[]
    for name,transport in failover_plan(transports,order):
        attempt,result=attempt_transport(name,transport,message)
        attempts.append(attempt)
        if attempt.status=="submitted":return {"result":result,"attempts":tuple(attempts),"transport":name}
    return {"result":None,"attempts":tuple(attempts),"transport":None}

def require_submission(report):
    if report["transport"] is None:raise ConfirmedNotDelivered("All transports rejected delivery before submission")
    return report["result"]

def public_report(report):
    return {"submitted":report["transport"] is not None,"transport":report["transport"],"attempts":[{"transport":r.transport,"status":r.status} for r in report["attempts"]]}

def attempted_transports(report):
    return tuple(r.transport for r in report["attempts"])

def rejected_transports(report):
    return tuple(r.transport for r in report["attempts"] if r.status=="not_delivered")

def failover_sender(transports,*,order=None):
    registry=transport_registry(transports)
    names=transport_order(registry,order)
    return lambda message:require_submission(send_failover(registry,message,order=names))


class AmbiguousMailSubmission(TimeoutError):
    """A timed-out transport may already have submitted the message."""


async def send_async_failover(transports,message,*,order=None,timeout=30):
    """Fallback only after explicit, confirmed non-delivery.

    The timeout covers the entire attempt sequence. No transport is retried
    after cancellation, timeout, or an ambiguous failure.
    """
    import asyncio
    import math
    from inspect import isawaitable
    if type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=300:
        raise ValueError("Invalid submission timeout")
    plan=failover_plan(transports,order)
    attempts=[]
    timer=asyncio.timeout(timeout)
    try:
        async with timer:
            for name,transport in plan:
                try:
                    pending=transport(message)
                    if not isawaitable(pending):
                        raise TypeError("Expected asynchronous mail transport")
                    result=await pending
                except ConfirmedNotDelivered:
                    attempts.append(MailAttempt(name,"not_delivered"))
                    if timer.expired():
                        raise AmbiguousMailSubmission("Submission deadline exceeded")
                    continue
                if timer.expired():
                    raise AmbiguousMailSubmission("Submission deadline exceeded")
                attempts.append(MailAttempt(name,"submitted"))
                return {"result":result,"attempts":tuple(attempts),"transport":name}
    except TimeoutError as exc:
        if timer.expired() and not isinstance(exc,AmbiguousMailSubmission):
            raise AmbiguousMailSubmission("Submission deadline exceeded") from exc
        raise
    return {"result":None,"attempts":tuple(attempts),"transport":None}


def async_failover_sender(transports,*,order=None,timeout=30):
    import math
    if type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<timeout<=300:
        raise ValueError("Invalid submission timeout")
    registry=transport_registry(transports)
    names=transport_order(registry,order)
    async def send(message):
        return require_submission(await send_async_failover(registry,message,order=names,timeout=timeout))
    return send


async def send_failover_async(transports,message,*,order=None,timeout=30):
    """Compatibility entry point preserving ambiguous submission protection."""
    return await send_async_failover(transports,message,order=order,timeout=timeout)
