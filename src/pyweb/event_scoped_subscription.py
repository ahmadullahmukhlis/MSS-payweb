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

def scoped_subscription_index(subscriptions, *, maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1 <= maximum <= 10000:
        raise ValueError("invalid maximum")
    rows = tuple(islice(subscriptions, maximum + 1))
    if len(rows) > maximum or any(not isinstance(row, Subscription) for row in rows):
        raise ValueError("invalid subscriptions")
    result = {}
    for row in rows:
        result.setdefault(row.event, []).append(row)
    return {event: tuple(items) for event, items in result.items()}


def scoped_subscription_select(subscriptions, events, *, maximum=1000):
    wanted = frozenset(events)
    return tuple(row for event, rows in scoped_subscription_index(subscriptions, maximum=maximum).items()
                 if event in wanted for row in rows)


def scoped_subscription_exclude(subscriptions, events, *, maximum=1000):
    excluded = frozenset(events)
    return tuple(row for event, rows in scoped_subscription_index(subscriptions, maximum=maximum).items()
                 if event not in excluded for row in rows)


def scoped_subscription_validate(subscriptions, *, maximum=1000):
    rows = tuple(row for group in scoped_subscription_index(subscriptions, maximum=maximum).values() for row in group)
    if any(not isinstance(row.event, str) or not row.event or not callable(row.listener)
           or type(row.priority) is not int or type(row.once) is not bool for row in rows):
        raise ValueError("invalid subscription")
    return rows


def scoped_subscription_authorize(subscriptions, *, actor, authorize, maximum=1000):
    from .orm_tools import sync_call
    rows = scoped_subscription_validate(subscriptions, maximum=maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize, actor, row) is not True for row in rows):
        raise PermissionError("subscription denied")
    return rows


def scoped_subscription_run(bus, subscriptions, callback, *, maximum=1000):
    from .orm_tools import sync_call
    rows = scoped_subscription_validate(subscriptions, maximum=maximum)
    with scoped_subscriptions(bus, rows, maximum=maximum):
        return sync_call(callback)


def scoped_subscription_run_authorized(bus, subscriptions, callback, *, actor, authorize, maximum=1000):
    rows = scoped_subscription_authorize(subscriptions, actor=actor, authorize=authorize, maximum=maximum)
    return scoped_subscription_run(bus, rows, callback, maximum=maximum)


def scoped_subscription_priority_range(subscriptions, *, maximum=1000):
    rows = scoped_subscription_validate(subscriptions, maximum=maximum)
    return (min((row.priority for row in rows), default=None),
            max((row.priority for row in rows), default=None))


def scoped_subscription_missing(subscriptions, events, *, maximum=1000):
    index = scoped_subscription_index(subscriptions, maximum=maximum)
    return tuple(event for event in dict.fromkeys(events) if event not in index)


def scoped_subscription_budget(subscriptions, limits, *, maximum=1000):
    index = scoped_subscription_index(subscriptions, maximum=maximum)
    if any(type(value) is not int or value < 0 for value in limits.values()):
        raise ValueError("invalid event limit")
    if any(len(rows) > limits.get(event, maximum) for event, rows in index.items()):
        raise ValueError("event subscription budget exceeded")
    return {event: len(rows) for event, rows in index.items()}
