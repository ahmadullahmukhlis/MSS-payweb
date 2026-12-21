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

def subscription_plan(subscriptions,*,maximum=64):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid subscription budget')
    rows=tuple(islice(subscriptions,maximum+1))
    if len(rows)>maximum or any(not isinstance(r,Subscription) or not isinstance(r.event,str) or not r.event or not callable(r.listener) or type(r.priority) is not int or type(r.once) is not bool for r in rows): raise ValueError('Invalid subscriptions')
    return rows

def subscription_events(subscriptions):
    return tuple(dict.fromkeys(r.event for r in subscription_plan(subscriptions)))

def subscription_counts(subscriptions):
    from collections import Counter
    return dict(Counter(r.event for r in subscription_plan(subscriptions)))

def subscription_once(subscriptions):
    return tuple(r for r in subscription_plan(subscriptions) if r.once)

def subscription_for_event(subscriptions,event):
    if not isinstance(event,str) or not event: raise ValueError('Invalid event')
    return tuple(r for r in subscription_plan(subscriptions) if r.event==event)

def subscription_ordered(subscriptions):
    return tuple(sorted(subscription_plan(subscriptions),key=lambda r:-r.priority))

def subscription_unique(subscriptions):
    rows=subscription_plan(subscriptions)
    keys=[(r.event,id(r.listener)) for r in rows]
    if len(keys)!=len(set(keys)): raise ValueError('Duplicate subscription')
    return rows

def subscription_require_events(subscriptions,events):
    rows=subscription_plan(subscriptions)
    if not isinstance(events,(list,tuple)) or len(events)>1000 or any(not isinstance(e,str) or not e for e in events): raise ValueError('Invalid events')
    if not set(events)<=set(subscription_events(rows)): raise ValueError('Required subscription missing')
    return rows

def subscription_report(subscriptions):
    rows=subscription_plan(subscriptions)
    return {'total':len(rows),'events':subscription_counts(rows),'once':len(subscription_once(rows))}

def scoped_unique_subscriptions(bus,subscriptions,*,maximum=64):
    rows=subscription_plan(subscriptions,maximum=maximum)
    keys=[(r.event,id(r.listener)) for r in rows]
    if len(keys)!=len(set(keys)): raise ValueError('Duplicate subscription')
    return scoped_subscriptions(bus,rows,maximum=maximum)
