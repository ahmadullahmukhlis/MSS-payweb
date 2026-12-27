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
    rows=subscription_plan(subscriptions,maximum=maximum)
    tokens=[]
    try:
        # Hold the existing registry lock for all-or-none admission.
        with bus._lock:
            if len(rows)>bus.remaining_capacity():
                raise ValueError("Listener budget exceeded")
            for row in rows:
                tokens.append(bus.listen(row.event,row.listener,priority=row.priority,once=row.once))
        yield tuple(tokens)
    finally:
        with bus._lock:
            for token in reversed(tokens):
                bus.remove(token)

def subscription_plan(subscriptions,*,maximum=64):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid subscription budget')
    rows=tuple(islice(subscriptions,maximum+1))
    if len(rows)>maximum or any(not isinstance(r,Subscription) or not isinstance(r.event,str) or not 1<=len(r.event)<=200 or not callable(r.listener) or type(r.priority) is not int or not -2**31<=r.priority<2**31 or type(r.once) is not bool for r in rows): raise ValueError('Invalid subscriptions')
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


def _event_selection(events, maximum):
    if type(maximum) is not int or not 1<=maximum<=1000 or isinstance(events,(str,bytes)):
        raise ValueError("Invalid event selection")
    from collections.abc import Mapping
    if isinstance(events,Mapping):raise ValueError('Invalid event selection')
    try:
        rows=tuple(islice(iter(events),maximum+1))
    except TypeError:
        raise ValueError('Invalid event selection') from None
    if len(rows)>maximum or any(not isinstance(e,str) or not 1<=len(e)<=200 for e in rows):
        raise ValueError("Invalid event selection")
    return frozenset(rows)


def scoped_subscription_select(subscriptions, events, *, maximum=1000):
    wanted = _event_selection(events, maximum)
    return tuple(row for row in subscription_plan(subscriptions, maximum=maximum) if row.event in wanted)


def scoped_subscription_exclude(subscriptions, events, *, maximum=1000):
    excluded = _event_selection(events, maximum)
    return tuple(row for row in subscription_plan(subscriptions, maximum=maximum) if row.event not in excluded)


def scoped_subscription_validate(subscriptions, *, maximum=1000):
    return subscription_plan(subscriptions, maximum=maximum)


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

def scoped_listener_policy(*,events,minimum_priority=-100,maximum_priority=100,allow_once=True):
    if not isinstance(events,(tuple,list)) or not 1<=len(events)<=1000 or any(not isinstance(e,str) or not e for e in events) or type(minimum_priority) is not int or type(maximum_priority) is not int or minimum_priority>maximum_priority or type(allow_once) is not bool:raise ValueError('Invalid policy')
    return {'events':tuple(dict.fromkeys(events)),'minimum_priority':minimum_priority,'maximum_priority':maximum_priority,'allow_once':allow_once}

def scoped_listener_violations(subscriptions,policy,*,maximum=1000):
    p=scoped_listener_policy(**policy);rows=subscription_plan(subscriptions,maximum=maximum)
    return tuple(i for i,v in enumerate(rows) if v.event not in p['events'] or not p['minimum_priority']<=v.priority<=p['maximum_priority'] or v.once and not p['allow_once'])

def scoped_listener_require(subscriptions,policy,*,maximum=1000):
    rows=subscription_plan(subscriptions,maximum=maximum)
    if scoped_listener_violations(rows,policy,maximum=maximum):raise PermissionError('Subscription denied')
    return rows

def scoped_listener_context(bus,subscriptions,policy,*,maximum=1000):
    return scoped_subscriptions(bus,scoped_listener_require(subscriptions,policy,maximum=maximum),maximum=maximum)

def scoped_listener_policy_run(bus,subscriptions,policy,callback,*,maximum=1000):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError('Expected callback')
    with scoped_listener_context(bus,subscriptions,policy,maximum=maximum):return sync_call(callback)

def scoped_listener_policy_report(subscriptions,policy,*,maximum=1000):
    rows=subscription_plan(subscriptions,maximum=maximum);denied=scoped_listener_violations(rows,policy,maximum=maximum)
    return {'count':len(rows),'denied':denied,'ready':not denied}

def scoped_listener_policy_digest(policy):
    import json,hashlib
    return hashlib.sha256(json.dumps(scoped_listener_policy(**policy),sort_keys=True).encode()).hexdigest()

def scoped_listener_require_policy(policy,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(scoped_listener_policy_digest(policy),digest):raise ValueError('Policy mismatch')
    return scoped_listener_policy(**policy)

def scoped_listener_policy_restrict(before,after):
    a,b=map(lambda p:scoped_listener_policy(**p),(before,after))
    if not set(b['events'])<=set(a['events']) or b['minimum_priority']<a['minimum_priority'] or b['maximum_priority']>a['maximum_priority'] or b['allow_once'] and not a['allow_once']:raise ValueError('Subscription policy expanded')
    return b

def scoped_listener_authorized_context(bus,subscriptions,policy,*,actor,authorize,maximum=1000):
    rows=scoped_listener_require(subscriptions,policy,maximum=maximum)
    return scoped_subscriptions(bus,scoped_subscription_authorize(rows,actor=actor,authorize=authorize,maximum=maximum),maximum=maximum)
