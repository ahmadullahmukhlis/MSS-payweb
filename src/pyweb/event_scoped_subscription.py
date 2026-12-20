"""Register temporary listeners and reliably remove their own tokens."""
from contextlib import contextmanager
from dataclasses import dataclass
from itertools import islice
from .event_listener_priorities import PriorityEvents

@dataclass(frozen=True)
class Subscription:
    event: str
    listener: object
    priority: int=0
    once: bool=False

@contextmanager
def scoped_subscriptions(bus,subscriptions,*,maximum=64):
    if not isinstance(bus,PriorityEvents) or type(maximum) is not int or not 1<=maximum<=1000:
        raise ValueError("Invalid subscription policy")
    rows=list(islice(subscriptions,maximum+1))
    if len(rows)>maximum:
        raise ValueError("Subscription budget exceeded")
    for row in rows:
        if not isinstance(row,Subscription) or not isinstance(row.event,str) or not row.event or not callable(row.listener) or type(row.priority) is not int or type(row.once) is not bool:
            raise ValueError("Invalid subscription")
    tokens=[]
    try:
        for row in rows:
            tokens.append(bus.listen(row.event,row.listener,priority=row.priority,once=row.once))
        yield tuple(tokens)
    finally:
        for token in reversed(tokens):
            bus.remove(token)
